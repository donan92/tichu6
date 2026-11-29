"""Frozen residual fit, parity and all seventeen development policies."""

import argparse
import os
import sys
import time
from pathlib import Path

from day_curriculum_pipeline import SCENARIOS, digest, execute, read
from day_program import TRAINING_END, Bridge, atomic, summary, verify_runtime
from train_day_residual import SEEDS, SNAPSHOTS

CORE = (
    "src/game.js",
    "src/bot-structure.js",
    "src/bot-declaration.js",
    "research/day-program/policy.js",
    "research/day-program/neural-policy.js",
    "research/day-program/neural-features.js",
    "research/day-program/omitted-actions.mjs",
    "research/day-program/omitted-probe.mjs",
    "research/day-program/omitted-config.mjs",
    "research/day-program/simulation.mjs",
    "research/day-program/simulation-act.js",
    "research/duplicate-plan/strategy.js",
)


def references(root):
    prior_path = root / "scale-development/manifest.json"
    prior = read(prior_path)
    if read(root / "scale-development/status.json")["status"] != "complete":
        raise ValueError("Incomplete parent comparison")
    parent = prior["models"][16]
    path = Path(parent["path"])
    if digest(path) != prior["artifacts"][str(path)] or parent["threshold"] != 10:
        raise ValueError("Parent artifact changed")
    reference = root / "neural-scale/reference.json"
    if read(reference)["parameters"] != parent["parameters"]:
        raise ValueError("Parent parameters differ")
    return parent, {str(p): digest(p) for p in (prior_path, path, reference)}


def catalog(root, fit):
    parent, artifacts = references(root)
    status = read(fit / "status.json")
    if status["status"] != "complete":
        raise ValueError("Incomplete residual fit")
    models, provenance = [], []
    for seed in SEEDS:
        for epoch in SNAPSHOTS:
            stem = f"{seed}-{epoch:02}"
            path, parity = fit / f"model-{stem}.json", fit / f"parity-{stem}.json"
            model = read(path)
            expected = {"seed": seed, "epoch": epoch, "data": status["data"]}
            if any(model.get(k) != v for k, v in expected.items()):
                raise ValueError("Residual snapshot identity differs")
            if read(parity)["modelSHA256"] != digest(path):
                raise ValueError("Residual portability fixture differs")
            artifacts.update({str(p): digest(p) for p in (path, parity)})
            for threshold in (20, 40):
                models.append(
                    {
                        "kind": "residual",
                        "path": str(path),
                        "parentPath": parent["path"],
                        "parameters": parent["parameters"],
                        "threshold": threshold,
                    }
                )
                provenance.append({**expected, "threshold": threshold})
    models.append(parent)
    provenance.append({"kind": "retained-natural", "scaleIndex": 16})
    artifacts[str(fit / "status.json")] = digest(fit / "status.json")
    return models, provenance, artifacts


def receipt_ready(root, receipt):
    if not receipt.exists():
        return False
    evidence = read(receipt)
    if evidence["exitCode"] != 0:
        raise ValueError("Data process did not exit successfully")
    for split in ("train", "validation"):
        for name in ("manifest.json", "audit.json"):
            path = root / "residual-data" / split / name
            if digest(path) != evidence["outputs"][split][name]:
                raise ValueError("Data changed after verified process exit")
    return True


def run(runtime, root, out, actors, receipt):
    sources = verify_runtime(runtime)
    parent, pinned = references(root)
    out.mkdir(parents=False, exist_ok=False)
    state = {
        "status": "waiting",
        "pid": os.getpid(),
        "sources": sources,
        "receipt": str(receipt),
        "referenceArtifacts": pinned,
        "phases": [],
        "completed": [],
    }
    bridge = None
    try:
        atomic(out / "status.json", state)
        while not receipt_ready(root, receipt):
            if time.time() >= TRAINING_END:
                raise TimeoutError("Training cutoff reached while waiting")
            time.sleep(10)
        artifacts = dict(pinned)
        for split, purpose in (("train", "training"), ("validation", "validation")):
            directory = root / "residual-data" / split
            manifest, audit = (
                read(directory / "manifest.json"),
                read(directory / "audit.json"),
            )
            config = manifest["config"]
            if (
                manifest["status"] != "complete"
                or not audit["passed"]
                or audit["manifestSHA256"] != digest(directory / "manifest.json")
                or config["purpose"] != purpose
                or not config["variedContext"]
                or config["modelSHA256"] != digest(Path(parent["path"]))
            ):
                raise ValueError("Invalid residual data boundary")
            for name in CORE:
                if sources[name] != manifest["sources"][name]:
                    raise ValueError("Generated policy/engine/features changed")
            for name in ("manifest.json", "audit.json"):
                artifacts[str(directory / name)] = digest(directory / name)
        deadline = min(TRAINING_END, time.time() + 3 * 3600)
        state.update(status="running", deadline=deadline, dataArtifacts=artifacts)

        def verify(extra=None):
            verify_runtime(runtime)
            for path, expected in (artifacts | (extra or {})).items():
                if digest(Path(path)) != expected:
                    raise ValueError("Frozen residual artifact changed")

        def phase(name, command):
            verify()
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
                str(runtime / "research/torch/train_day_residual.py"),
                "--train",
                str(root / "residual-data/train"),
                "--validation",
                str(root / "residual-data/validation"),
                "--out",
                str(fit),
                "--deadline",
                str(deadline),
            ],
        )
        for seed in SEEDS:
            for epoch in SNAPSHOTS:
                stem = f"{seed}-{epoch:02}"
                phase(
                    f"parity-{stem}",
                    [
                        "node",
                        str(runtime / "research/day-program/neural-parity.mjs"),
                        str(fit / f"model-{stem}.json"),
                        str(fit / f"parity-{stem}.json"),
                    ],
                )
        models, provenance, fitted = catalog(root, fit)
        atomic(
            out / "manifest.json",
            {
                "purpose": "DEVELOPMENT ONLY",
                "sources": sources,
                "models": models,
                "provenance": provenance,
                "artifacts": artifacts | fitted,
                "scenarios": SCENARIOS,
                "actors": actors,
                "deadline": deadline,
            },
        )
        verify(fitted)
        bridge = Bridge(runtime, actors, out, deadline)
        state.update(phase="comparison", actorPid=bridge.child.pid)
        for name, (pairs, mode, scenario, declaration) in SCENARIOS.items():
            for index, model in enumerate(models):
                rows = []
                for start in range(0, pairs, 128):
                    verify(fitted)
                    state["current"] = {
                        "scenario": name,
                        "model": index,
                        "pairStart": start,
                    }
                    atomic(out / "status.json", state)
                    count = min(128, pairs - start)
                    result = bridge.request(
                        namespace=f"day-residual-development-20261129-v1:{name}",
                        models=[model],
                        pairs=count,
                        pairStart=start,
                        mode=mode,
                        scenario=scenario,
                        declaration=declaration,
                        fastHistory=True,
                    )
                    chunk = result["models"][0]
                    if [r["pair"] for r in chunk] != list(range(start, start + count)):
                        raise ValueError("Incomplete residual comparison chunk")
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
                print(state["completed"][-1], flush=True)
        verify(fitted)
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
