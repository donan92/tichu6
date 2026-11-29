"""Fixed initial neural full-match DEVELOPMENT check against the data reference."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from day_program import Bridge, atomic, summary, verify_runtime


def run(runtime, root, out, actors):
    sources = verify_runtime(runtime)
    pipeline = json.loads((root / "neural-pipeline.json").read_text())
    if pipeline["status"] != "complete":
        raise ValueError("Data, fit and all parity phases must have completed")
    parameters = json.loads((root / "neural-reference.json").read_text())["parameters"]
    models, hashes = [parameters], {}
    for seed in (202611293, 202611294):
        path = root / f"neural-fit/model-{seed}-08.json"
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        for threshold in (0, 10, 20):
            models.append(
                {
                    "kind": "neural",
                    "path": str(path),
                    "parameters": parameters,
                    "threshold": threshold,
                }
            )
    out.mkdir(parents=False, exist_ok=False)
    atomic(
        out / "manifest.json",
        {
            "sources": sources,
            "models": models,
            "hashes": hashes,
            "purpose": "DEVELOPMENT",
        },
    )
    bridge = Bridge(runtime, actors, out, time.time() + 7200)
    try:
        for scenario, pairs in (("team", 128), ("mixed", 64)):
            # Individual model batches keep bounded bridge timeouts and durable progress.
            for index, model in enumerate(models):
                result = bridge.request(
                    namespace=f"day-neural-pilot-development-20261129:{scenario}",
                    models=[model],
                    pairs=pairs,
                    mode="match",
                    scenario=scenario,
                    fastHistory=True,
                )
                report = summary(result["models"][0])
                atomic(
                    out / f"{scenario}-{index}.json",
                    {"model": model, "report": report, "pairs": result["models"][0]},
                )
                print(
                    json.dumps({"scenario": scenario, "model": index, **report}),
                    flush=True,
                )
    finally:
        bridge.close()
    for name, expected in hashes.items():
        if (
            hashlib.sha256((root / "neural-fit" / name).read_bytes()).hexdigest()
            != expected
        ):
            raise ValueError("Frozen model changed during evaluation")
    verify_runtime(runtime)
    atomic(out / "status.json", {"status": "complete"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=14)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.root.resolve(), args.out.resolve(), args.actors)
