"""Registered warm-start fit/parity and complete matched-anchor evaluation."""

import argparse
import os
import sys
import time
from pathlib import Path

from day_curriculum_pipeline import SCENARIOS, digest, execute, read
from day_program import TRAINING_END, Bridge, atomic, summary, verify_runtime
from day_residual_pipeline import PARENT_CORE, receipt_ready, references
from train_day_teacher import ANCHORS, PARENT_SHA256, SEEDS, SNAPSHOTS


def previous_ready(root, receipt):
    if not receipt.exists():
        return False
    evidence = read(receipt)
    if evidence["exitCode"] != 0 or evidence["verifiedSession"] != 53036:
        raise ValueError("Calibration process did not exit successfully")
    for name in ("manifest.json", "status.json"):
        if digest(root / "declaration-calibration" / name) != evidence[name]:
            raise ValueError("Calibration changed after successful exit")
    if read(root / "declaration-calibration/status.json")["status"] != "complete":
        raise ValueError("Calibration incomplete")
    return True


def catalog(parent, fit):
    state = read(fit / "status.json")
    if (
        state["status"] != "complete"
        or state["parentSHA256"] != PARENT_SHA256
        or state["seeds"] != list(SEEDS)
        or state["anchors"] != list(ANCHORS)
        or state["snapshots"] != list(SNAPSHOTS)
        or state["epochs"] != 4
    ):
        raise ValueError("Incomplete or wrong teacher fit")
    initial, original = read(fit / "initial-model.json"), read(Path(parent["path"]))
    if any(
        initial[key] != original[key]
        for key in ("featureVersion", "mean", "scale", "layers")
    ):
        raise ValueError("Initial teacher parameters changed")
    artifacts = {
        str(fit / name): digest(fit / name)
        for name in ("status.json", "initial-model.json", "initial-parity.json")
    }
    models, provenance = [], []
    for anchor in ANCHORS:
        for seed in SEEDS:
            for epoch in SNAPSHOTS:
                stem = f"a{anchor}-{seed}-{epoch:02}"
                path, parity = fit / f"model-{stem}.json", fit / f"parity-{stem}.json"
                model = read(path)
                expected = {
                    "anchor": anchor,
                    "seed": seed,
                    "epoch": epoch,
                    "data": state["data"],
                    "parentSHA256": PARENT_SHA256,
                }
                if any(model.get(key) != value for key, value in expected.items()):
                    raise ValueError("Wrong teacher snapshot")
                if read(parity)["modelSHA256"] != digest(path):
                    raise ValueError("Teacher parity artifact changed")
                if (
                    model["mean"] != original["mean"]
                    or model["scale"] != original["scale"]
                ):
                    raise ValueError("Teacher normalization changed")
                artifacts.update({str(p): digest(p) for p in (path, parity)})
                models.append(
                    {
                        "kind": "neural",
                        "path": str(path),
                        "parameters": parent["parameters"],
                        "threshold": 10,
                    }
                )
                provenance.append({**expected, "threshold": 10})
    models.append(parent)
    provenance.append({"kind": "retained-natural", "scaleIndex": 16})
    return models, provenance, artifacts


def run(runtime, root, out, actors, receipt):
    if not 1 <= actors <= 16 or time.time() >= TRAINING_END:
        raise ValueError("Invalid actors or training cutoff reached")
    sources = verify_runtime(runtime)
    parent, artifacts = references(root)
    if digest(Path(parent["path"])) != PARENT_SHA256:
        raise ValueError("Registered teacher changed")
    if not receipt_ready(root, root / "parent-data/exit-receipt.json", "parent-data"):
        raise ValueError("Teacher training data has no actual exit receipt")
    data_state = read(root / "parent-data/status.json")
    if data_state["status"] != "complete":
        raise ValueError("Incomplete teacher data")
    for name in PARENT_CORE:
        if sources[name] != data_state["sources"][name]:
            raise ValueError("Frozen teacher data/inference semantics changed")
    for split, count in (("train", 32768), ("validation", 4096)):
        directory = root / "parent-data" / split
        manifest, audit = (
            read(directory / "manifest.json"),
            read(directory / "audit.json"),
        )
        if (
            manifest["status"] != "complete"
            or manifest["games"] != count
            or manifest["completedGames"] != count
            or not audit["passed"]
            or audit["manifestSHA256"] != digest(directory / "manifest.json")
            or manifest.get("parentSHA256") != PARENT_SHA256
            or manifest.get("parentThreshold") != 10
        ):
            raise ValueError("Invalid teacher data boundary")
        for name in ("manifest.json", "audit.json", "parent.json"):
            artifacts[str(directory / name)] = digest(directory / name)
    deadline = min(TRAINING_END, time.time() + 3 * 3600)
    out.mkdir(parents=False, exist_ok=False)
    state = {
        "status": "running",
        "pid": os.getpid(),
        "deadline": deadline,
        "sources": sources,
        "artifacts": artifacts,
        "phases": [],
        "completed": [],
    }
    bridge = None

    def verify():
        verify_runtime(runtime)
        for path, expected in artifacts.items():
            if digest(Path(path)) != expected:
                raise ValueError("Frozen teacher artifact changed")

    def phase(name, command):
        verify()
        state["phase"] = name
        atomic(out / "status.json", state)
        execute(command, out / f"{name}.log", deadline)
        state["phases"].append({"phase": name, "finishedAt": time.time()})
        atomic(out / "status.json", state)

    try:
        fit = out / "fit"
        phase(
            "fit",
            [
                sys.executable,
                str(runtime / "research/torch/train_day_teacher.py"),
                "--train",
                str(root / "parent-data/train"),
                "--validation",
                str(root / "parent-data/validation"),
                "--parent",
                parent["path"],
                "--out",
                str(fit),
                "--deadline",
                str(deadline),
            ],
        )
        parity_script = str(runtime / "research/day-program/neural-parity.mjs")
        phase(
            "parity-initial",
            [
                "node",
                parity_script,
                str(fit / "initial-model.json"),
                str(fit / "initial-parity.json"),
            ],
        )
        for anchor in ANCHORS:
            for seed in SEEDS:
                for epoch in SNAPSHOTS:
                    stem = f"a{anchor}-{seed}-{epoch:02}"
                    phase(
                        f"parity-{stem}",
                        [
                            "node",
                            parity_script,
                            str(fit / f"model-{stem}.json"),
                            str(fit / f"parity-{stem}.json"),
                        ],
                    )
        models, provenance, fitted = catalog(parent, fit)
        if read(fit / "status.json")["data"] != [
            digest(root / "parent-data" / split / "manifest.json")
            for split in ("train", "validation")
        ]:
            raise ValueError("Teacher fit used different data")
        artifacts.update(fitted)
        state["phase"] = "waiting-for-calibration-exit"
        atomic(out / "status.json", state)
        while not previous_ready(root, receipt):
            if time.time() >= deadline:
                raise TimeoutError(
                    "Teacher pipeline deadline reached waiting for actor pool"
                )
            time.sleep(10)
        artifacts[str(receipt)] = digest(receipt)
        for name in ("manifest.json", "status.json"):
            p = root / "declaration-calibration" / name
            artifacts[str(p)] = digest(p)
        verify()
        atomic(
            out / "manifest.json",
            {
                "purpose": "DEVELOPMENT ONLY",
                "sources": sources,
                "models": models,
                "provenance": provenance,
                "artifacts": artifacts,
                "scenarios": SCENARIOS,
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
                    state["current"] = {
                        "scenario": scenario,
                        "model": index,
                        "pairStart": start,
                    }
                    atomic(out / "status.json", state)
                    result = bridge.request(
                        namespace=f"day-teacher-preservation-20261129-v1:{scenario}",
                        models=[model],
                        pairs=128,
                        pairStart=start,
                        mode=mode,
                        scenario=configuration,
                        declaration=declaration,
                        fastHistory=True,
                    )
                    chunk = result["models"][0]
                    if [row["pair"] for row in chunk] != list(
                        range(start, start + 128)
                    ):
                        raise ValueError("Incomplete teacher comparison chunk")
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
        args.actors,
        args.receipt.resolve(),
    )
