"""Complete the registered fixed-card-policy natural-declaration comparison."""

import argparse
import os
import time
from pathlib import Path

from confirm_day_final import validate_rows
from day_curriculum_pipeline import digest, read
from day_program import TRAINING_END, Bridge, atomic, summary, verify_runtime
from day_residual_pipeline import references

PARENT_SHA256 = "4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c"
SCENARIOS = {
    "team": [512, "match", "team", None],
    "mixed": [256, "match", "mixed", None],
    "duo": [256, "match", "duo", None],
}


def catalog(parent):
    if (
        parent["kind"] != "neural"
        or parent["threshold"] != 10
        or "declarations" in parent
    ):
        raise ValueError("Expected unchanged retained parent")
    models, provenance = [], []
    for large in (3.5, 5.5, 7.5):
        for small in (5, 7, 9):
            calls = {"large": large, "small": small}
            models.append({**parent, "declarations": calls})
            provenance.append({"declarations": calls, "scaleIndex": 16})
    return models, provenance


def verify_previous(root, receipt):
    evidence = read(receipt)
    if evidence["exitCode"] != 0 or evidence["verifiedSession"] != 3902:
        raise ValueError("Previous comparison has no successful process receipt")
    artifacts = {str(receipt): digest(receipt)}
    for name in ("manifest.json", "status.json"):
        path = root / "parent" / name
        if digest(path) != evidence[name]:
            raise ValueError("Previous comparison changed after exit")
        artifacts[str(path)] = digest(path)
    if read(root / "parent/status.json")["status"] != "complete":
        raise ValueError("Previous actor pool is not complete")
    return artifacts


def run(runtime, root, out, receipt, actors):
    if not 1 <= actors <= 16 or time.time() >= TRAINING_END:
        raise ValueError("Invalid actor count or training cutoff reached")
    sources = verify_runtime(runtime)
    parent, artifacts = references(root)
    if digest(Path(parent["path"])) != PARENT_SHA256:
        raise ValueError("Registered parent changed")
    artifacts.update(verify_previous(root, receipt))
    models, provenance = catalog(parent)
    deadline = min(TRAINING_END, time.time() + 3 * 3600)
    out.mkdir(parents=False, exist_ok=False)
    manifest = {
        "purpose": "DEVELOPMENT ONLY; fixed natural-declaration grid",
        "models": models,
        "provenance": provenance,
        "scenarios": SCENARIOS,
        "sources": sources,
        "artifacts": artifacts,
        "actors": actors,
        "deadline": deadline,
        "trackCalls": True,
    }
    atomic(out / "manifest.json", manifest)
    state = {"status": "running", "pid": os.getpid(), "completed": []}
    bridge = None

    def verify():
        verify_runtime(runtime)
        for path, expected in artifacts.items():
            if digest(Path(path)) != expected:
                raise ValueError("Frozen calibration artifact changed")

    try:
        atomic(out / "status.json", state)
        bridge = Bridge(runtime, actors, out, deadline)
        state["actorPid"] = bridge.child.pid
        for scenario, (pairs, mode, _, _) in SCENARIOS.items():
            for index, model in enumerate(models):
                rows = []
                for start in range(0, pairs, 128):
                    verify()
                    state["current"] = {
                        "scenario": scenario,
                        "model": index,
                        "pairStart": start,
                    }
                    atomic(out / "status.json", state)
                    result = bridge.request(
                        namespace=f"day-declaration-calibration-20261129-v1:{scenario}",
                        models=[model],
                        pairs=128,
                        pairStart=start,
                        mode=mode,
                        scenario=scenario,
                        fastHistory=True,
                        trackCalls=True,
                    )
                    chunk = result["models"][0]
                    validate_rows(chunk, start, 128)
                    if any(
                        "calls" not in game
                        for pair in chunk
                        for game in pair["results"]
                    ):
                        raise ValueError("Missing natural declaration accounting")
                    atomic(
                        out / f"{scenario}-{index}-{start:04}.json", {"pairs": chunk}
                    )
                    rows.extend(chunk)
                report = summary(rows)
                atomic(
                    out / f"{scenario}-{index}.json",
                    {"mode": mode, "model": model, "report": report, "pairs": rows},
                )
                state["completed"].append(
                    {"scenario": scenario, "model": index, "mode": mode, **report}
                )
                atomic(out / "status.json", state)
                print(state["completed"][-1], flush=True)
        verify()
        state["status"] = "complete"
    except Exception as error:
        state.update(status="failed", error=repr(error))
        raise
    finally:
        if bridge is not None:
            bridge.close()
        atomic(out / "status.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "root", "out", "receipt"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=16)
    args = parser.parse_args()
    run(
        args.runtime.resolve(),
        args.root.resolve(),
        args.out.resolve(),
        args.receipt.resolve(),
        args.actors,
    )
