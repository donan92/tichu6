"""Run the registered unopened full-match confirmation; never select or deploy."""

import argparse
import hashlib
import json
import math
import os
import time
from pathlib import Path

from day_program import TRAINING_END, Bridge, atomic, verify_runtime

DEADLINE = TRAINING_END + 3 * 3600
BASELINE = [0.5, 0.5, -1, 100, 20, 35, 0.5, -20, 0]
NAMESPACE = "day-final-confirmation-20261130"
COUNTS = {"team": 4096, "mixed": 1024, "duo": 512, "legacy": 512}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_rows(rows, start, count):
    if not isinstance(rows, list) or len(rows) != count:
        raise ValueError("Incomplete confirmation chunk")
    for index, row in enumerate(rows):
        if row.get("pair") != start + index or len(row.get("results", [])) != 2:
            raise ValueError("Unpaired or misaligned confirmation result")
        for result in row["results"]:
            margin = result.get("margin")
            if (
                type(margin) not in (int, float)
                or not math.isfinite(margin)
                or margin == 0
                or result.get("win") != int(margin > 0)
                or not 1 <= result.get("rounds", 0) <= 80
                or not 1 <= result.get("moves", 0) <= 160000
                or len(result.get("traceSHA256", "")) != 64
            ):
                raise ValueError("Invalid or incomplete full-match result")


def comparisons(models):
    if not 1 <= len(models) <= 2:
        raise ValueError("Freeze one or two finalists")
    tasks = []
    for index, model in enumerate(models):
        for name, pairs in COUNTS.items():
            tasks.append(
                {
                    "name": f"{name}-{index}",
                    "pairs": pairs,
                    "request": {
                        "namespace": f"{NAMESPACE}:{name}",
                        "scenario": "team" if name == "legacy" else name,
                        "models": [model],
                        **(
                            {"opponent": {"kind": "legacy"}} if name == "legacy" else {}
                        ),
                    },
                }
            )
    tasks.append(
        {
            "name": "legacy-reference",
            "pairs": 512,
            "request": {
                "namespace": f"{NAMESPACE}:legacy",
                "scenario": "team",
                "models": [BASELINE],
                "opponent": {"kind": "legacy"},
            },
        }
    )
    if len(models) == 2:
        tasks.append(
            {
                "name": "direct",
                "pairs": 1024,
                "request": {
                    "namespace": f"{NAMESPACE}:direct",
                    "scenario": "team",
                    "models": [models[0]],
                    "opponent": models[1],
                },
            }
        )
    return tasks


def freeze_config(config):
    finalists = config["finalists"]
    if not 1 <= len(finalists) <= 2:
        raise ValueError("Expected one or two finalists")
    artifacts = {}
    for finalist in finalists:
        if not finalist.get("id") or not finalist.get("selectionEvidence"):
            raise ValueError("Missing development selection evidence")
        model = finalist["model"]
        parameters = model if isinstance(model, list) else model["parameters"]
        if (
            len(parameters) != 9
            or not all(type(x) in (int, float) and math.isfinite(x) for x in parameters)
            or not 0 <= parameters[8] <= 1
        ):
            raise ValueError("Invalid compact parameters")
        if not isinstance(model, list):
            if model["kind"] not in ("neural", "residual") or not (
                math.isfinite(model["threshold"]) and model["threshold"] >= 0
            ):
                raise ValueError("Invalid learned finalist")
            if "declarations" in model:
                calls = model["declarations"]
                if (
                    model["kind"] != "neural"
                    or not isinstance(calls, dict)
                    or set(calls) != {"small", "large"}
                    or not all(
                        type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 20
                        for x in calls.values()
                    )
                ):
                    raise ValueError("Invalid declaration calibration")
            paths = [model["path"]]
            if model["kind"] == "residual":
                paths.append(model["parentPath"])
            for value in paths:
                path = Path(value)
                if not path.is_absolute():
                    raise ValueError("Use an absolute frozen model path")
                artifacts[str(path)] = digest(path)
        # Actual evidence remains inspectable; a boolean is not a preflight report.
        for key in ("selectionEvidence", "preflightEvidence"):
            path = Path(finalist[key])
            if not path.is_absolute() or not path.is_file():
                raise ValueError(f"Missing {key} artifact")
            artifacts[str(path)] = digest(path)
    if len({item["id"] for item in finalists}) != len(finalists):
        raise ValueError("Finalist IDs must be distinct")
    return artifacts


def run(runtime, config_path, out, actors, resume=False):
    now = time.time()
    if not TRAINING_END <= now < DEADLINE:
        raise ValueError("Final confirmation is outside the registered time window")
    sources = verify_runtime(runtime)
    config = json.loads(config_path.read_text())
    artifacts = freeze_config(config)
    tasks = comparisons([item["model"] for item in config["finalists"]])
    manifest = {
        "purpose": "FINAL CONFIRMATION; no tuning or automatic deployment",
        "config": config,
        "configSHA256": digest(config_path),
        "sources": sources,
        "runtime": str(runtime),
        "artifacts": artifacts,
        "tasks": tasks,
        "trainingCutoff": TRAINING_END,
        "deadline": DEADLINE,
        "bootstrap": {"resamples": 10000, "seed": 20261130, "confidence": 0.975},
    }
    if resume:
        if json.loads((out / "manifest.json").read_text()) != manifest:
            raise ValueError("Resume must use identical frozen confirmation inputs")
    else:
        out.mkdir(parents=False, exist_ok=False)
        atomic(out / "manifest.json", manifest)
    manifest_hash = digest(out / "manifest.json")
    lock = out / "running.lock"
    # A stale lock requires verified process termination and explicit removal.
    with lock.open("x") as handle:
        handle.write(str(os.getpid()) + "\n")
    bridge = None
    status = {"status": "running", "pid": os.getpid(), "completed": []}
    journal_path = out / "chunks.json"

    def verify_inputs():
        if digest(config_path) != manifest["configSHA256"]:
            raise ValueError("Final config changed")
        verify_runtime(runtime)
        for name, expected in artifacts.items():
            if digest(Path(name)) != expected:
                raise ValueError("Frozen final artifact changed")

    try:
        journal = (
            json.loads(journal_path.read_text())
            if journal_path.exists()
            else {"manifestSHA256": manifest_hash, "hashes": {}}
        )
        if journal["manifestSHA256"] != manifest_hash:
            raise ValueError("Chunk journal belongs to a different manifest")
        bridge = Bridge(runtime, actors, out, DEADLINE)
        status["actorPid"] = bridge.child.pid
        for task in tasks:
            rows, chunk_hashes = [], {}
            for start in range(0, task["pairs"], 128):
                if time.time() >= DEADLINE:
                    raise TimeoutError("Final confirmation deadline reached")
                verify_inputs()
                count = min(128, task["pairs"] - start)
                request = {
                    **task["request"],
                    "pairs": count,
                    "pairStart": start,
                    "mode": "match",
                    "fastHistory": True,
                }
                chunk_path = out / f"{task['name']}-{start:04}.json"
                status["current"] = {"comparison": task["name"], "pairStart": start}
                atomic(out / "status.json", status)
                if chunk_path.exists():
                    if journal["hashes"].get(chunk_path.name) != digest(chunk_path):
                        raise ValueError("Saved chunk is changed or not journaled")
                    chunk = json.loads(chunk_path.read_text())
                    if (
                        chunk["manifestSHA256"] != manifest_hash
                        or chunk["request"] != request
                    ):
                        raise ValueError("Saved chunk belongs to different inputs")
                else:
                    if chunk_path.name in journal["hashes"]:
                        raise ValueError(
                            "Journaled chunk is missing; preserve final evidence"
                        )
                    result = bridge.request(**request)
                    chunk = {
                        "manifestSHA256": manifest_hash,
                        "request": request,
                        "pairs": result["models"][0],
                    }
                    validate_rows(chunk["pairs"], start, count)
                    verify_inputs()
                    atomic(chunk_path, chunk)
                    journal["hashes"][chunk_path.name] = digest(chunk_path)
                    atomic(journal_path, journal)
                validate_rows(chunk["pairs"], start, count)
                chunk_hashes[chunk_path.name] = digest(chunk_path)
                rows.extend(chunk["pairs"])
            validate_rows(rows, 0, task["pairs"])
            atomic(
                out / f"{task['name']}.json",
                {
                    "manifestSHA256": manifest_hash,
                    "chunks": chunk_hashes,
                    "pairs": rows,
                },
            )
            status["completed"].append(task["name"])
            atomic(out / "status.json", status)
        verify_inputs()
        status["status"] = "complete"
    except Exception as error:
        status["status"] = "failed"
        status["error"] = repr(error)
        raise
    finally:
        if bridge is not None:
            bridge.close()
        atomic(out / "status.json", status)
        lock.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=16)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    run(
        args.runtime.resolve(),
        args.config.resolve(),
        args.out.resolve(),
        args.actors,
        args.resume,
    )
