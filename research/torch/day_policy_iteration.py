"""One resource-gated fresh-policy data/fit/development iteration."""

import argparse
import copy
import json
import sys
import time
from pathlib import Path

from day_curriculum_pipeline import digest, execute, read
from day_program import TRAINING_END, atomic, verify_runtime
from evaluate_day_distillation import stage
from generate_day_expanded import check_receipt
from train_day_expanded import ANCHORS, RATES, stem
from train_day_expanded import run as fit
from train_day_wide_distillation import CONTROL_SHA

SEEDS = (202612051, 202612052)


def specification(engineering=False):
    return {
        "counts": (2048, 256) if engineering else (65536, 8192),
        "seeds": (202612751,) if engineering else SEEDS,
        "snapshots": (1,) if engineering else (1, 2),
        "namespaces": tuple(
            f"day-policy-iteration-{'engineering-' if engineering else ''}{split}-20261130-v1"
            for split in ("TRAIN", "validation")
        ),
    }


def reference(root):
    study = root / "wide-distillation"
    receipt = read(study / "exit-receipt.json")
    if receipt.get("verifiedSession") != 12390 or receipt.get("exitCode") != 0:
        raise ValueError("Wider supervisor must actually exit first")
    required = {
        "result.json",
        "screen/manifest.json",
        "screen/status.json",
        "screen/analysis.json",
    }
    result = read(study / "result.json")
    if result.get("stage") == "replicate":
        required.update(
            {
                "replicate/manifest.json",
                "replicate/status.json",
                "replicate/analysis.json",
            }
        )
    if set(receipt.get("artifacts", {})) != required:
        raise ValueError("Incomplete wider exit receipt")
    for name, checksum in receipt["artifacts"].items():
        if digest(study / name) != checksum:
            raise ValueError("Wider study evidence changed")
    if result["status"] != "complete":
        raise ValueError("Incomplete prior development")
    if result["decision"]["promoted"]:
        manifest = read(study / "replicate/manifest.json")
        model = manifest["models"][1]
        if digest(Path(model["path"])) != manifest["artifacts"][model["path"]]:
            raise ValueError("Qualified wider artifact changed")
    else:
        calibration = root / "choice-calibration"
        sealed = read(calibration / "exit-receipt.json")
        if sealed.get("exitCode") != 0 or sealed.get("verifiedSession") != 19227:
            raise ValueError("Missing retained calibration exit")
        if (
            digest(calibration / "replicate/manifest.json")
            != sealed["stages"]["replicate"]["manifest.json"]
        ):
            raise ValueError("Retained specification changed")
        model = read(root / "choice-calibration/replicate/manifest.json")["models"][2]
        if digest(Path(model["path"])) != CONTROL_SHA:
            raise ValueError("Retained student changed")
    if (
        model["kind"] != "neural"
        or model["threshold"] != 5
        or model.get("declarations")
    ):
        raise ValueError("Unregistered iteration policy")
    replay = read(root / "student5-replay-exit-receipt.json")
    if (
        replay.get("verifiedSession") != 11741
        or replay.get("exitCode") != 0
        or replay["reportSHA256"]
        != digest(root / "student5-application-trace-parity.json")
    ):
        raise ValueError("Existing exact replay must actually exit first")
    evidence = [study / "exit-receipt.json", root / "student5-replay-exit-receipt.json"]
    artifacts = {str(path): digest(path) for path in evidence}
    artifacts.update(
        {str(study / name): checksum for name, checksum in receipt["artifacts"].items()}
    )
    if not result["decision"]["promoted"]:
        artifacts[str(calibration / "exit-receipt.json")] = digest(
            calibration / "exit-receipt.json"
        )
        artifacts[str(calibration / "replicate/manifest.json")] = digest(
            calibration / "replicate/manifest.json"
        )
    return model, artifacts


def forecast(engineering, now):
    check_receipt(engineering)
    state = read(engineering / "status.json")
    expected = {
        f"{split}/{name}"
        for split in ("train", "validation")
        for name in ("manifest.json", "audit.json")
    } | {"fit/status.json", "verification.json"}
    if set(state.get("completedArtifacts", {})) != expected:
        raise ValueError("Engineering evidence incomplete")
    for name, checksum in state["completedArtifacts"].items():
        if digest(engineering / name) != checksum:
            raise ValueError("Engineering artifact changed")
    elapsed = 0
    for split, count in zip(
        ("train", "validation"), specification(True)["counts"], strict=True
    ):
        manifest = read(engineering / split / "manifest.json")
        if (
            manifest["status"] != "complete"
            or manifest["completedGames"] != count
            or manifest["actors"] != 16
            or manifest["elapsedMs"] <= 0
        ):
            raise ValueError("Incomplete iteration throughput benchmark")
        elapsed += manifest["elapsedMs"] / 1000
    projected = elapsed * 32 * 1.3
    if now + projected + 5400 >= TRAINING_END - 1800:
        raise TimeoutError("Fresh-policy iteration would consume final reserve")
    return {
        "measuredSeconds": elapsed,
        "collectionBudgetSeconds": projected,
        "evaluationReserveSeconds": 5400,
    }


def verify_fit(runtime, out):
    state = read(out / "fit/status.json")
    if state["status"] != "complete" or not state["initialParameterEquality"]:
        raise ValueError("Incomplete fresh-policy fit")
    rows = []
    names = ["initial"] + [
        stem(row["rateIndex"], row["anchor"], row["seed"], row["epoch"])
        for row in state["history"]
    ]
    for name in names:
        model = (
            out
            / "fit"
            / ("initial-model.json" if name == "initial" else f"model-{name}.json")
        )
        parity = (
            out
            / "fit"
            / ("initial-parity.json" if name == "initial" else f"parity-{name}.json")
        )
        log = out / f"parity-{name}.log"
        execute(
            [
                "node",
                str(runtime / "research/day-program/neural-parity.mjs"),
                str(model),
                str(parity),
            ],
            log,
            TRAINING_END - 1800,
        )
        checked = json.loads(log.read_text())
        if (
            not checked["passed"]
            or checked["rows"] != 128
            or checked["modelSHA256"] != digest(model)
        ):
            raise ValueError("Fresh policy portability failed")
        rows.append({"name": name, "result": checked})
    atomic(
        out / "verification.json",
        {"parities": rows, "fitStatusSHA256": digest(out / "fit/status.json")},
    )


def catalog(out, model):
    state = read(out / "fit/status.json")
    if (
        state["engineering"]
        or state["schedule"] != json.loads(json.dumps(specification()))
        or len(state["history"]) != 16
    ):
        raise ValueError("Unexpected iteration fit population")
    models, provenance = [copy.deepcopy(model)], [{"arm": "retained"}]
    # Adjacent entries are matched opposite-preservation arms.
    for rate_index, rate in enumerate(RATES):
        for seed in SEEDS:
            for anchor in ANCHORS:
                path = out / "fit" / f"model-{stem(rate_index, anchor, seed, 2)}.json"
                item = read(path)
                expected = {
                    "rateIndex": rate_index,
                    "rate": rate,
                    "seed": seed,
                    "anchor": anchor,
                    "epoch": 2,
                    "engineering": False,
                    "parentSHA256": digest(Path(model["path"])),
                    "data": state["data"],
                }
                if any(item.get(key) != value for key, value in expected.items()):
                    raise ValueError("Wrong fresh-policy model identity")
                models.append({**copy.deepcopy(model), "path": str(path)})
                provenance.append(
                    {**expected, "arm": "preserved" if anchor else "outcome"}
                )
    artifacts = {str(Path(m["path"])): digest(Path(m["path"])) for m in models}
    for name in ("fit/status.json", "verification.json", "manifest.json"):
        artifacts[str(out / name)] = digest(out / name)
    return models, provenance, artifacts


def run(runtime, root, out, engineering=False):
    if time.time() >= TRAINING_END - 1800:
        raise TimeoutError("Iteration window closed")
    sources = verify_runtime(runtime)
    model, evidence = reference(root)
    budget = None
    if not engineering:
        prior = root / "policy-iteration-engineering"
        budget = forecast(prior, time.time())
        old = read(prior / "manifest.json")
        if old["sources"] != sources or old["model"] != model:
            raise ValueError("Engineering source/reference differs")
        evidence[str(prior / "exit-receipt.json")] = digest(prior / "exit-receipt.json")
    out.mkdir(exist_ok=False)
    spec = specification(engineering)
    parent_sha = digest(Path(model["path"]))
    deadline = (
        min(TRAINING_END - 1800, time.time() + 1800)
        if engineering
        else min(TRAINING_END - 7200, time.time() + budget["collectionBudgetSeconds"])
    )
    manifest = {
        "purpose": "Engineering only"
        if engineering
        else "Single fresh-policy iteration, development only",
        "engineering": engineering,
        "model": model,
        "parentSHA256": parent_sha,
        "sources": sources,
        "evidence": evidence,
        "schedule": spec,
        "budget": budget,
        "deadline": deadline,
    }
    atomic(out / "manifest.json", manifest)
    atomic(out / "reference.json", {"parameters": model["parameters"]})
    (out / "parent.json").write_bytes(Path(model["path"]).read_bytes())
    state = {"status": "running", "phases": []}

    def verify():
        verify_runtime(runtime)
        if (
            digest(Path(model["path"])) != parent_sha
            or digest(out / "parent.json") != parent_sha
        ):
            raise ValueError("Frozen continuation changed")
        if read(out / "reference.json") != {"parameters": model["parameters"]}:
            raise ValueError("Continuation parameters changed")
        for path, checksum in evidence.items():
            if digest(Path(path)) != checksum:
                raise ValueError("Iteration prerequisite changed")

    def phase(name, command, cutoff):
        verify()
        state["phase"] = name
        atomic(out / "status.json", state)
        execute(command, out / f"{name}.log", cutoff)
        verify()
        state["phases"].append(
            {"phase": name, "exitCode": 0, "finishedAt": time.time()}
        )
        atomic(out / "status.json", state)

    try:
        for split, count, namespace in zip(
            ("train", "validation"), spec["counts"], spec["namespaces"], strict=True
        ):
            phase(
                f"generate-{split}",
                [
                    "node",
                    str(runtime / "research/day-program/choice-generator.mjs"),
                    "--out",
                    str(out / split),
                    "--model",
                    str(out / "reference.json"),
                    "--parent",
                    str(out / "parent.json"),
                    "--parent-threshold",
                    "5",
                    "--namespace",
                    namespace,
                    "--games",
                    str(count),
                    "--actors",
                    "16",
                    "--deadline",
                    str(deadline),
                    "--fast-history",
                ],
                deadline,
            )
            phase(
                f"audit-{split}",
                [
                    "node",
                    str(runtime / "research/day-program/choice-audit.mjs"),
                    str(out / split),
                ],
                deadline,
            )
        phase(
            "fit",
            [
                sys.executable,
                str(runtime / "research/torch/day_policy_iteration.py"),
                "--mode",
                "fit",
                "--runtime",
                str(runtime),
                "--root",
                str(root),
                "--out",
                str(out),
            ],
            min(time.time() + 900, TRAINING_END - 1800),
        )
        verify_fit(runtime, out)
        state["completedArtifacts"] = {
            name: digest(out / name)
            for name in [
                f"{split}/{file}"
                for split in ("train", "validation")
                for file in ("manifest.json", "audit.json")
            ]
            + ["fit/status.json", "verification.json"]
        }
        if not engineering:
            models, provenance, artifacts = catalog(out, model)
            artifacts.update(evidence)
            result = stage(
                runtime,
                out / "screen",
                "screen",
                models,
                provenance,
                artifacts,
                sources,
                "policy-iteration",
            )
            selected = result["decision"]["selectedIndex"]
            if selected is not None:
                indices = [0, selected, selected + 1 if selected % 2 else selected - 1]
                for name in ("manifest.json", "status.json", "analysis.json"):
                    artifacts[str(out / "screen" / name)] = digest(
                        out / "screen" / name
                    )
                result = stage(
                    runtime,
                    out / "replicate",
                    "replicate",
                    [models[i] for i in indices],
                    [provenance[i] for i in indices],
                    artifacts,
                    sources,
                    "policy-iteration",
                )
            atomic(
                out / "result.json",
                {
                    "status": "complete",
                    "stage": result["stage"],
                    "decision": result["decision"],
                },
            )
        verify()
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
    parser.add_argument("--mode", choices=("engineering", "run", "fit"), required=True)
    args = parser.parse_args()
    if args.mode == "fit":
        manifest = read(args.out / "manifest.json")
        fit(
            args.out / "train",
            args.out / "validation",
            args.out / "parent.json",
            args.out / "fit",
            min(time.time() + 900, TRAINING_END - 1800),
            manifest["engineering"],
            specification=specification(manifest["engineering"]),
            parent_sha=manifest["parentSHA256"],
            parent_threshold=5,
        )
    else:
        run(
            args.runtime.resolve(),
            args.root.resolve(),
            args.out.resolve(),
            args.mode == "engineering",
        )
