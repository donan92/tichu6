"""Matched full-policy continuation labels, with fixed preservation and gates."""

import argparse
import asyncio
import json
import os
import platform
import re
import time
import uuid
from pathlib import Path

import numpy as np
import torch

from counterfactual_eval import evaluate, output_lock
from counterfactual_fit import FitConfig, fit, load_dataset
from counterfactual_study import SEEDS, read_json
from incumbent_data import Config as DataConfig
from incumbent_data import DeadlineReached, generate
from incumbent_diagnostics import diagnostics
from incumbent_fit_support import ANCHOR_ORDER_TOLERANCE, prepare_initial
from structure_calibration_study import BOMB_SOURCES, FINISHED
from structure_calibration_study import SOURCES as PREVIOUS_SOURCES
from structure_study import select_structure
from train import CALL_SCENARIOS, atomic, digest

ARMS = ("teacher-continuation", "incumbent-continuation")
COMPARISONS = {
    "continuation": {
        "kind": "full-incumbent-continuation",
        "prefix": "six-t-incumbent-",
        "arms": {
            "teacher-continuation": ("teacher-continuation", "relative"),
            "incumbent-continuation": ("incumbent-continuation", "relative"),
        },
        "extraSources": (),
    },
    "margin-preservation": {
        "kind": "full-incumbent-margin-preservation",
        "prefix": "six-t-margin-",
        "arms": {
            "margin-control": ("incumbent-continuation", "relative"),
            "margin-preserving": ("incumbent-continuation", "relative-hinge"),
        },
        "extraSources": ("research/torch/MARGIN_PRESERVATION_STUDY.md",),
    },
    "anchor-margin-cap": {
        "kind": "full-incumbent-anchor-margin-cap",
        "prefix": "six-t-anchor-cap-",
        "arms": {
            "anchor-control": ("incumbent-continuation", "relative-hinge"),
            "anchor-capped": ("incumbent-continuation", "relative-hinge"),
        },
        "anchorModes": {
            "anchor-control": "fixed",
            "anchor-capped": "initial-capped",
        },
        "extraSources": ("research/torch/ANCHOR_MARGIN_STUDY.md",),
    },
}
SOURCES = tuple(
    dict.fromkeys(
        (
            *PREVIOUS_SOURCES,
            *BOMB_SOURCES,
            "research/torch/incumbent-data.mjs",
            "research/torch/incumbent_data.py",
            "research/torch/incumbent_fit_support.py",
            "research/torch/incumbent_diagnostics.py",
            "research/torch/incumbent_study.py",
            "research/torch/INCUMBENT_CONTINUATION_STUDY.md",
        )
    )
)


def verify_pairs(paths, namespace, expected):
    """Only actual return targets may differ, including exact source metadata."""
    data = [load_dataset(p, namespace, feature_mode="bomb-feature") for p in paths]
    first, second = data
    if len(first["roundIds"]) != expected:
        raise ValueError("Unexpected matched pair count")
    for key in ("features", "train", "heldout"):
        if not np.array_equal(first[key], second[key]):
            raise ValueError("Continuation datasets do not share inputs and splits")
    for key in ("roundIds", "rowScenarios", "trainingSubset"):
        if first[key] != second[key]:
            raise ValueError("Continuation dataset source metadata differs")
    with paths[0].open() as a, paths[1].open() as b:
        for left, right in zip(a, b, strict=True):
            objects = [json.loads(left), json.loads(right)]
            for item in objects:
                item.pop("returnA")
                item.pop("returnB")
            if objects[0] != objects[1]:
                raise ValueError("Only continuation return fields may differ")
    if set(first["scenarios"]) != set(CALL_SCENARIOS):
        raise ValueError("Missing source declaration scenarios")
    if expected == 4096 and any(
        {first["rowScenarios"][i] for i in first[split]} != set(CALL_SCENARIOS)
        for split in ("train", "heldout")
    ):
        raise ValueError("Missing declaration scenarios in source round split")
    return {
        "aligned": True,
        "pairs": expected,
        "datasetHashes": [item["hash"] for item in data],
        "trainingSubset": first["trainingSubset"],
    }


def verify_anchor_reference(report, anchors):
    """Bind the candidate-only cap metadata before comparing shared contracts."""
    reference = report.get("anchorReference")
    contract = report["contract"]
    required = {
        "weightsHash",
        "fullStateHash",
        "initialMLPHash",
        "frozenHeadsHash",
        "device",
        "pairs",
        "anchorsHash",
        "rawMinimumGap",
        "rawMaximumGap",
        "negativeGapPairs",
        "tiedGapPairs",
        "positiveGapPairs",
        "cap",
        "orderTolerance",
    }
    if (
        not isinstance(reference, dict)
        or set(reference) != required
        or reference != contract.get("anchorReference")
        or report.get("anchorMode") != "initial-capped"
        or any(
            not re.fullmatch(r"[0-9a-f]{64}", str(reference[key]))
            for key in (
                "weightsHash",
                "fullStateHash",
                "initialMLPHash",
                "frozenHeadsHash",
                "anchorsHash",
            )
        )
        or reference["weightsHash"]
        != contract.get("anchorContract", {}).get("policyWeightsHash")
        or any(
            reference[key] != report[key]
            for key in ("initialMLPHash", "frozenHeadsHash", "anchorsHash")
        )
        or reference["device"] != contract.get("device")
        or reference["device"] not in ("cpu", "mps")
        or type(reference["pairs"]) is not int
        or reference["pairs"] != anchors
        or reference["cap"] != 0.1
        or reference["orderTolerance"] != ANCHOR_ORDER_TOLERANCE
        or any(
            type(reference[key]) not in (int, float) or not np.isfinite(reference[key])
            for key in ("rawMinimumGap", "rawMaximumGap")
        )
        or reference["rawMinimumGap"] < -ANCHOR_ORDER_TOLERANCE
        or reference["rawMinimumGap"] > reference["rawMaximumGap"]
        or any(
            type(reference[key]) is not int or not 0 <= reference[key] <= anchors
            for key in ("negativeGapPairs", "tiedGapPairs", "positiveGapPairs")
        )
        or sum(
            reference[key]
            for key in ("negativeGapPairs", "tiedGapPairs", "positiveGapPairs")
        )
        != anchors
    ):
        raise ValueError("Capped anchor reference provenance or statistics changed")
    return reference


def verify_fits(reports, anchors, comparison="continuation"):
    if comparison not in COMPARISONS:
        raise ValueError("Unknown fixed comparison")
    spec = COMPARISONS[comparison]
    expected = [value[1] for value in spec["arms"].values()]
    expected_anchor_modes = [
        spec.get("anchorModes", {}).get(name, "fixed") for name in spec["arms"]
    ]
    if len(reports) != 2 or any(not r["complete"] for r in reports):
        raise ValueError("Two complete continuation fits required")
    provenance = ("initialMLPHash", "initialAdamHash", "frozenHeadsHash", "anchorsHash")
    for report in reports:
        if (
            report.get("featureMode") != "bomb-feature"
            or report.get("frozenHeadsUnchanged") is not True
            or any(
                not re.fullmatch(r"[0-9a-f]{64}", str(report.get(key)))
                or report[key] != report["contract"].get(key)
                for key in provenance
            )
        ):
            raise ValueError(
                "Full incumbent fit provenance or head preservation missing"
            )
    for key in (
        "initialHash",
        "steps",
        "sampleScheduleHash",
        "anchorScheduleHash",
        "trainingSubset",
        "anchorPairs",
    ):
        if reports[0][key] != reports[1][key]:
            raise ValueError(
                "Continuation arms changed training schedule or source split"
            )
    if reports[0]["steps"] != 128 or reports[0]["anchorPairs"] != anchors:
        raise ValueError("Incorrect fixed fitting schedule or anchor count")
    varying = {
        "continuation": {"dataset", "datasetHash"},
        "margin-preservation": {"objective"},
        "anchor-margin-cap": {"anchor_mode", "anchorReference"},
    }[comparison]
    contracts = [
        {k: v for k, v in r["contract"].items() if k not in varying} for r in reports
    ]
    if contracts[0] != contracts[1] or any(
        r["contract"]["feature_mode"] != "bomb-feature" for r in reports
    ):
        raise ValueError("Fit settings differ beyond the continuation target dataset")
    if [r["contract"].get("objective") for r in reports] != expected or [
        r.get("objective") for r in reports
    ] != expected:
        raise ValueError("Fit objectives differ from the registered comparison")
    if [r["contract"].get("anchor_mode", "fixed") for r in reports] != (
        expected_anchor_modes
    ):
        raise ValueError("Anchor modes differ from the registered comparison")
    if comparison == "anchor-margin-cap":
        if (
            reports[0].get("anchorMode", "fixed") != "fixed"
            or "anchorReference" in reports[0]
            or "anchorReference" in reports[0]["contract"]
            or any(r["contract"].get("anchor_strength") != 0.25 for r in reports)
        ):
            raise ValueError("Fixed anchor control or registered coefficient changed")
        verify_anchor_reference(reports[1], anchors)
    if comparison != "continuation" and any(
        reports[0][key] != reports[1][key] for key in ("datasetHash",)
    ):
        raise ValueError("Loss comparison must use the identical outcome dataset")
    return {
        "aligned": True,
        "sampleScheduleHash": reports[0]["sampleScheduleHash"],
        "anchorScheduleHash": reports[0]["anchorScheduleHash"],
        **{key: reports[0][key] for key in provenance},
    }


def verify_lineage(record, seed):
    initial = read_json(Path(record["path"]))
    if initial.get("modelSeed") != seed or digest(record["path"]) != record["hash"]:
        raise ValueError("Initializer lineage does not match the assigned model seed")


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
        comparison = getattr(args, "comparison", "continuation")
        if comparison not in COMPARISONS:
            raise ValueError("Unknown fixed comparison")
        spec = COMPARISONS[comparison]
        arms = spec["arms"]
        anchor_modes = spec.get("anchorModes", {})
        sources = (*SOURCES, *spec["extraSources"])
        initial = {
            str(seed): prepare_initial(
                args.initial_root / f"seed-{seed}-bomb-feature/report.json",
                out / f"initial-{seed}.json",
            )
            for seed in SEEDS
        }
        for seed in SEEDS:
            verify_lineage(initial[str(seed)], seed)
        child = await asyncio.create_subprocess_exec(
            args.node, "--version", stdout=asyncio.subprocess.PIPE
        )
        version, _ = await child.communicate()
        if child.returncode:
            raise ValueError("Node version check failed")
        settings = {
            "comparison": spec["kind"],
            "arms": list(arms),
            "initial": initial,
            "pairs": args.pairs,
            "anchors": args.anchors,
            "evaluationPairs": args.evaluation_pairs,
            "confirmationPairs": args.confirmation_pairs,
            "device": args.device,
            "deadline": args.deadline,
            "sourceHashes": {p: digest(p) for p in sources},
            "runtime": {
                "python": platform.python_version(),
                "torch": torch.__version__,
                "numpy": np.__version__,
                "node": version.decode().strip(),
            },
        }
        if comparison != "continuation":
            settings["armContracts"] = {
                name: {"dataset": dataset, "objective": objective}
                for name, (dataset, objective) in arms.items()
            }
            for name, mode in anchor_modes.items():
                settings["armContracts"][name]["anchorMode"] = mode
        manifest_path = out / "manifest.json"
        if manifest_path.exists():
            manifest = read_json(manifest_path)
            if not args.resume or manifest["settings"] != settings:
                raise ValueError("Explicit resume with unchanged settings required")
        else:
            if args.resume:
                raise ValueError("No study to resume")
            manifest = {
                "namespace": spec["prefix"] + str(uuid.uuid4()),
                "settings": settings,
            }
            atomic(manifest_path, manifest)
        namespace = manifest["namespace"]
        artifacts = {}

        def remember(paths):
            for path in paths:
                artifacts[str(path)] = digest(path)

        def verify_inputs():
            if any(digest(p) != h for p, h in settings["sourceHashes"].items()):
                raise ValueError("Frozen study source changed")
            for seed in SEEDS:
                checked = prepare_initial(
                    args.initial_root / f"seed-{seed}-bomb-feature/report.json",
                    out / f"initial-{seed}.json",
                )
                if checked != initial[str(seed)]:
                    raise ValueError("Frozen initial ancestry changed")
                verify_lineage(checked, seed)
            if any(digest(p) != h for p, h in artifacts.items()):
                raise ValueError("Published study artifact changed")

        progress(
            namespace=namespace,
            deadline=args.deadline,
            manifestHash=digest(manifest_path),
        )
        reports, weight_sets = [], []
        modes = {name: "bomb-feature" for name in ("initial", *arms)}
        for seed in SEEDS:
            data_out = out / f"seed-{seed}-data"
            progress(phase=f"data-{seed}")
            verify_inputs()
            generated = await generate(
                DataConfig(
                    initial=args.initial_root / f"seed-{seed}-bomb-feature/report.json",
                    out=data_out,
                    namespace=namespace + f":data:{seed}",
                    deadline=args.deadline,
                    pairs=args.pairs,
                    anchors=args.anchors,
                    seed=seed,
                    actors=1,
                    node=args.node,
                )
            )
            paths = {
                ARMS[0]: data_out / "teacher.jsonl",
                ARMS[1]: data_out / "incumbent.jsonl",
            }
            anchors = data_out / "anchors.npz"
            if generated.get("complete") is not True:
                raise ValueError("Only complete data publication can enter fitting")
            remember(
                [
                    *paths.values(),
                    anchors,
                    data_out / "report.json",
                    data_out / "completion.json",
                    data_out / "manifest.json",
                    data_out / "events.jsonl",
                ]
            )
            fit_namespace = namespace + f":fit:{seed}"
            alignment = verify_pairs(list(paths.values()), fit_namespace, args.pairs)
            atomic(out / f"seed-{seed}-pair-alignment.json", alignment)
            weights = {
                "initial": Path(read_json(Path(initial[str(seed)]["path"]))["weights"])
            }
            fits = []
            for name, (dataset, objective) in arms.items():
                verify_inputs()
                progress(phase=f"fit-{seed}-{name}")
                directory = out / f"seed-{seed}-{name}"
                result = fit(
                    FitConfig(
                        dataset=paths[dataset],
                        initial=Path(initial[str(seed)]["path"]),
                        out=directory,
                        objective=objective,
                        namespace=fit_namespace,
                        deadline=args.deadline,
                        device=args.device,
                        resume=(directory / "checkpoint.json").exists(),
                        feature_mode="bomb-feature",
                        anchors_path=anchors,
                        **(
                            {"anchor_mode": anchor_modes[name]}
                            if name in anchor_modes
                            else {}
                        ),
                    )
                )
                if not result["complete"]:
                    progress(status="deadline_reached")
                    return
                fits.append(result)
                weights[name] = Path(result["weights"])
                remember(
                    [
                        weights[name],
                        directory / "report.json",
                        directory / "checkpoint.json",
                    ]
                )
            atomic(
                out / f"seed-{seed}-fit-alignment.json",
                verify_fits(fits, args.anchors, comparison),
            )
            progress(phase=f"diagnostics-{seed}")
            diagnostic_paths = {
                label: paths[label]
                for label in dict.fromkeys(v[0] for v in arms.values())
            }
            atomic(
                out / f"seed-{seed}-diagnostics.json",
                diagnostics(
                    weights,
                    diagnostic_paths,
                    fit_namespace,
                    anchors,
                    margin_diagnostics=comparison != "continuation",
                    anchor_margin_diagnostics=comparison == "anchor-margin-cap",
                ),
            )
            verify_inputs()
            progress(phase=f"development-{seed}")
            reports.append(
                await evaluate(
                    out / f"seed-{seed}-evaluation",
                    weights,
                    namespace + f":development:{seed}",
                    args.evaluation_pairs,
                    args.node,
                    reserve_modes=modes,
                    teacher_reference=True,
                )
            )
            weight_sets.append(weights)
        verify_inputs()
        selected = select_structure(reports, *arms)
        atomic(out / "selection.json", selected)
        progress(selection=selected)
        if not selected["eligible"]:
            progress(status="needs_revision", phase="development-complete")
            return
        confirmations = []
        for seed, weights in zip(SEEDS, weight_sets, strict=True):
            verify_inputs()
            progress(phase=f"confirmation-{seed}")
            confirmations.append(
                await evaluate(
                    out / f"seed-{seed}-confirmation",
                    weights,
                    namespace + f":independent-confirmation:{seed}",
                    args.confirmation_pairs,
                    args.node,
                    reserve_modes=modes,
                    teacher_reference=True,
                )
            )
        verify_inputs()
        confirmed = select_structure(confirmations, *arms)
        atomic(out / "confirmation.json", confirmed)
        progress(
            status="confirmation_passed_review_required"
            if confirmed["eligible"]
            else "confirmation_failed",
            phase="complete",
            confirmation=confirmed,
        )
    except DeadlineReached as error:
        progress(status="deadline_reached", error=str(error))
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
    p.add_argument("--comparison", choices=tuple(COMPARISONS), default="continuation")
    p.add_argument("--pairs", type=int, default=4096)
    p.add_argument("--anchors", type=int, default=32000)
    p.add_argument("--evaluation-pairs", type=int, default=256)
    p.add_argument("--confirmation-pairs", type=int, default=1000)
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--resume", action="store_true")
    return p


if __name__ == "__main__":
    cli = parser()
    args = cli.parse_args()
    full = (args.pairs, args.anchors, args.evaluation_pairs, args.confirmation_pairs)
    if not np.isfinite(args.deadline) or (
        not args.smoke and full != (4096, 32000, 256, 1000)
    ):
        cli.error("Production research protocol requires preregistered counts")
    if args.smoke and not (
        112 <= args.pairs <= 4096
        and 112 <= args.anchors <= 32000
        and 7 <= args.evaluation_pairs <= 256
        and 7 <= args.confirmation_pairs <= 1000
    ):
        cli.error("Invalid bounded smoke counts")
    asyncio.run(run(args))
