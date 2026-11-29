"""Fresh stronger-policy continuation data; no fitting or automatic promotion."""

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

from day_curriculum_pipeline import execute
from day_program import TRAINING_END, atomic, verify_runtime

PARENT_SHA256 = "4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c"


def commands(runtime, out, actors, deadline):
    result = []
    for split, games, namespace in (
        ("train", 32768, "day-parent-TRAIN-20261129-v1"),
        ("validation", 4096, "day-parent-validation-20261129-v1"),
    ):
        result.extend(
            [
                (
                    f"generate-{split}",
                    [
                        "node",
                        str(runtime / "research/day-program/choice-generator.mjs"),
                        "--out",
                        str(out / split),
                        "--model",
                        str(out / "reference.json"),
                        "--parent",
                        str(out / "parent.json"),
                        "--parent-threshold",
                        "10",
                        "--namespace",
                        namespace,
                        "--games",
                        str(games),
                        "--actors",
                        str(actors),
                        "--deadline",
                        str(deadline),
                        "--fast-history",
                    ],
                ),
                (
                    f"audit-{split}",
                    [
                        "node",
                        str(runtime / "research/day-program/choice-audit.mjs"),
                        str(out / split),
                    ],
                ),
            ]
        )
    return result


def run(runtime, root, out, actors):
    if not 1 <= actors <= 16:
        raise ValueError("Invalid actor count")
    sources = verify_runtime(runtime)
    parent = (root / "neural-scale/fit/model-202611296-04.json").read_bytes()
    reference = (root / "neural-scale/reference.json").read_bytes()
    prior = json.loads((root / "scale-development/manifest.json").read_text())
    if hashlib.sha256(parent).hexdigest() != PARENT_SHA256:
        raise ValueError("Registered parent changed")
    if (
        prior["models"][16]["threshold"] != 10
        or prior["models"][16]["parameters"] != json.loads(reference)["parameters"]
    ):
        raise ValueError("Parent reference parameters changed")
    deadline = min(TRAINING_END, time.time() + 6 * 3600)
    if time.time() >= deadline:
        raise TimeoutError("Training window closed")
    out.mkdir(parents=False, exist_ok=False)
    artifacts = {"parent.json": parent, "reference.json": reference}
    for name, raw in artifacts.items():
        (out / name).write_bytes(raw)
    state = {
        "status": "running",
        "pid": os.getpid(),
        "actors": actors,
        "sources": sources,
        "deadline": deadline,
        "phases": [],
        "artifacts": {
            name: hashlib.sha256(raw).hexdigest() for name, raw in artifacts.items()
        },
    }
    try:
        for phase, command in commands(runtime, out, actors, deadline):
            verify_runtime(runtime)
            if any((out / name).read_bytes() != raw for name, raw in artifacts.items()):
                raise ValueError("Frozen data reference changed")
            state["phase"] = phase
            atomic(out / "status.json", state)
            execute(command, out / f"{phase}.log", deadline)
            state["phases"].append(
                {"phase": phase, "returncode": 0, "finishedAt": time.time()}
            )
        verify_runtime(runtime)
        state["status"] = "complete"
    except Exception as error:
        state.update(status="failed", error=repr(error))
        raise
    finally:
        atomic(out / "status.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=16)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.root.resolve(), args.out.resolve(), args.actors)
