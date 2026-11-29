"""Wait for verified complete data, then fit/parity/compare every registered arm."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

from day_curriculum_pipeline import SCENARIOS, digest, execute, read
from day_program import TRAINING_END, Bridge, atomic, summary, verify_runtime
from day_residual_pipeline import PARENT_CORE, references
from generate_day_expanded import check_receipt
from train_day_expanded import (
    ANCHORS,
    PARENT_SHA256,
    RATES,
    schedule,
    stem,
    validate_inputs,
)


def data_ready(root, sources):
    data = root / "expanded-parent-v2"
    status = read(data / "status.json")
    if status["status"] == "failed":
        raise ValueError("Expanded data process failed")
    if not (data / "exit-receipt.json").exists():
        return None
    check_receipt(data, 32634)
    manifest = read(data / "manifest.json")
    if (
        status["mode"] != "collect"
        or [phase.get("phase") for phase in status["phases"]]
        != [
            "generate-train",
            "audit-train",
            "generate-validation",
            "audit-validation",
        ]
        or any(phase.get("returncode") != 0 for phase in status["phases"])
    ):
        raise ValueError("Incomplete expanded data phases")
    if manifest["counts"] != [327680, 40960] or any(
        manifest["sources"][name] != sources[name]
        for name in (*PARENT_CORE, "research/day-program/declaration-policy.js")
    ):
        raise ValueError("Expanded data/inference runtime differs")
    validate_inputs((data / "train", data / "validation"))
    artifacts = {
        str(data / name): digest(data / name)
        for name in ("manifest.json", "status.json", "exit-receipt.json")
    }
    for split in ("train", "validation"):
        directory = data / split
        audit = read(directory / "audit.json")
        if not audit["passed"] or audit["manifestSHA256"] != digest(
            directory / "manifest.json"
        ):
            raise ValueError("Unsealed expanded data audit")
        for name in ("manifest.json", "audit.json"):
            if (
                digest(directory / name)
                != status["completedArtifacts"][f"{split}/{name}"]
            ):
                raise ValueError("Expanded data changed after completion")
            artifacts[str(directory / name)] = digest(directory / name)
    return artifacts


def fixed_references(root):
    parent, artifacts = references(root)
    if digest(Path(parent["path"])) != PARENT_SHA256:
        raise ValueError("Wrong expanded parent")
    result, provenance = [parent], [{"kind": "retained-natural", "scaleIndex": 16}]
    for directory, session, indices in (
        ("teacher-preservation", 77413, (4, 10)),
        ("declaration-calibration", 53036, (1,)),
    ):
        prior = root / directory
        check_receipt(prior, session)
        manifest = read(prior / "manifest.json")
        for name in ("manifest.json", "status.json", "exit-receipt.json"):
            artifacts[str(prior / name)] = digest(prior / name)
        for index in indices:
            model = manifest["models"][index]
            path = Path(model["path"])
            if (
                digest(path) != manifest["artifacts"][str(path)]
                or model["parameters"] != parent["parameters"]
                or model["threshold"] != 10
                or model["kind"] != "neural"
            ):
                raise ValueError("Retained expanded reference changed")
            if directory == "teacher-preservation":
                expected = {
                    "anchor": 0 if index == 4 else 1,
                    "seed": 202611304,
                    "epoch": 2,
                }
                if (
                    any(
                        manifest["provenance"][index].get(k) != v
                        for k, v in expected.items()
                    )
                    or "declarations" in model
                ):
                    raise ValueError("Wrong retained warm-start identity")
                provenance.append({"kind": "retained-warm", "teacherIndex": index})
            else:
                if model != {**parent, "declarations": {"large": 3.5, "small": 7}}:
                    raise ValueError("Wrong retained calibration")
                provenance.append(
                    {"kind": "retained-calibration", "calibrationIndex": 1}
                )
            artifacts[str(path)] = digest(path)
            result.append(model)
    return result, provenance, artifacts


def catalog(root, fit):
    retained, retained_provenance, artifacts = fixed_references(root)
    parent = retained[0]
    state = read(fit / "status.json")
    if (
        state["status"] != "complete"
        or state["engineering"]
        or state["schedule"] != json.loads(json.dumps(schedule()))
        or state["rates"] != list(RATES)
        or state["anchors"] != list(ANCHORS)
        or state["parentSHA256"] != PARENT_SHA256
        or len(state["history"]) != 16
        or not state["initialParameterEquality"]
    ):
        raise ValueError("Wrong or incomplete expanded fit")
    original, initial = read(Path(parent["path"])), read(fit / "initial-model.json")
    if any(
        initial[k] != original[k] for k in ("featureVersion", "mean", "scale", "layers")
    ):
        raise ValueError("Expanded fit initialization differs")
    models, provenance = [], []
    for rate_index, rate in enumerate(RATES):
        for anchor in ANCHORS:
            for seed in schedule()["seeds"]:
                for epoch in schedule()["snapshots"]:
                    name = stem(rate_index, anchor, seed, epoch)
                    path, parity = (
                        fit / f"model-{name}.json",
                        fit / f"parity-{name}.json",
                    )
                    model = read(path)
                    expected = {
                        "rateIndex": rate_index,
                        "rate": rate,
                        "anchor": anchor,
                        "seed": seed,
                        "epoch": epoch,
                        "engineering": False,
                        "parentSHA256": PARENT_SHA256,
                        "data": state["data"],
                    }
                    if any(model.get(k) != v for k, v in expected.items()) or any(
                        model[k] != original[k] for k in ("mean", "scale")
                    ):
                        raise ValueError("Wrong expanded snapshot")
                    if read(parity)["modelSHA256"] != digest(path):
                        raise ValueError("Expanded parity artifact changed")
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
    for name in ("status.json", "initial-model.json", "initial-parity.json"):
        artifacts[str(fit / name)] = digest(fit / name)
    return models + retained, provenance + retained_provenance, artifacts


def engineering_ready(root, sources):
    directory = root / "expanded-engineering-fit"
    receipt = read(directory / "exit-receipt.json")
    if (
        receipt.get("verifiedFitSession") != 42200
        or receipt.get("verifiedParitySession") != 86553
        or receipt.get("exitCode") != 0
    ):
        raise ValueError("Expanded engineering has no actual success receipt")
    for name in ("status.json", "verification.json"):
        if digest(directory / name) != receipt[name]:
            raise ValueError("Expanded engineering evidence changed")
    report = read(directory / "verification.json")
    state = read(directory / "status.json")
    if (
        state["status"] != "complete"
        or not state["engineering"]
        or len(state["history"]) != 8
    ):
        raise ValueError("Incomplete expanded engineering fit")
    engineering_runtime = root / "runtime-expanded-learner-engineering"
    old_sources = verify_runtime(engineering_runtime)
    if digest(engineering_runtime / "sources.json") != report["runtimeSourcesSHA256"]:
        raise ValueError("Expanded engineering runtime changed")
    for name in (
        *PARENT_CORE,
        "research/torch/train_day_expanded.py",
        "research/torch/day_tensor_memory.py",
        "research/torch/train_day_teacher.py",
        "research/torch/train_day_choice.py",
    ):
        if sources[name] != old_sources[name]:
            raise ValueError("Learner differs from actual engineering check")
    expected = ["initial"] + [
        stem(i, a, seed, 1)
        for i in range(len(RATES))
        for a in ANCHORS
        for seed in schedule(True)["seeds"]
    ]
    if [row["name"] for row in report["parities"]] != expected:
        raise ValueError("Missing expanded engineering parities")
    artifacts = {
        str(directory / n): digest(directory / n)
        for n in ("exit-receipt.json", "status.json", "verification.json")
    }
    for row in report["parities"]:
        name = row["name"]
        path = directory / (
            "initial-model.json" if name == "initial" else f"model-{name}.json"
        )
        result = row["result"]
        if (
            not result["passed"]
            or result["rows"] != 128
            or result["modelSHA256"] != digest(path)
        ):
            raise ValueError("Invalid expanded engineering parity")
        artifacts[str(path)] = digest(path)
    return artifacts


def run(runtime, root, out, actors):
    if not 1 <= actors <= 16 or time.time() >= TRAINING_END:
        raise ValueError("Invalid actors or closed training window")
    sources = verify_runtime(runtime)
    retained, _, artifacts = fixed_references(root)
    artifacts.update(engineering_ready(root, sources))
    out.mkdir(parents=False, exist_ok=False)
    state = {
        "status": "running",
        "pid": os.getpid(),
        "phase": "waiting-for-data-exit",
        "phases": [],
        "completed": [],
    }
    atomic(out / "status.json", state)
    bridge = None

    def verify():
        verify_runtime(runtime)
        for path, expected in artifacts.items():
            if digest(Path(path)) != expected:
                raise ValueError("Expanded input artifact changed")

    try:
        while (data_artifacts := data_ready(root, sources)) is None:
            verify()
            if time.time() >= TRAINING_END:
                raise TimeoutError(
                    "Expanded pipeline expired waiting for actual data exit"
                )
            time.sleep(10)
        artifacts.update(data_artifacts)
        deadline = min(TRAINING_END, time.time() + 2 * 3600)
        state["deadline"] = deadline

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
                str(runtime / "research/torch/train_day_expanded.py"),
                "--train",
                str(root / "expanded-parent-v2/train"),
                "--validation",
                str(root / "expanded-parent-v2/validation"),
                "--parent",
                retained[0]["path"],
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
        for rate_index in range(len(RATES)):
            for anchor in ANCHORS:
                for seed in schedule()["seeds"]:
                    for epoch in schedule()["snapshots"]:
                        name = stem(rate_index, anchor, seed, epoch)
                        phase(
                            f"parity-{name}",
                            [
                                "node",
                                parity_script,
                                str(fit / f"model-{name}.json"),
                                str(fit / f"parity-{name}.json"),
                            ],
                        )
        models, provenance, fitted = catalog(root, fit)
        if read(fit / "status.json")["data"] != [
            digest(root / "expanded-parent-v2" / split / "manifest.json")
            for split in ("train", "validation")
        ]:
            raise ValueError("Expanded fit used different data")
        artifacts.update(fitted)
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
                        namespace=f"day-expanded-learning-20261129-v1:{scenario}",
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
                        raise ValueError("Incomplete expanded comparison chunk")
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
    for name in ("runtime", "root", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=16)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.root.resolve(), args.out.resolve(), args.actors)
