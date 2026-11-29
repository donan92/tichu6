"""Fixed larger DEVELOPMENT comparison of eight audited compact artifacts."""

import argparse
import json
import os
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
    status = {
        "status": "running",
        "pid": os.getpid(),
        "actorPid": bridge.child.pid,
        "completed": [],
    }
    atomic(out / "status.json", status)
    try:
        for scenario, pairs in (("team", 512), ("mixed", 256)):
            rows = []
            for index, candidate in enumerate(candidates):
                result = bridge.request(
                    namespace=f"day-compact-wide-development-20261129:{scenario}",
                    models=[candidate["parameters"]],
                    pairs=pairs,
                    mode="match",
                    scenario=scenario,
                    fastHistory=True,
                )
                outcome = result["models"][0]
                rows.append(outcome)
                report = summary(outcome)
                atomic(
                    out / f"{scenario}-{index}.json",
                    {"candidate": candidate, "report": report, "pairs": outcome},
                )
                status["completed"].append(
                    {"scenario": scenario, "candidate": index, **report}
                )
                atomic(out / "status.json", status)
                print(json.dumps(status["completed"][-1]), flush=True)
            atomic(
                out / f"{scenario}.json",
                {
                    "candidates": candidates,
                    "reports": [summary(outcome) for outcome in rows],
                    "pairs": rows,
                },
            )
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
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=14)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.results, args.out.resolve(), args.actors)
