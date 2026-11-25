"""Matched learned residual-structure feature; fixed teacher states, not DAgger."""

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

from counterfactual_eval import evaluate, output_lock
from counterfactual_study import SEEDS, read_json, selection, verify_initial
from counterfactual_study import SOURCE_FILES as BASE_SOURCES
from imitation_fit import FitConfig, fit
from train import CALL_SCENARIOS, atomic, digest, summary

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
)
FINISHED = {
    "needs_revision",
    "confirmation_failed",
    "confirmation_passed_review_required",
}


def verify_matched_fits(reports):
    arms = ARMS
    if len(reports) != 2 or any(not r["complete"] for r in reports):
        raise ValueError("Two complete imitation arms required")
    for key in (
        "datasetHash",
        "initialHash",
        "steps",
        "sampleScheduleHash",
        "actualNegativeScheduleHash",
        "splitIndicesHash",
    ):
        if not reports[0].get(key) or reports[0][key] != reports[1].get(key):
            raise ValueError("Imitation arms do not share inputs and samples")
    contracts = [
        {k: v for k, v in r["contract"].items() if k != "feature_mode"} for r in reports
    ]
    if contracts[0] != contracts[1] or [
        r["contract"]["feature_mode"] for r in reports
    ] != list(arms.values()):
        raise ValueError("Only the residual feature mode may differ between arms")
    if any(r["contract"]["negative"] != "random" for r in reports):
        raise ValueError("Structure comparison requires the random-negative objective")


def select_structure(
    reports, control="structure-control", candidate="structure-feature"
):
    """A learned gain must also beat the same-adapter frozen teacher reference."""
    selected = selection(reports, control, candidate)
    changes, seed_means = [], []
    for report in reports:
        candidate_scores, reference = (
            np.asarray(report["results"][name], dtype=float).reshape(-1, 2)
            for name in (candidate, "teacher-reference")
        )
        if (
            candidate_scores.shape != reference.shape
            or not np.isfinite(reference).all()
        ):
            raise ValueError("Unmatched or nonfinite teacher reference")
        difference = candidate_scores - reference
        changes.append(difference)
        seed_means.append(float(difference.mean()))
    reference_result = summary(np.concatenate(changes))
    teacher_gate = reference_result["interval95"][0] > 0 and min(seed_means) >= 0
    return {
        **selected,
        "learningEligible": selected["eligible"],
        "vsTeacherReference": reference_result,
        "seedTeacherChanges": seed_means,
        "teacherReferenceGate": bool(teacher_gate),
        "eligible": bool(selected["eligible"] and teacher_gate),
        "teacherReferenceScope": "Frozen teacher play choices through unchanged learner target/wish adapter; not native teacher policy.",
    }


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
        arms = ARMS
        initial = {
            str(seed): verify_initial(
                args.initial_root / f"seed-{seed}-control/initial.json", seed
            )
            for seed in SEEDS
        }
        node = await asyncio.create_subprocess_exec(
            args.node, "--version", stdout=asyncio.subprocess.PIPE
        )
        node_version, _ = await node.communicate()
        if node.returncode:
            raise ValueError("Node version check failed")
        settings = {
            "comparison": "residual-structure-feature",
            "arms": arms,
            "initial": initial,
            "groups": args.groups,
            "steps": args.steps,
            "batch": args.batch,
            "pairs": args.pairs,
            "confirmationPairs": args.confirmation_pairs,
            "device": args.device,
            "deadline": args.deadline,
            "sourceHashes": {p: digest(p) for p in SOURCES},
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
                "namespace": "six-t-structure-" + str(uuid.uuid4()),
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
                "research/torch/structure-data.mjs",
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
        reports, weight_sets = [], []
        for seed in SEEDS:
            weights = {
                "initial": Path(read_json(Path(initial[str(seed)]["path"]))["weights"])
            }
            fits = []
            for label, feature_mode in arms.items():
                directory = out / f"seed-{seed}-{label}"
                progress(phase=f"fit-{seed}-{label}")
                report = fit(
                    FitConfig(
                        dataset=dataset,
                        initial=Path(initial[str(seed)]["path"]),
                        out=directory,
                        negative="random",
                        feature_mode=feature_mode,
                        namespace=namespace + ":fit",
                        deadline=args.deadline,
                        steps=args.steps,
                        batch=args.batch,
                        device=args.device,
                        seed=seed,
                        resume=(directory / "checkpoint.json").exists(),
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
            verify_matched_fits(fits)
            progress(phase=f"development-{seed}")
            reports.append(
                await evaluate(
                    out / f"seed-{seed}-evaluation",
                    weights,
                    namespace + f":development:{seed}",
                    args.pairs,
                    args.node,
                    structure_modes={"initial": "structure-control", **arms},
                    teacher_reference=True,
                )
            )
            weight_sets.append(weights)
        selected = select_structure(reports)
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
                    structure_modes={"initial": "structure-control", **arms},
                    teacher_reference=True,
                )
            )
        confirmed = select_structure(confirmations)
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
    p.add_argument("--groups", type=int, default=4096)
    p.add_argument("--steps", type=int, default=128)
    p.add_argument("--batch", type=int, default=256)
    p.add_argument("--pairs", type=int, default=256)
    p.add_argument("--confirmation-pairs", type=int, default=1000)
    p.add_argument("--resume", action="store_true")
    return p


if __name__ == "__main__":
    cli = parser()
    args = cli.parse_args()
    if not (
        112 <= args.groups <= 4096
        and 1 <= args.steps <= 4096
        and 2 <= args.batch <= 256
        and 7 <= args.pairs <= 1000
        and 7 <= args.confirmation_pairs <= 1000
        and np.isfinite(args.deadline)
    ):
        cli.error("Invalid bounded study size or deadline")
    asyncio.run(run(args))
