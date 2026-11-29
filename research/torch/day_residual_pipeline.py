"""Registered residual or stronger-parent fit, parity and complete comparison."""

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
PARENT_CORE = CORE + (
    "src/messages.js",
    "research/day-program/choice-data.mjs",
    "research/day-program/choice-generator.mjs",
    "research/day-program/choice-audit.mjs",
)
PROGRAMS = {
    "residual": {"seeds": SEEDS, "snapshots": SNAPSHOTS, "thresholds": (20, 40)},
    "parent": {
        "seeds": (202611301, 202611302),
        "snapshots": (1, 2, 4),
        "thresholds": (10, 20),
    },
}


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


def catalog(root, fit, kind="residual"):
    program = PROGRAMS[kind]
    parent, artifacts = references(root)
    status = read(fit / "status.json")
    if status["status"] != "complete":
        raise ValueError("Incomplete residual fit")
    models, provenance = [], []
    for seed in program["seeds"]:
        for epoch in program["snapshots"]:
            stem = f"{seed}-{epoch:02}"
            path, parity = fit / f"model-{stem}.json", fit / f"parity-{stem}.json"
            model = read(path)
            expected = {"seed": seed, "epoch": epoch, "data": status["data"]}
            if any(model.get(k) != v for k, v in expected.items()):
                raise ValueError("Residual snapshot identity differs")
            if read(parity)["modelSHA256"] != digest(path):
                raise ValueError("Residual portability fixture differs")
            artifacts.update({str(p): digest(p) for p in (path, parity)})
            for threshold in program["thresholds"]:
                models.append(
                    {
                        "kind": "residual" if kind == "residual" else "neural",
                        "path": str(path),
                        **(
                            {"parentPath": parent["path"]} if kind == "residual" else {}
                        ),
                        "parameters": parent["parameters"],
                        "threshold": threshold,
                    }
                )
                provenance.append({**expected, "threshold": threshold})
    models.append(parent)
    provenance.append({"kind": "retained-natural", "scaleIndex": 16})
    artifacts[str(fit / "status.json")] = digest(fit / "status.json")
    return models, provenance, artifacts


def receipt_ready(root, receipt, directory="residual-data"):
    if not receipt.exists():
        return False
    evidence = read(receipt)
    if evidence["exitCode"] != 0:
        raise ValueError("Data process did not exit successfully")
    for split in ("train", "validation"):
        for name in ("manifest.json", "audit.json"):
            path = root / directory / split / name
            if digest(path) != evidence["outputs"][split][name]:
                raise ValueError("Data changed after verified process exit")
    return True


def run(runtime, root, out, actors, receipt, kind="residual"):
    if kind not in PROGRAMS or not 1 <= actors <= 16:
        raise ValueError("Unknown registered program or actor count")
    program = PROGRAMS[kind]
    data_root = root / f"{kind}-data"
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
        "kind": kind,
    }
    bridge = None
    try:
        atomic(out / "status.json", state)
        while not receipt_ready(root, receipt, data_root.name):
            if time.time() >= TRAINING_END:
                raise TimeoutError("Training cutoff reached while waiting")
            time.sleep(10)
        artifacts = dict(pinned)
        data_status = read(data_root / "status.json") if kind == "parent" else None
        if data_status is not None:
            if data_status["status"] != "complete":
                raise ValueError("Parent data pipeline incomplete")
            for name in PARENT_CORE:
                if sources[name] != data_status["sources"][name]:
                    raise ValueError("Generated policy/engine/features changed")
            artifacts[str(data_root / "status.json")] = digest(
                data_root / "status.json"
            )
        for split, purpose in (("train", "training"), ("validation", "validation")):
            directory = data_root / split
            manifest, audit = (
                read(directory / "manifest.json"),
                read(directory / "audit.json"),
            )
            if (
                manifest["status"] != "complete"
                or not audit["passed"]
                or audit["manifestSHA256"] != digest(directory / "manifest.json")
            ):
                raise ValueError("Invalid data boundary")
            if kind == "residual":
                config = manifest["config"]
                if (
                    config["purpose"] != purpose
                    or not config["variedContext"]
                    or config["modelSHA256"] != digest(Path(parent["path"]))
                ):
                    raise ValueError("Invalid residual data boundary")
                for name in CORE:
                    if sources[name] != manifest["sources"][name]:
                        raise ValueError("Generated policy/engine/features changed")
            else:
                expected = {
                    "continuation": "neural-parent-v1",
                    "parentSHA256": digest(Path(parent["path"])),
                    "parentThreshold": 10,
                    "modelSHA256": digest(root / "neural-scale/reference.json"),
                    "games": 32768 if split == "train" else 4096,
                    "namespace": f"day-parent-{'TRAIN' if split == 'train' else 'validation'}-20261129-v1",
                }
                if any(manifest.get(key) != value for key, value in expected.items()):
                    raise ValueError("Invalid parent continuation data boundary")
                if digest(directory / "parent.json") != expected["parentSHA256"]:
                    raise ValueError("Sealed parent changed")
                artifacts[str(directory / "parent.json")] = digest(
                    directory / "parent.json"
                )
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
                str(
                    runtime
                    / f"research/torch/train_day_{'residual' if kind == 'residual' else 'choice'}.py"
                ),
                "--train",
                str(data_root / "train"),
                "--validation",
                str(data_root / "validation"),
                "--out",
                str(fit),
                "--deadline",
                str(deadline),
                *(
                    []
                    if kind == "residual"
                    else [
                        "--seeds",
                        ",".join(map(str, program["seeds"])),
                        "--epochs",
                        "4",
                        "--snapshots",
                        "1,2,4",
                    ]
                ),
            ],
        )
        for seed in program["seeds"]:
            for epoch in program["snapshots"]:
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
        models, provenance, fitted = catalog(root, fit, kind)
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
                        namespace=f"day-{kind}-development-20261129-v1:{name}",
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
    parser.add_argument("--kind", choices=PROGRAMS, default="residual")
    args = parser.parse_args()
    run(
        args.runtime.resolve(),
        args.root.resolve(),
        args.out.resolve(),
        args.actors,
        args.receipt.resolve(),
        args.kind,
    )
