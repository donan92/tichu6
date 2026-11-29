"""Fixed larger DEVELOPMENT comparison of eight audited compact artifacts."""

import argparse
import json
import time
from pathlib import Path

from day_program import Bridge, atomic, summary, verify_runtime


def run(runtime, results, out, actors):
    sources = verify_runtime(runtime)
    records = json.loads(results.read_text())
    if not records["all768SampledCandidatesBoundAudit"]:
        raise ValueError("Unaudited compact candidates")
    candidates = [
        record for record in records["results"] if record["scenario"] == "team"
    ]
    if len(candidates) != 8:
        raise ValueError("Expected eight frozen development candidates")
    out.mkdir(parents=False, exist_ok=False)
    atomic(
        out / "manifest.json",
        {"sources": sources, "candidates": candidates, "purpose": "DEVELOPMENT"},
    )
    bridge = Bridge(runtime, actors, out, time.time() + 3600)
    try:
        for scenario, pairs in (("team", 512), ("mixed", 256)):
            result = bridge.request(
                namespace=f"day-compact-wide-development-20261129:{scenario}",
                models=[row["parameters"] for row in candidates],
                pairs=pairs,
                mode="match",
                scenario=scenario,
            )
            atomic(
                out / f"{scenario}.json",
                {
                    "candidates": candidates,
                    "reports": [summary(rows) for rows in result["models"]],
                    "pairs": result["models"],
                },
            )
    finally:
        bridge.close()
    verify_runtime(runtime)
    atomic(out / "status.json", {"status": "complete"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=14)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.results, args.out.resolve(), args.actors)
