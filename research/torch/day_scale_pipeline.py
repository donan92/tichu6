"""Execute the fixed larger-data development extension with durable phase records."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from day_program import TRAINING_END, atomic, verify_runtime


def run(runtime, reference, out, actors, deadline, after_status=None, after_pid=None):
    sources = verify_runtime(runtime)
    raw = reference.read_bytes()
    out.mkdir(parents=False, exist_ok=False)
    (out / "reference.json").write_bytes(raw)
    state = {
        "status": "running",
        "pid": os.getpid(),
        "actors": actors,
        "deadline": deadline,
        "referenceSHA256": hashlib.sha256(raw).hexdigest(),
        "sources": sources,
        "phases": [],
    }

    def execute(phase, command):
        state["phase"] = phase
        with (out / f"{phase}.log").open("x") as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            state["childPid"] = process.pid
            atomic(out / "status.json", state)
            try:
                code = process.wait(
                    timeout=max(1, min(deadline, TRAINING_END) - time.time())
                )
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

    try:
        if after_status is not None:
            state["status"] = "waiting"
            state["phase"] = "waiting-for-compact-comparison"
            state["dependency"] = {"path": str(after_status), "pid": after_pid}
            atomic(out / "status.json", state)
            while True:
                if time.time() >= min(deadline, TRAINING_END):
                    raise TimeoutError("Deadline while waiting for the actor pool")
                dependency = json.loads(after_status.read_text())
                if dependency.get("pid") != after_pid:
                    raise ValueError("Dependency identity changed")
                try:
                    os.kill(after_pid, 0)
                except ProcessLookupError:
                    if dependency["status"] != "complete":
                        raise RuntimeError("Dependency stopped without completing")
                    break
                time.sleep(10)
            verify_runtime(runtime)
            state["status"] = "running"
        for split, games in (("train", 65536), ("validation", 8192)):
            execute(
                f"generate-{split}",
                [
                    "node",
                    str(runtime / "research/day-program/choice-generator.mjs"),
                    "--out",
                    str(out / split),
                    "--model",
                    str(out / "reference.json"),
                    "--namespace",
                    f"day-choice-scale-{split}-20261129",
                    "--games",
                    str(games),
                    "--actors",
                    str(actors),
                    "--deadline",
                    str(deadline),
                    "--fast-history",
                ],
            )
            execute(
                f"audit-{split}",
                [
                    "node",
                    str(runtime / "research/day-program/choice-audit.mjs"),
                    str(out / split),
                ],
            )
        execute(
            "fit",
            [
                sys.executable,
                str(runtime / "research/torch/train_day_choice.py"),
                "--train",
                str(out / "train"),
                "--validation",
                str(out / "validation"),
                "--out",
                str(out / "fit"),
                "--deadline",
                str(deadline),
                "--epochs",
                "16",
                "--snapshots",
                "1,2,4,8,16",
                "--seeds",
                "202611295,202611296",
            ],
        )
        for seed in (202611295, 202611296):
            for epoch in (1, 2, 4, 8, 16):
                stem = f"{seed}-{epoch:02}"
                execute(
                    f"parity-{stem}",
                    [
                        "node",
                        str(runtime / "research/day-program/neural-parity.mjs"),
                        str(out / f"fit/model-{stem}.json"),
                        str(out / f"fit/parity-{stem}.json"),
                    ],
                )
        verify_runtime(runtime)
        state["status"] = "complete"
    except Exception as error:
        state["status"] = "failed"
        state["error"] = repr(error)
        raise
    finally:
        atomic(out / "status.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=14)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--after-status", type=Path)
    parser.add_argument("--after-pid", type=int)
    args = parser.parse_args()
    if bool(args.after_status) != bool(args.after_pid) or (
        args.after_pid is not None and args.after_pid <= 0
    ):
        parser.error("Provide both a dependency status path and a positive process ID")
    run(
        args.runtime.resolve(),
        args.reference.resolve(),
        args.out.resolve(),
        args.actors,
        args.deadline,
        args.after_status.resolve() if args.after_status else None,
        args.after_pid,
    )
