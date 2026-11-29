"""Finish registered validation generation, audits and real GPU pilot training."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from day_program import TRAINING_END, atomic, verify_runtime


def run(runtime, root, deadline):
    sources = verify_runtime(runtime)
    original_sources = verify_runtime(root / "runtime-neural-pilot")
    data_files = [
        "src/game.js",
        "src/bot-structure.js",
        "src/bot-declaration.js",
        "src/messages.js",
        "research/day-program/choice-data.mjs",
        "research/day-program/choice-generator.mjs",
        "research/day-program/neural-features.js",
        "research/day-program/policy.js",
        "research/duplicate-plan/strategy.js",
        "research/bots/verify-declarations.mjs",
    ]
    if any(sources[name] != original_sources[name] for name in data_files):
        raise ValueError("Training and validation data generator source mismatch")
    if (
        json.loads((root / "neural-train/manifest.json").read_text())["status"]
        != "complete"
    ):
        raise ValueError("Existing training generation must finish first")
    if (root / "neural-pipeline.json").exists():
        raise ValueError(
            "Pipeline already exists; inspect its process/status before retrying"
        )
    state = {
        "status": "running",
        "pid": os.getpid(),
        "deadline": deadline,
        "phases": [],
        "sources": sources,
        "trainingDataSources": original_sources,
    }

    def execute(phase, command):
        state["phase"] = phase
        atomic(root / "neural-pipeline.json", state)
        with (root / f"{phase}.log").open("x") as log:
            result = subprocess.run(
                command,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=max(1, min(deadline, TRAINING_END) - time.time()),
                check=False,
            )
        state["phases"].append(
            {"phase": phase, "returncode": result.returncode, "finishedAt": time.time()}
        )
        if result.returncode:
            raise RuntimeError(f"{phase} exited {result.returncode}")

    try:
        execute(
            "neural-validation",
            [
                "node",
                str(runtime / "research/day-program/choice-generator.mjs"),
                "--out",
                str(root / "neural-validation"),
                "--model",
                str(root / "neural-reference.json"),
                "--namespace",
                "day-choice-pilot-validation-20261129",
                "--games",
                "1024",
                "--actors",
                "16",
                "--deadline",
                str(deadline),
            ],
        )
        for split in ("train", "validation"):
            execute(
                f"neural-audit-{split}",
                [
                    "node",
                    str(runtime / "research/day-program/choice-audit.mjs"),
                    str(root / f"neural-{split}"),
                ],
            )
        execute(
            "neural-fit",
            [
                sys.executable,
                str(runtime / "research/torch/train_day_choice.py"),
                "--train",
                str(root / "neural-train"),
                "--validation",
                str(root / "neural-validation"),
                "--out",
                str(root / "neural-fit"),
                "--deadline",
                str(deadline),
            ],
        )
        for seed in (202611293, 202611294):
            for epoch in (8, 16, 32, 64):
                stem = f"{seed}-{epoch:02}"
                execute(
                    f"neural-parity-{stem}",
                    [
                        "node",
                        str(runtime / "research/day-program/neural-parity.mjs"),
                        str(root / f"neural-fit/model-{stem}.json"),
                        str(root / f"neural-fit/parity-{stem}.json"),
                    ],
                )
        verify_runtime(runtime)
        state["status"] = "complete"
    except Exception as error:
        state["status"] = "failed"
        state["error"] = repr(error)
        raise
    finally:
        atomic(root / "neural-pipeline.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--deadline", type=float, required=True)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.root.resolve(), args.deadline)
