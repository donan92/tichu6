"""Independent fixed-size replication after the complete expanded comparison."""

import argparse
import os
import time
from pathlib import Path

from day_curriculum_pipeline import digest, execute, read
from day_program import TRAINING_END, Bridge, atomic, summary, verify_runtime
from day_residual_pipeline import PARENT_CORE
from generate_day_expanded import check_receipt

SCENARIOS = {
    "team": (1024, "match", "team", None),
    "mixed": (512, "match", "mixed", None),
    "duo": (512, "match", "duo", None),
    "small": (256, "round", "team", "small"),
    "large": (256, "round", "team", "large"),
}
BOOTSTRAP = {"resamples": 10000, "seed": 20261131, "confidence": 0.9875}
NAMESPACE = "day-development-replication-20261129-v1"
CORE = PARENT_CORE + (
    "research/day-program/declaration-policy.js",
    "research/day-program/pool.mjs",
    "research/day-program/worker.mjs",
    "research/day-program/bridge.mjs",
    "research/day-program/curriculum-analysis.mjs",
    "research/bots/paired-statistics.mjs",
)


def inputs(root, runtime):
    prior = root / "expanded-learning"
    check_receipt(prior, 36296)
    manifest = read(prior / "manifest.json")
    sources = verify_runtime(runtime)
    if any(sources[name] != manifest["sources"][name] for name in CORE):
        raise ValueError("Replication differs from the evaluated runtime")
    artifacts = dict(manifest["artifacts"])
    for name in ("manifest.json", "status.json", "exit-receipt.json"):
        artifacts[str(prior / name)] = digest(prior / name)
    for path, checksum in artifacts.items():
        if digest(Path(path)) != checksum:
            raise ValueError("Expanded input artifact changed")
    return manifest, sources, artifacts


def run(runtime, root, out, actors):
    started = time.time()
    if not 1 <= actors <= 16 or started + 7200 > TRAINING_END:
        raise ValueError("Replication requires two hours before training cutoff")
    prior, sources, artifacts = inputs(root, runtime)
    out.mkdir(parents=False, exist_ok=False)
    deadline = started + 5400
    state = {
        "status": "running",
        "pid": os.getpid(),
        "completed": [],
        "phase": "validate-expanded",
        "deadline": deadline,
    }
    atomic(out / "status.json", state)
    bridge = None

    def verify():
        verify_runtime(runtime)
        for path, checksum in artifacts.items():
            if digest(Path(path)) != checksum:
                raise ValueError("Replication artifact changed")

    try:
        selection = out / "expanded-selection.json"
        execute(
            [
                "node",
                str(runtime / "research/day-program/replication-analysis.mjs"),
                "--select",
                str(root / "expanded-learning"),
                str(root / "runtime-expanded-learning"),
                str(selection),
            ],
            out / "selection.log",
            deadline,
        )
        selected = read(selection)
        if selected["sourceManifestSHA256"] != digest(
            root / "expanded-learning/manifest.json"
        ):
            raise ValueError("Selection report differs from expanded evidence")
        indices = selected["replicationIndices"]
        if (
            len(indices) not in (4, 5)
            or indices[:4] != [16, 17, 18, 19]
            or (
                len(indices) == 5
                and (type(indices[4]) is not int or not 0 <= indices[4] < 16)
            )
        ):
            raise ValueError("Invalid registered replication selection")
        models = [prior["models"][index] for index in indices]
        artifacts[str(selection)] = digest(selection)
        verify()
        atomic(
            out / "manifest.json",
            {
                "purpose": "INDEPENDENT DEVELOPMENT ONLY",
                "sources": sources,
                "artifacts": artifacts,
                "models": models,
                "sourceIndices": indices,
                "selectionReport": str(selection),
                "expandedManifest": str(root / "expanded-learning/manifest.json"),
                "scenarios": SCENARIOS,
                "bootstrap": BOOTSTRAP,
                "namespace": NAMESPACE,
                "actors": actors,
                "deadline": deadline,
            },
        )
        bridge = Bridge(runtime, actors, out, deadline)
        state.update(phase="comparison", actorPid=bridge.child.pid)
        for scenario, (pairs, mode, configuration, declaration) in SCENARIOS.items():
            for index, model in enumerate(models):
                rows = []
                for start in range(0, pairs, 128):
                    verify()
                    if time.time() >= deadline:
                        raise TimeoutError("Replication window ended")
                    state["current"] = {
                        "scenario": scenario,
                        "model": index,
                        "pairStart": start,
                    }
                    atomic(out / "status.json", state)
                    result = bridge.request(
                        namespace=f"{NAMESPACE}:{scenario}",
                        models=[model],
                        pairs=128,
                        pairStart=start,
                        mode=mode,
                        scenario=configuration,
                        declaration=declaration,
                        fastHistory=True,
                    )
                    if len(result["models"]) != 1:
                        raise ValueError("Unexpected replication actor models")
                    chunk = result["models"][0]
                    if [row["pair"] for row in chunk] != list(
                        range(start, start + 128)
                    ):
                        raise ValueError("Incomplete replication chunk")
                    atomic(
                        out / f"{scenario}-{index}-{start:04}.json", {"pairs": chunk}
                    )
                    rows.extend(chunk)
                report = summary(rows)
                atomic(
                    out / f"{scenario}-{index}.json",
                    {
                        "mode": mode,
                        "model": model,
                        "report": report,
                        "pairs": rows,
                    },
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
    for name in ("runtime", "root", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=16)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.root.resolve(), args.out.resolve(), args.actors)
