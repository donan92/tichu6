"""Broader fixed DEVELOPMENT comparison, saved in bounded global-pair chunks."""

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

from day_program import Bridge, atomic, summary, verify_runtime


def run(runtime, root, out, actors):
    sources = verify_runtime(runtime)
    if (
        json.loads((root / "neural-development/status.json").read_text())["status"]
        != "complete"
    ):
        raise ValueError("Initial neural development is incomplete")
    compact = root / "compact-wide-retry"
    if json.loads((compact / "status.json").read_text())["status"] != "complete":
        raise ValueError("Compact comparison is incomplete")
    team = json.loads((compact / "team.json").read_text())
    mixed = json.loads((compact / "mixed.json").read_text())
    eligible = [
        i for i, report in enumerate(mixed["reports"]) if report["winRate"] >= 0.5
    ]
    best = max(eligible, key=lambda i: team["reports"][i]["meanMargin"])
    parameters = json.loads((root / "neural-reference.json").read_text())["parameters"]
    models, hashes = [parameters], {}
    for seed in (202611293, 202611294):
        path = root / f"neural-fit/model-{seed}-08.json"
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        for threshold in (10, 20):
            models.append(
                {
                    "kind": "neural",
                    "path": str(path),
                    "parameters": parameters,
                    "threshold": threshold,
                }
            )
    models.append(team["candidates"][best]["parameters"])
    out.mkdir(parents=False, exist_ok=False)
    atomic(
        out / "manifest.json",
        {
            "sources": sources,
            "models": models,
            "hashes": hashes,
            "selectedCompact": best,
            "compactResultsSHA256": hashlib.sha256(
                (compact / "team.json").read_bytes()
            ).hexdigest(),
            "purpose": "DEVELOPMENT",
        },
    )
    bridge = Bridge(runtime, actors, out, time.time() + 7200)
    status = {
        "status": "running",
        "pid": os.getpid(),
        "actorPid": bridge.child.pid,
        "completed": [],
    }
    try:
        for scenario, pairs in (("team", 512), ("mixed", 256)):
            for index, model in enumerate(models):
                rows = []
                for start in range(0, pairs, 128):
                    status["current"] = {
                        "scenario": scenario,
                        "model": index,
                        "pairStart": start,
                    }
                    atomic(out / "status.json", status)
                    result = bridge.request(
                        namespace=f"day-neural-wide-development-20261129:{scenario}",
                        models=[model],
                        pairs=min(128, pairs - start),
                        pairStart=start,
                        mode="match",
                        scenario=scenario,
                        fastHistory=True,
                    )
                    chunk = result["models"][0]
                    if [row["pair"] for row in chunk] != list(
                        range(start, start + len(chunk))
                    ):
                        raise ValueError("Noncontiguous evaluation chunk")
                    atomic(
                        out / f"{scenario}-{index}-{start:04}.json", {"pairs": chunk}
                    )
                    rows.extend(chunk)
                report = summary(rows)
                atomic(
                    out / f"{scenario}-{index}.json",
                    {"model": model, "report": report, "pairs": rows},
                )
                status["completed"].append(
                    {"scenario": scenario, "model": index, **report}
                )
                atomic(out / "status.json", status)
                print(json.dumps(status["completed"][-1]), flush=True)
        for name, expected in hashes.items():
            if (
                hashlib.sha256((root / "neural-fit" / name).read_bytes()).hexdigest()
                != expected
            ):
                raise ValueError("Frozen model changed")
        verify_runtime(runtime)
        status["status"] = "complete"
    except Exception as error:
        status["status"] = "failed"
        status["error"] = repr(error)
        raise
    finally:
        bridge.close()
        atomic(out / "status.json", status)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=2)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.root.resolve(), args.out.resolve(), args.actors)
