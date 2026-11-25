"""Read-only matched synthetic audit of original/projected/human-adapted policies."""

import argparse
import asyncio
import json
import os
import tempfile
import uuid
from collections import deque
from pathlib import Path

import numpy as np
import torch

from human import DISABLED
from models import decode_rows, model
from train import atomic, digest, summary


async def run(out, pairs):
    report = json.loads((out / "training-report.json").read_text())
    manifest = out / "evaluation-manifest.json"
    if manifest.exists():
        raise ValueError("Diagnostic already opened; never overwrite an evaluation")
    torch.set_num_threads(2)
    nets = {}
    for key, value in report["weights"].items():
        if digest(value["path"]) != value["hash"]:
            raise ValueError("Candidate checksum mismatch")
        net = model(False).eval()
        net.load_state_dict(
            torch.load(value["path"], map_location="cpu", weights_only=True)
        )
        if key != "original" and torch.count_nonzero(net[0].weight[:, DISABLED]):
            raise ValueError("Missing feature columns became active")
        nets[key] = net
    namespace = "six-t-human-diagnostic-" + str(uuid.uuid4())
    tasks = deque()
    for condition in ["plain", "declarations"]:
        for key in nets:
            for seed in range(pairs):
                for side in [0, 1]:
                    tasks.append(
                        {
                            "id": len(tasks),
                            "kind": "evaluation",
                            "model": key,
                            "modelTeam": side,
                            "modelSeats": 3,
                            "opponent": "production",
                            "seed": seed,
                            "namespace": namespace + ":" + condition,
                            "callScenarios": condition == "declarations",
                            "condition": condition,
                        }
                    )
    total = len(tasks)
    atomic(
        manifest,
        {
            "namespace": namespace,
            "pairs": pairs,
            "models": report["weights"],
            "training": False,
            "sourceHashes": {
                name: digest(name)
                for name in [
                    "src/game.js",
                    "research/torch/actor.mjs",
                    "research/torch/call-scenarios.mjs",
                    "research/dmc/policy.mjs",
                    "research/day/experiment.mjs",
                ]
            },
        },
    )
    pending, results, writers, failures = {}, [], set(), []

    async def connection(reader, writer):
        writers.add(writer)
        try:
            while data := await reader.readline():
                message = json.loads(data)
                if message["type"] == "task":
                    answer = tasks.popleft() if tasks else {"stop": True}
                    if "id" in answer:
                        pending[answer["id"]] = answer
                elif message["type"] == "predict":
                    rows = decode_rows(message["rows"])
                    with torch.no_grad():
                        q = nets[message["model"]](torch.from_numpy(rows)).reshape(-1)
                    if not torch.isfinite(q).all():
                        raise ValueError("Nonfinite diagnostic prediction")
                    answer = {"index": int(q.argmax())}
                elif message["type"] == "result":
                    task = pending.pop(message["task"])
                    margin = (
                        message["delta"][task["modelTeam"]]
                        - message["delta"][1 - task["modelTeam"]]
                    )
                    results.append(
                        {
                            "model": task["model"],
                            "condition": task["condition"],
                            "seed": task["seed"],
                            "side": task["modelTeam"],
                            "margin": margin,
                        }
                    )
                    answer = {"ok": True}
                    if len(results) % 16 == 0:
                        atomic(
                            out / "evaluation-status.json",
                            {"complete": False, "games": len(results), "total": total},
                        )
                else:
                    raise ValueError("Unknown diagnostic message")
                writer.write((json.dumps(answer) + "\n").encode())
                await writer.drain()
        except ConnectionError, asyncio.CancelledError:
            pass
        except Exception as error:  # noqa: BLE001 - supervisor aborts owned actors
            failures.append(str(error))
        finally:
            writers.discard(writer)
            writer.close()

    with tempfile.TemporaryDirectory(prefix="t6human-", dir="/tmp") as directory:
        socket = str(Path(directory) / "audit.sock")
        server = await asyncio.start_unix_server(
            connection, path=socket, limit=4 * 1024 * 1024
        )
        os.chmod(socket, 0o600)
        processes = []
        try:
            with (out / "evaluation-actors.log").open("ab") as log:
                for index in range(4):
                    processes.append(
                        await asyncio.create_subprocess_exec(
                            "node",
                            "research/torch/actor.mjs",
                            socket,
                            str(index),
                            stdout=log,
                            stderr=log,
                        )
                    )
                while len(results) < total:
                    await asyncio.sleep(0.2)
                    if failures or any(
                        p.returncode not in [None, 0] for p in processes
                    ):
                        raise RuntimeError(str(failures or "actor failed"))
            reports, differences = {}, {}
            for condition in ["plain", "declarations"]:
                vectors = {}
                for key in nets:
                    games = sorted(
                        (
                            r
                            for r in results
                            if r["condition"] == condition and r["model"] == key
                        ),
                        key=lambda r: (r["seed"], r["side"]),
                    )
                    vectors[key] = np.asarray([r["margin"] for r in games]).reshape(
                        -1, 2
                    )
                    reports[condition + ":" + key] = summary(vectors[key])
                differences[condition] = summary(
                    vectors["visibleAfter"] - vectors["visibleBefore"]
                )
            atomic(
                out / "evaluation-report.json",
                {
                    "complete": True,
                    "games": total,
                    "reports": reports,
                    "humanAdaptationChange": differences,
                    "deployed": False,
                    "note": "Fresh synthetic diagnostic, not evidence of human-team superiority; no held-out human data was read.",
                },
            )
            atomic(
                out / "evaluation-status.json",
                {"complete": True, "games": total, "total": total},
            )
        finally:
            server.close()
            for writer in list(writers):
                writer.close()
            for process in processes:
                if process.returncode is None:
                    process.terminate()
            await asyncio.gather(*(p.wait() for p in processes))
            await server.wait_closed()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--pairs", type=int, default=128)
    args = parser.parse_args()
    if not 2 <= args.pairs <= 256:
        parser.error("pairs must be 2..256")
    asyncio.run(run(args.directory.resolve(), args.pairs))
