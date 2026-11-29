"""Generate sealed legal-declaration stress data; no automatic fit or promotion."""

import argparse
import hashlib
import os
import subprocess
import time
from pathlib import Path

from day_program import TRAINING_END, atomic, verify_runtime
from validate_day_scale import dependencies_ready


def commands(runtime, reference, out, actors, deadline):
    result = []
    for split, games in (("train", 32768), ("validation", 4096)):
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
                        str(reference),
                        "--namespace",
                        f"day-call-{split}-20261129",
                        "--games",
                        str(games),
                        "--actors",
                        str(actors),
                        "--deadline",
                        str(deadline),
                        "--fast-history",
                        "--curriculum",
                        "declaration-v1",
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
                (
                    f"coverage-{split}",
                    [
                        "node",
                        str(runtime / "research/day-program/choice-coverage.mjs"),
                        str(out / split),
                        str(out / f"{split}-coverage.json"),
                    ],
                ),
            ]
        )
    return result


def run(runtime, root, out, actors, after_pid):
    sources = verify_runtime(runtime)
    reference = (root / "neural-scale/reference.json").read_bytes()
    out.mkdir(parents=False, exist_ok=False)
    reference_path = out / "reference.json"
    reference_path.write_bytes(reference)
    state = {
        "status": "waiting",
        "pid": os.getpid(),
        "actors": actors,
        "sources": sources,
        "referenceSHA256": hashlib.sha256(reference).hexdigest(),
        "dependency": {"scale-development": after_pid},
        "phases": [],
    }
    try:
        atomic(out / "status.json", state)
        while not dependencies_ready(root, state["dependency"]):
            if time.time() >= TRAINING_END:
                raise TimeoutError("Training cutoff reached while waiting")
            time.sleep(10)
        deadline = min(TRAINING_END, time.time() + 7200)
        if time.time() >= deadline:
            raise TimeoutError("Training window closed")
        state.update(status="running", deadline=deadline)
        for phase, command in commands(runtime, reference_path, out, actors, deadline):
            verify_runtime(runtime)
            if reference_path.read_bytes() != reference:
                raise ValueError("Frozen reference changed")
            if time.time() >= deadline:
                raise TimeoutError("Data stage deadline reached")
            state["phase"] = phase
            with (out / f"{phase}.log").open("x") as log:
                process = subprocess.Popen(
                    command, stdout=log, stderr=subprocess.STDOUT
                )
                state["childPid"] = process.pid
                atomic(out / "status.json", state)
                try:
                    code = process.wait(timeout=max(1, deadline - time.time()))
                except subprocess.TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                    raise
            state["phases"].append(
                {"phase": phase, "returncode": code, "finishedAt": time.time()}
            )
            if code:
                raise RuntimeError(f"{phase} exited {code}")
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
    parser.add_argument("--after-pid", type=int, required=True)
    args = parser.parse_args()
    if args.after_pid <= 0:
        parser.error("Positive dependency PID required")
    run(
        args.runtime.resolve(),
        args.root.resolve(),
        args.out.resolve(),
        args.actors,
        args.after_pid,
    )
