"""Resource-gated, independently namespaced expanded parent outcome collection."""

import argparse
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

from day_curriculum_pipeline import execute
from day_program import TRAINING_END, atomic, verify_runtime
from generate_day_parent import PARENT_SHA256
from generate_day_parent import commands as parent_commands

COUNTS = {"benchmark": (4096, 512), "collect": (327680, 40960)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def check_receipt(directory, session=None):
    receipt = read(directory / "exit-receipt.json")
    if (
        receipt.get("exitCode") != 0
        or type(receipt.get("verifiedSession")) is not int
        or (session is not None and receipt["verifiedSession"] != session)
    ):
        raise ValueError("Missing successful actual process exit")
    for name in ("manifest.json", "status.json"):
        if receipt[name] != digest(directory / name):
            raise ValueError("Exit receipt artifact changed")
    if read(directory / "status.json")["status"] != "complete":
        raise ValueError("Incomplete prerequisite")
    return receipt


def commands(runtime, out, actors, deadline, mode):
    result = parent_commands(runtime, out, actors, deadline)
    for index, split, count in zip(
        (0, 2), ("TRAIN", "validation"), COUNTS[mode], strict=True
    ):
        command = result[index][1]
        namespace = (
            f"day-expanded-engineering-{split}-20261129-v1"
            if mode == "benchmark"
            else f"day-expanded-parent-{split}-20261129-v2"
        )
        command[command.index("--games") + 1] = str(count)
        command[command.index("--namespace") + 1] = namespace
    return result


def budget(benchmark, now):
    check_receipt(benchmark)
    status = read(benchmark / "status.json")
    if status["mode"] != "benchmark" or len(status["phases"]) != 4:
        raise ValueError("Wrong or incomplete resource benchmark")
    elapsed = 0
    for split, count in zip(("train", "validation"), COUNTS["benchmark"], strict=True):
        directory = benchmark / split
        manifest, audit = (
            read(directory / "manifest.json"),
            read(directory / "audit.json"),
        )
        if (
            manifest["status"] != "complete"
            or manifest["games"] != count
            or manifest["completedGames"] != count
            or manifest["actors"] != 16
            or manifest.get("parentSHA256") != PARENT_SHA256
            or manifest.get("parentThreshold") != 10
            or not audit["passed"]
            or audit["manifestSHA256"] != digest(directory / "manifest.json")
            or manifest["elapsedMs"] <= 0
            or status["completedArtifacts"][f"{split}/manifest.json"]
            != digest(directory / "manifest.json")
            or status["completedArtifacts"][f"{split}/audit.json"]
            != digest(directory / "audit.json")
        ):
            raise ValueError("Invalid resource benchmark boundary")
        elapsed += manifest["elapsedMs"] / 1000
    rate = sum(COUNTS["benchmark"]) / elapsed
    estimated = sum(COUNTS["collect"]) / rate * 1.30 + 1200
    deadline = TRAINING_END - 7200
    if now + estimated >= deadline:
        raise TimeoutError("Expansion would consume fit/development reserve")
    return {"gamesPerSecond": rate, "budgetSeconds": estimated, "deadline": deadline}


def run(runtime, root, out, mode):
    if mode not in COUNTS:
        raise ValueError("Unknown expanded data mode")
    sources = verify_runtime(runtime)
    check_receipt(root / "teacher-preservation", 77413)
    resource_budget = (
        budget(root / "expanded-engineering", time.time())
        if mode == "collect"
        else None
    )
    if resource_budget:
        benchmark_sources = read(root / "expanded-engineering/manifest.json")["sources"]
        # Only this reviewed budget wrapper and its plan changed after the
        # rejected twelvefold forecast. Generation/audit/inference are exact.
        orchestration = {
            "research/torch/generate_day_expanded.py",
            "research/day-program/EXPANDED_PARENT_DATA.md",
        }
        if set(benchmark_sources) != set(sources) or any(
            benchmark_sources[name] != checksum
            for name, checksum in sources.items()
            if name not in orchestration
        ):
            raise ValueError("Benchmark runtime differs from collection")
    deadline = (
        resource_budget["deadline"]
        if resource_budget
        else min(TRAINING_END - 7200, time.time() + 1800)
    )
    if time.time() >= deadline:
        raise TimeoutError("Expanded data window closed")
    if shutil.disk_usage(root).free < 80 * 2**30:
        raise ValueError("Insufficient disk headroom")
    parent = root / "neural-scale/fit/model-202611296-04.json"
    reference = root / "neural-scale/reference.json"
    prior = read(root / "scale-development/manifest.json")
    if (
        digest(parent) != PARENT_SHA256
        or prior["models"][16]["threshold"] != 10
        or prior["models"][16]["parameters"] != read(reference)["parameters"]
    ):
        raise ValueError("Registered expansion parent changed")
    out.mkdir(parents=False, exist_ok=False)
    for source, name in ((parent, "parent.json"), (reference, "reference.json")):
        (out / name).write_bytes(source.read_bytes())
    artifacts = {name: digest(out / name) for name in ("parent.json", "reference.json")}
    manifest = {
        "purpose": "ENGINEERING ONLY"
        if mode == "benchmark"
        else "TRAIN/validation ONLY",
        "mode": mode,
        "sources": sources,
        "artifacts": artifacts,
        "counts": COUNTS[mode],
        "actors": 16,
        "deadline": deadline,
        "resourceBudget": resource_budget,
        "prerequisites": {
            str(root / "teacher-preservation/exit-receipt.json"): digest(
                root / "teacher-preservation/exit-receipt.json"
            ),
        },
    }
    if resource_budget:
        receipt = root / "expanded-engineering/exit-receipt.json"
        manifest["prerequisites"][str(receipt)] = digest(receipt)
    atomic(out / "manifest.json", manifest)
    state = {"status": "running", "mode": mode, "pid": os.getpid(), "phases": []}
    try:
        for phase, command in commands(runtime, out, 16, deadline, mode):
            verify_runtime(runtime)
            if any(
                digest(out / name) != expected for name, expected in artifacts.items()
            ):
                raise ValueError("Frozen expansion reference changed")
            if any(digest(Path(p)) != h for p, h in manifest["prerequisites"].items()):
                raise ValueError("Prerequisite receipt changed")
            state["phase"] = phase
            atomic(out / "status.json", state)
            execute(command, out / f"{phase}.log", deadline)
            state["phases"].append(
                {"phase": phase, "returncode": 0, "finishedAt": time.time()}
            )
        verify_runtime(runtime)
        state["completedArtifacts"] = {
            f"{split}/{name}": digest(out / split / name)
            for split in ("train", "validation")
            for name in ("manifest.json", "audit.json")
        }
        state["status"] = "complete"
    except Exception as error:
        state.update(status="failed", error=repr(error))
        raise
    finally:
        atomic(out / "status.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "root", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--mode", choices=tuple(COUNTS), required=True)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.root.resolve(), args.out.resolve(), args.mode)
