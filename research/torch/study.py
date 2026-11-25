"""Run a matched four-profile pilot, then the predeclared combined long run.

Use only in a frozen source directory. Existing live experiments are not touched.
"""

import argparse
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

from train import atomic, digest


def run(args):
    root = Path(args.out).resolve()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    pointer = root / "study.json"
    if pointer.exists():
        if not args.resume:
            raise ValueError("Study exists; explicit resume required")
        state = json.loads(pointer.read_text())
        if state["status"] == "complete":
            raise ValueError("Study already complete")
        args.deadline = state["deadline"]
    else:
        state = {
            "schema": 1,
            "status": "running",
            "namespace": "six-t-improvement-" + str(uuid.uuid4()),
            "deadline": args.deadline,
            "profiles": ["control", "diverse", "anchored", "combined"],
            "primary": "combined",
            "pilot": {
                "warmRounds": 1000,
                "trainRounds": 256,
                "validationPairs": 32,
                "finalPairs": 8,
                "actors": 4,
            },
            "completed": [],
            "note": "Pilot is engineering/development evidence, not a model selection tournament. Combined long-run primary predeclared; independent long-run decks. No deployment.",
        }
    initial = root / "pilot-control" / "initial.json"
    try:
        for profile in [*state["profiles"], "extended-combined"]:
            if profile in state["completed"]:
                continue
            output = root / (
                profile if profile.startswith("extended") else "pilot-" + profile
            )
            report = output / "final-report.json"
            if report.exists() and json.loads(report.read_text()).get("complete"):
                state["completed"].append(profile)
                continue
            extended = profile.startswith("extended")
            command = [
                sys.executable,
                "research/torch/train.py",
                f"--profile={'combined' if extended else profile}",
                f"--out={output}",
                f"--deadline={args.deadline}",
                f"--template={args.template}",
                "--device=mps",
                "--actors=4",
                "--warm-rounds=1000",
                f"--namespace={state['namespace']}:{'extended' if extended else 'pilot'}",
                f"--train-rounds={0 if extended else 256}",
                f"--validation-pairs={256 if extended else 32}",
                f"--final-pairs={1000 if extended else 8}",
            ]
            if profile != "control":
                command.append(f"--initial={initial}")
            if (output / "checkpoint.json").exists():
                if (output / "final-manifest.json").exists():
                    raise ValueError(
                        "Interrupted final evaluation; preserve partial results and review"
                    )
                command.append("--resume")
            state.update(
                profile=profile,
                command=command,
                cwd=str(Path.cwd()),
                updatedAt=time.time(),
                pid=os.getpid(),
            )
            atomic(pointer, state)
            with (root / f"{profile}.log").open("ab") as log:
                child = subprocess.Popen(command, stdout=log, stderr=log)
                state["childPid"] = child.pid
                atomic(pointer, state)
                code = child.wait()
            if (
                code
                or not report.exists()
                or not json.loads(report.read_text()).get("complete")
            ):
                raise RuntimeError(
                    f"Incomplete profile {profile}; inspect its status/log"
                )
            state["completed"].append(profile)
            state[profile] = {"report": str(report), "hash": digest(report)}
            atomic(pointer, state)
        state.update(status="complete", finishedAt=time.time())
    except Exception as error:
        state.update(status="failed", error=str(error), updatedAt=time.time())
        raise
    finally:
        atomic(pointer, state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--deadline", required=True, type=float)
    parser.add_argument("--template", required=True)
    parser.add_argument("--resume", action="store_true")
    run(parser.parse_args())
