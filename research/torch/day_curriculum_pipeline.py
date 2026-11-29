"""Frozen matched curriculum fit, portability and complete development comparison."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from day_program import TRAINING_END, Bridge, atomic, summary, verify_runtime
from train_day_curriculum import ARMS, SEEDS, SNAPSHOTS
from validate_day_scale import CORE, dependencies_ready

SCENARIOS = {
    "team": (256, "match", "team", None),
    "mixed": (128, "match", "mixed", None),
    "duo": (128, "match", "duo", None),
    "small": (128, "round", "team", "small"),
    "large": (128, "round", "team", "large"),
}


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def catalog(root, fit):
    status = read(fit / "status.json")
    prior = read(root / "scale-development/manifest.json")
    if (
        status["status"] != "complete"
        or read(root / "scale-development/status.json")["status"] != "complete"
    ):
        raise ValueError("Complete fits and previous comparison required")
    parameters = read(root / "neural-scale/reference.json")["parameters"]
    models, provenance, artifacts = [], [], {}
    for arm, weight in ARMS.items():
        for seed in SEEDS:
            for epoch in SNAPSHOTS:
                path = fit / f"model-{arm}-{seed}-{epoch:02}.json"
                model = read(path)
                expected = {
                    "arm": arm,
                    "stressWeight": weight,
                    "seed": seed,
                    "epoch": epoch,
                    "data": status["data"],
                }
                if any(model.get(key) != value for key, value in expected.items()):
                    raise ValueError("Snapshot identity or dataset differs")
                checksum = digest(path)
                for prefix in ("parity", "stress-parity"):
                    fixture = fit / f"{prefix}-{arm}-{seed}-{epoch:02}.json"
                    if read(fixture)["modelSHA256"] != checksum:
                        raise ValueError("Snapshot differs from portability fixture")
                    artifacts[str(fixture)] = digest(fixture)
                artifacts[str(path)] = checksum
                for threshold in (10, 20):
                    models.append(
                        {
                            "kind": "neural",
                            "path": str(path),
                            "parameters": parameters,
                            "threshold": threshold,
                        }
                    )
                    provenance.append({**expected, "threshold": threshold})
    for index, name in (
        (16, "retained-natural"),
        (22, "retained-early"),
        (1, "selected-compact"),
    ):
        model = prior["models"][index]
        if isinstance(model, dict):
            path = Path(model["path"])
            if digest(path) != prior["artifacts"][str(path)]:
                raise ValueError("Retained reference artifact changed")
            artifacts[str(path)] = digest(path)
        models.append(model)
        provenance.append({"kind": name, "scaleIndex": index})
    artifacts[str(fit / "status.json")] = digest(fit / "status.json")
    artifacts[str(root / "scale-development/manifest.json")] = digest(
        root / "scale-development/manifest.json"
    )
    return models, provenance, artifacts


def execute(command, log_path, deadline):
    if time.time() >= deadline:
        raise TimeoutError("Curriculum phase deadline reached")
    with log_path.open("x") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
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
    if code:
        raise RuntimeError(f"Phase {log_path.stem} exited {code}")


def run(runtime, root, out, actors, after_pid):
    sources = verify_runtime(runtime)
    prior_path = root / "scale-development/manifest.json"
    prior = read(prior_path)
    references = {str(prior_path): digest(prior_path)}
    for index in (16, 22):
        path = Path(prior["models"][index]["path"])
        if digest(path) != prior["artifacts"][str(path)]:
            raise ValueError("Retained artifact changed before scheduling")
        references[str(path)] = digest(path)
    reference_path = root / "neural-scale/reference.json"
    references[str(reference_path)] = digest(reference_path)
    out.mkdir(parents=False, exist_ok=False)
    state = {
        "status": "waiting",
        "pid": os.getpid(),
        "sources": sources,
        "dependency": {"declaration-data": after_pid},
        "phases": [],
        "completed": [],
        "referenceArtifacts": references,
    }
    bridge = None
    try:
        atomic(out / "status.json", state)
        while not dependencies_ready(root, state["dependency"]):
            if time.time() >= TRAINING_END:
                raise TimeoutError("Training cutoff reached while waiting")
            time.sleep(10)
        verify_runtime(runtime)
        data_sources = read(root / "declaration-data/status.json")["sources"]
        # Neural policy gained only an optional declaration-disable argument.
        # The engine, compact policy and observation encoding must still match.
        for file in CORE[:-1]:
            if sources[file] != data_sources[file]:
                raise ValueError("Engine/features/reference changed after generation")
        data_artifacts = dict(references)
        for split in (
            "neural-scale/train",
            "neural-scale/validation",
            "declaration-data/train",
            "declaration-data/validation",
        ):
            path = root / split
            manifest, audit = read(path / "manifest.json"), read(path / "audit.json")
            if (
                manifest["status"] != "complete"
                or not audit["passed"]
                or audit["manifestSHA256"] != digest(path / "manifest.json")
            ):
                raise ValueError("Incomplete/unsealed curriculum input")
            for name in ("manifest.json", "audit.json"):
                data_artifacts[str(path / name)] = digest(path / name)
        deadline = min(TRAINING_END, time.time() + 3 * 3600)
        state.update(status="running", deadline=deadline, dataArtifacts=data_artifacts)

        def verify_inputs(extra=None):
            verify_runtime(runtime)
            for group in (data_artifacts, extra or {}):
                for path, expected in group.items():
                    if digest(Path(path)) != expected:
                        raise ValueError("Frozen curriculum artifact changed")

        def phase(name, command):
            verify_inputs()
            state["phase"] = name
            atomic(out / "status.json", state)
            execute(command, out / f"{name}.log", deadline)
            state["phases"].append({"phase": name, "finishedAt": time.time()})
            atomic(out / "status.json", state)

        fit = out / "fit"
        phase(
            "fit",
            [
                sys.executable,
                str(runtime / "research/torch/train_day_curriculum.py"),
                "--root",
                str(root),
                "--out",
                str(fit),
                "--deadline",
                str(deadline),
            ],
        )
        for arm in ARMS:
            for seed in SEEDS:
                for epoch in SNAPSHOTS:
                    stem = f"{arm}-{seed}-{epoch:02}"
                    for prefix in ("parity", "stress-parity"):
                        phase(
                            f"{prefix}-{stem}",
                            [
                                "node",
                                str(runtime / "research/day-program/neural-parity.mjs"),
                                str(fit / f"model-{stem}.json"),
                                str(fit / f"{prefix}-{stem}.json"),
                            ],
                        )
        models, provenance, artifacts = catalog(root, fit)
        atomic(
            out / "manifest.json",
            {
                "purpose": "DEVELOPMENT ONLY",
                "sources": sources,
                "models": models,
                "provenance": provenance,
                "artifacts": data_artifacts | artifacts,
                "scenarios": SCENARIOS,
                "actors": actors,
                "deadline": deadline,
            },
        )
        verify_inputs(artifacts)
        bridge = Bridge(runtime, actors, out, deadline)
        state.update(phase="comparison", actorPid=bridge.child.pid)
        for name, (pairs, mode, scenario, declaration) in SCENARIOS.items():
            for index, model in enumerate(models):
                rows = []
                for start in range(0, pairs, 128):
                    verify_inputs(artifacts)
                    state["current"] = {
                        "scenario": name,
                        "model": index,
                        "pairStart": start,
                    }
                    atomic(out / "status.json", state)
                    count = min(128, pairs - start)
                    result = bridge.request(
                        namespace=f"day-call-replay-development-20261129:{name}",
                        models=[model],
                        pairs=count,
                        pairStart=start,
                        mode=mode,
                        scenario=scenario,
                        declaration=declaration,
                        fastHistory=True,
                    )
                    chunk = result["models"][0]
                    if [row["pair"] for row in chunk] != list(
                        range(start, start + count)
                    ):
                        raise ValueError("Incomplete or misaligned curriculum chunk")
                    atomic(out / f"{name}-{index}-{start:04}.json", {"pairs": chunk})
                    rows.extend(chunk)
                report = summary(rows)
                atomic(
                    out / f"{name}-{index}.json",
                    {"mode": mode, "model": model, "report": report, "pairs": rows},
                )
                state["completed"].append(
                    {"scenario": name, "model": index, "mode": mode, **report}
                )
                atomic(out / "status.json", state)
                print(json.dumps(state["completed"][-1]), flush=True)
        verify_inputs(artifacts)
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
