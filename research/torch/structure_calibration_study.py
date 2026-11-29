"""Frozen-base scalar calibration with fresh paired games and teacher reference."""

import argparse
import asyncio
import json
import os
import platform
import time
import uuid
from pathlib import Path

import numpy as np
import torch

from counterfactual_eval import (
    build_tasks,
    checksum,
    evaluate,
    output_lock,
    validate_result,
)
from counterfactual_study import SEEDS, read_json, verify_initial
from counterfactual_study import SOURCE_FILES as BASE_SOURCES
from structure_calibrate import Config, calibrate
from structure_study import select_structure
from train import CALL_SCENARIOS, atomic, digest

ARMS = {
    "structure-control": "structure-control",
    "structure-feature": "structure-feature",
}
SOURCES = (
    *BASE_SOURCES,
    "research/torch/imitation-data.mjs",
    "research/torch/imitation_fit.py",
    "research/torch/imitation_study.py",
    "research/torch/structure-feature.mjs",
    "research/torch/structure-data.mjs",
    "research/torch/structure-actor.mjs",
    "research/torch/structure_model.py",
    "research/torch/structure_study.py",
    "research/torch/STRUCTURE_FEATURE_STUDY.md",
    "research/torch/structure_calibrate.py",
    "research/torch/structure_calibration_study.py",
    "research/torch/STRUCTURE_CALIBRATION_STUDY.md",
)
FINISHED = {
    "needs_revision",
    "confirmation_failed",
    "confirmation_passed_review_required",
}


def verify_matched_calibrations(reports, arms=ARMS):
    if len(reports) != 2 or any(not r["complete"] for r in reports):
        raise ValueError("Two complete calibration arms required")
    for key in (
        "datasetHash",
        "initialHash",
        "baseWeightsHash",
        "coefficientHash",
        "splitIndicesHash",
    ):
        if not reports[0].get(key) or reports[0][key] != reports[1].get(key):
            raise ValueError(
                "Calibration arms do not share frozen inputs and coefficients"
            )
    if any(r.get("baseUnchanged") is not True for r in reports):
        raise ValueError("Base network must remain unchanged")
    contracts = [
        {k: v for k, v in r["contract"].items() if k != "mode"} for r in reports
    ]
    if contracts[0] != contracts[1] or [r["contract"]["mode"] for r in reports] != list(
        arms.values()
    ):
        raise ValueError("Only use of the fitted scalar may differ between arms")
    scalar_key = (
        "reserveWeight" if next(iter(arms)).startswith("bomb-") else "residualWeight"
    )
    if reports[0][scalar_key] != 0:
        raise ValueError("Frozen control must keep a zero residual head")


def verify_fixed_control(report, directory, control="structure-control"):
    """Duplicate zero-head control is an integrity check, never another sample."""
    for key in ("results", "behaviorGames"):
        if report[key]["initial"] != report[key][control]:
            raise ValueError("Frozen initial and zero-head control differ")
    manifest = read_json(directory / "evaluation-manifest.json")
    snapshot = read_json(directory / "evaluation-snapshot.json")
    body = snapshot["snapshot"]
    if (
        snapshot["hash"] != checksum(body)
        or body["manifestHash"] != checksum(manifest)
        or report["manifestHash"] != body["manifestHash"]
    ):
        raise ValueError("Control integrity snapshot checksum mismatch")
    tasks = build_tasks(manifest["weights"], manifest["namespace"], manifest["pairs"])
    if len(body["records"]) != len(tasks):
        raise ValueError("Incomplete calibration evaluation snapshot")
    records = {name: [] for name in ("initial", control)}
    for task, record in zip(tasks, body["records"], strict=True):
        checked = validate_result(record, task)
        if task["model"] in records:
            records[task["model"]].append(
                {k: v for k, v in checked.items() if k != "task"}
            )
    if records["initial"] != records[control]:
        raise ValueError("Initial and frozen control round records differ")
    return {
        "identical": True,
        "rounds": len(records["initial"]),
        "independentObservations": False,
    }


BOMB_SOURCES = (
    "research/torch/bomb-feature.mjs",
    "research/torch/bomb-data.mjs",
    "research/torch/bomb-actor.mjs",
    "research/torch/bomb_model.py",
    "research/torch/BOMB_RESERVE_STUDY.md",
)


def calibrated_initial(root, seed, out):
    """Bind a completed scalar fit without altering it or its warm ancestor."""
    path = root / f"seed-{seed}-structure-feature/report.json"
    report = read_json(path)
    completion = read_json(path.with_name("completion.json"))
    if (
        digest(path) != completion["reportHash"]
        or digest(report["weights"]) != completion["weightsHash"]
        or report["weightsHash"] != completion["weightsHash"]
        or report.get("complete") is not True
        or report.get("baseUnchanged") is not True
        or report.get("featureMode") != "structure-feature"
        or report.get("kind") != "frozen-base-training-only-scalar-calibration"
    ):
        raise ValueError("Expected an intact completed residual calibration")
    warm_path = Path(report["contract"]["initial"])
    if digest(warm_path) != report["initialHash"]:
        raise ValueError("Calibrated initializer ancestor changed")
    verify_initial(warm_path, seed)
    warm = read_json(warm_path)
    # The old engine and feature mapping must match; the new feature exporter
    # is allowed to evolve with its own source manifest and parity checks.
    initial = {
        **warm,
        "weights": report["weights"],
        "weightsHash": report["weightsHash"],
        "calibrationReport": str(path),
        "calibrationReportHash": digest(path),
        "calibrationCompletionHash": digest(path.with_name("completion.json")),
        "warmInitial": str(warm_path),
        "warmInitialHash": digest(warm_path),
    }
    target = out / f"initial-{seed}.json"
    if target.exists():
        if read_json(target) != initial:
            raise ValueError("Frozen calibrated initializer contract changed")
    else:
        atomic(target, initial)
    return {"path": str(target), "hash": digest(target)}


async def run(args):
    os.umask(0o077)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    with output_lock(out):
        await run_locked(args, out)


async def run_locked(args, out):
    pointer = out / "study.json"
    if pointer.exists() and read_json(pointer)["status"] in FINISHED:
        raise ValueError("Completed study cannot be resumed")
    state = {"status": "running", "pid": os.getpid(), "phase": "initializing"}

    def progress(**values):
        state.update(values, updatedAt=time.time())
        atomic(pointer, state)

    try:
        bomb = args.family == "bomb"
        arms = (
            {f"bomb-{suffix}": f"bomb-{suffix}" for suffix in ("control", "feature")}
            if bomb
            else ARMS
        )
        control, candidate = arms
        sources = (*SOURCES, *BOMB_SOURCES) if bomb else SOURCES
        initial = {
            str(seed): calibrated_initial(args.initial_root, seed, out)
            if bomb
            else verify_initial(
                args.initial_root / f"seed-{seed}-control/initial.json", seed
            )
            for seed in SEEDS
        }
        modes = {"initial": control, **arms}
        evaluation_options = {"reserve_modes" if bomb else "structure_modes": modes}

        node = await asyncio.create_subprocess_exec(
            args.node, "--version", stdout=asyncio.subprocess.PIPE
        )
        node_version, _ = await node.communicate()
        if node.returncode:
            raise ValueError("Node version check failed")
        settings = {
            "comparison": "frozen-calibrated-bomb-reserve"
            if bomb
            else "frozen-base-residual-calibration",
            "arms": arms,
            "initial": initial,
            "groups": args.groups,
            "pairs": args.pairs,
            "confirmationPairs": args.confirmation_pairs,
            "device": args.device,
            "deadline": args.deadline,
            "sourceHashes": {p: digest(p) for p in sources},
            "runtime": {
                "python": platform.python_version(),
                "torch": torch.__version__,
                "numpy": np.__version__,
                "node": node_version.decode().strip(),
            },
        }
        manifest_path = out / "manifest.json"
        if manifest_path.exists():
            manifest = read_json(manifest_path)
            if not args.resume or manifest["settings"] != settings:
                raise ValueError("Explicit resume with unchanged settings required")
        else:
            if args.resume:
                raise ValueError("No study to resume")
            manifest = {
                "namespace": ("six-t-bomb-reserve-" if bomb else "six-t-calibration-")
                + str(uuid.uuid4()),
                "settings": settings,
            }
            atomic(manifest_path, manifest)
        namespace = manifest["namespace"]
        progress(
            namespace=namespace,
            deadline=args.deadline,
            arms=arms,
            manifestHash=digest(manifest_path),
        )
        dataset, dataset_manifest = out / "data.jsonl", out / "data-manifest.json"
        if dataset_manifest.exists():
            saved = read_json(dataset_manifest)
            if digest(dataset) != saved["hash"] or saved["groups"] != args.groups:
                raise ValueError("Frozen imitation dataset changed")
        else:
            if dataset.exists() or Path(str(dataset) + ".partial").exists():
                raise ValueError("Uncommitted dataset exists; preserve and audit")
            if time.time() >= args.deadline:
                progress(status="deadline_reached")
                return
            command = [
                args.node,
                "research/torch/bomb-data.mjs"
                if bomb
                else "research/torch/structure-data.mjs",
                "--out",
                str(dataset),
                "--namespace",
                namespace + ":training-data",
                "--groups",
                str(args.groups),
                "--seed",
                "0",
                "--deadline",
                str(args.deadline),
            ]
            with (out / "data.log").open("ab") as log:
                child = await asyncio.create_subprocess_exec(
                    *command, stdout=log, stderr=log
                )
                progress(phase="generating-teacher-data", childPid=child.pid)
                try:
                    result = await child.wait()
                finally:
                    if child.returncode is None:
                        child.terminate()
                        await child.wait()
                    progress(childPid=None)
            if result:
                if time.time() >= args.deadline:
                    progress(status="deadline_reached")
                    return
                raise RuntimeError("Imitation generation failed; inspect data.log")
            generated = json.loads((out / "data.log").read_text().splitlines()[-1])
            if generated["groups"] != args.groups:
                raise ValueError("Generated dataset has the wrong group count")
            atomic(
                dataset_manifest,
                {"path": str(dataset), "hash": digest(dataset), **generated},
            )
        reports, weight_sets, integrity = [], [], []
        for seed in SEEDS:
            weights = {
                "initial": Path(read_json(Path(initial[str(seed)]["path"]))["weights"])
            }
            fits = []
            for label, feature_mode in arms.items():
                directory = out / f"seed-{seed}-{label}"
                progress(phase=f"fit-{seed}-{label}")
                report = calibrate(
                    Config(
                        dataset=dataset,
                        initial=Path(initial[str(seed)]["path"]),
                        out=directory,
                        mode=feature_mode,
                        namespace=namespace + ":fit",
                        deadline=args.deadline,
                        device=args.device,
                        resume=(directory / "report.json").exists(),
                    )
                )
                if not report["complete"]:
                    progress(status="deadline_reached")
                    return
                if set(report["scenarios"]) != set(CALL_SCENARIOS) or (
                    args.groups >= 4096
                    and set(report["splitScenarios"]["train"]) != set(CALL_SCENARIOS)
                ):
                    raise ValueError("Missing declaration contexts")
                fits.append(report)
                weights[label] = Path(report["weights"])
            verify_matched_calibrations(fits, arms)
            progress(phase=f"development-{seed}")
            reports.append(
                await evaluate(
                    out / f"seed-{seed}-evaluation",
                    weights,
                    namespace + f":development:{seed}",
                    args.pairs,
                    args.node,
                    **evaluation_options,
                    teacher_reference=True,
                )
            )
            integrity.append(
                {
                    "seed": seed,
                    **verify_fixed_control(
                        reports[-1], out / f"seed-{seed}-evaluation", control
                    ),
                }
            )
            atomic(out / "control-integrity.json", integrity)
            weight_sets.append(weights)
        selected = select_structure(reports, control, candidate)
        atomic(out / "selection.json", selected)
        progress(selection=selected)
        if not selected["eligible"]:
            progress(status="needs_revision", phase="development-complete")
            return
        confirmations = []
        for seed, weights in zip(SEEDS, weight_sets):
            progress(phase=f"confirmation-{seed}")
            confirmations.append(
                await evaluate(
                    out / f"seed-{seed}-confirmation",
                    weights,
                    namespace + f":independent-confirmation:{seed}",
                    args.confirmation_pairs,
                    args.node,
                    **evaluation_options,
                    teacher_reference=True,
                )
            )
            verify_fixed_control(
                confirmations[-1], out / f"seed-{seed}-confirmation", control
            )
        confirmed = select_structure(confirmations, control, candidate)
        atomic(out / "confirmation.json", confirmed)
        progress(
            status="confirmation_passed_review_required"
            if confirmed["eligible"]
            else "confirmation_failed",
            phase="complete",
            confirmation=confirmed,
        )
    except Exception as error:
        progress(status="failed", error=str(error))
        raise


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--initial-root", required=True, type=Path)
    p.add_argument("--deadline", required=True, type=float)
    p.add_argument("--node", default="node")
    p.add_argument("--device", choices=("cpu", "mps"), default="mps")
    p.add_argument("--family", choices=("structure", "bomb"), default="structure")
    p.add_argument("--groups", type=int, default=4096)
    p.add_argument("--pairs", type=int, default=256)
    p.add_argument("--confirmation-pairs", type=int, default=1000)
    p.add_argument("--resume", action="store_true")
    return p


if __name__ == "__main__":
    cli = parser()
    args = cli.parse_args()
    if not (
        112 <= args.groups <= 4096
        and 7 <= args.pairs <= 1000
        and 7 <= args.confirmation_pairs <= 1000
        and np.isfinite(args.deadline)
    ):
        cli.error("Invalid bounded study size or deadline")
    asyncio.run(run(args))
