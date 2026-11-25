"""Read-only frozen-checkpoint behavior audit on fresh, paired synthetic games."""

import argparse
import asyncio
import hashlib
import json
import os
import tempfile
import time
import uuid
from collections import deque
from pathlib import Path

import numpy as np
import torch

from models import decode_rows, model
from train import atomic, summary


def file_hash(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


async def run(base, pairs):
    manifest = json.loads((base / "manifest.json").read_text())
    if (base / "diagnostic-manifest.json").exists():
        raise ValueError("Diagnostic already opened; use a new snapshot/output")
    torch.set_num_threads(2)
    if not torch.backends.mps.is_available():
        raise RuntimeError("MPS required")
    nets = {}
    old = manifest["snapshots"]["original"]
    enhanced = manifest["snapshots"]["enhanced"]
    paths = {}
    for family, info in [("original", old), ("enhanced", enhanced)]:
        assert file_hash(info["weights"]) == info["hash"]
        saved = torch.load(info["weights"], map_location="mps", weights_only=True)
        for size in ["teacher", "student"]:
            name = family + "-latest-" + size
            nets[name] = model(size == "teacher").to("mps")
            nets[name].load_state_dict(saved["models"][size])
            paths[name] = info["weights"]
    for size in ["teacher", "student"]:
        name = "original-initial-" + size
        nets[name] = model(size == "teacher").to("mps")
        path = old["initial" + size.title()]
        nets[name].load_state_dict(
            torch.load(path, map_location="mps", weights_only=True)
        )
        paths[name] = path
    # Enhanced arms have a different warm-up namespace: compare to their own initial.
    initial = json.loads(Path(enhanced["initialManifest"]).read_text())
    assert file_hash(initial["weights"]) == initial["weightsHash"]
    saved = torch.load(initial["weights"], map_location="mps", weights_only=True)
    for size in ["teacher", "student"]:
        name = "enhanced-initial-" + size
        nets[name] = model(size == "teacher").to("mps")
        nets[name].load_state_dict(saved["models"][size])
        paths[name] = initial["weights"]
    namespace = "six-t-retrospective-" + str(uuid.uuid4())
    tasks = deque(
        {"id": i, "model": name, "namespace": namespace, "seed": seed, "team": team}
        for i, (name, seed, team) in enumerate(
            (name, seed, team)
            for name in sorted(nets)
            for seed in range(pairs)
            for team in [0, 1]
        )
    )
    total = len(tasks)
    results = []
    predictions = asyncio.Queue(32)
    writers = set()
    failure = []
    atomic(
        base / "diagnostic-manifest.json",
        {
            "namespace": namespace,
            "pairs": pairs,
            "models": {k: {"path": v, "hash": file_hash(v)} for k, v in paths.items()},
            "engineSource": manifest["engineSource"],
            "training": False,
            "startedAt": time.time(),
        },
    )

    async def batcher():
        while True:
            first = await predictions.get()
            batch = [first]
            await asyncio.sleep(0.001)
            while not predictions.empty():
                batch.append(predictions.get_nowait())
            for name in {x[0] for x in batch}:
                group = [x for x in batch if x[0] == name]
                x = torch.from_numpy(np.concatenate([x[1] for x in group])).to("mps")
                with torch.no_grad():
                    values = nets[name](x).reshape(-1).cpu().numpy()
                if not np.isfinite(values).all():
                    raise RuntimeError("Nonfinite prediction")
                offset = 0
                for _, rows, future in group:
                    q = values[offset : offset + len(rows)]
                    offset += len(rows)
                    future.set_result(
                        {
                            "index": int(q.argmax()),
                            "value": float(q.max()),
                            "spread": float(q.max() - q.min()),
                        }
                    )

    async def connection(reader, writer):
        writers.add(writer)
        try:
            while data := await reader.readline():
                m = json.loads(data)
                if m["type"] == "task":
                    response = tasks.popleft() if tasks else {"stop": True}
                elif m["type"] == "predict":
                    f = asyncio.get_running_loop().create_future()
                    await predictions.put((m["model"], decode_rows(m["rows"]), f))
                    response = await f
                elif m["type"] == "result":
                    if any(r["id"] == m["id"] for r in results):
                        raise ValueError("Duplicate result")
                    results.append(m)
                    response = {"ok": True}
                    with (base / "diagnostic-games.jsonl").open("a") as stream:
                        stream.write(json.dumps(m) + "\n")
                    atomic(
                        base / "diagnostic-status.json",
                        {
                            "status": "running",
                            "completed": len(results),
                            "total": total,
                            "updatedAt": time.time(),
                        },
                    )
                else:
                    raise ValueError("Unknown message")
                writer.write((json.dumps(response) + "\n").encode())
                await writer.drain()
        except ConnectionError, asyncio.CancelledError:
            pass
        except Exception as e:  # noqa: BLE001 - signal protocol failures to supervisor
            failure.append(str(e))
        finally:
            writers.discard(writer)
            writer.close()

    directory = tempfile.TemporaryDirectory(prefix="t6diag-", dir="/tmp")
    socket = Path(directory.name) / "compute.sock"
    server = await asyncio.start_unix_server(
        connection, path=str(socket), limit=4 * 1024 * 1024
    )
    os.chmod(socket, 0o600)
    batching = asyncio.create_task(batcher())
    processes = []
    try:
        with (base / "diagnostic-actors.log").open("ab") as log:
            for _ in range(4):
                processes.append(
                    await asyncio.create_subprocess_exec(
                        "node",
                        "research/diagnostics/actor.mjs",
                        str(socket),
                        manifest["engineSource"],
                        stdout=log,
                        stderr=log,
                    )
                )
            while len(results) < total:
                await asyncio.sleep(0.1)
                if (
                    failure
                    or batching.done()
                    or any(p.returncode not in (None, 0) for p in processes)
                ):
                    raise RuntimeError(str(failure or "actor/batcher failure"))
        reports = {}
        vectors = {}
        for name in nets:
            games = sorted(
                (r for r in results if r["model"] == name),
                key=lambda r: (r["seed"], r["team"]),
            )
            margins = np.asarray([g["margin"] for g in games]).reshape(-1, 2)
            vectors[name] = margins
            counts = {k: sum(g["d"][k] for g in games) for k in games[0]["d"]}
            n = counts["decisions"]
            rates = {
                "pass": counts["passes"] / n,
                "missedFinish": counts["missedFinish"]
                / max(1, counts["finishAvailable"]),
                "overcallPartner": counts["overcalledPartner"]
                / max(1, counts["partnerControl"]),
                "bombSplitPerDecision": counts["bombSplit"] / n,
                "averageCardsPerPlay": counts["playedCards"] / max(1, counts["plays"]),
                "firstOut": sum(g["firstOut"] for g in games) / len(games),
                "qMSE": counts["qSquaredError"] / n,
                "qMean": counts["qMean"] / n,
                "qSpread": counts["qSpread"] / n,
            }
            reports[name] = {**summary(margins), "counts": counts, "rates": rates}
        changes = {
            family + "-" + size: summary(
                vectors[family + "-latest-" + size]
                - vectors[family + "-initial-" + size]
            )
            for family in ["original", "enhanced"]
            for size in ["teacher", "student"]
        }
        atomic(
            base / "diagnostic-report.json",
            {
                "complete": True,
                "reports": reports,
                "pairedLatestMinusInitial": changes,
                "note": "Fresh diagnostic games, not sealed promotion tests. Counters describe behavior, not full causal attribution.",
            },
        )
        atomic(
            base / "diagnostic-status.json",
            {"status": "complete", "completed": total, "total": total},
        )
    finally:
        batching.cancel()
        server.close()
        for writer in list(writers):
            writer.close()
        for p in processes:
            if p.returncode is None:
                p.terminate()
        await asyncio.gather(*(p.wait() for p in processes))
        await server.wait_closed()
        directory.cleanup()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--pairs", type=int, default=64)
    args = parser.parse_args()
    if not 2 <= args.pairs <= 256:
        parser.error("pairs must be 2..256")
    asyncio.run(run(args.directory, args.pairs))
