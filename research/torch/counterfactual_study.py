"""Fixed-rollout loss ablation; no production promotion or old final-set reuse."""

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
from counterfactual_fit import FitConfig, fit, load_dataset
from models import FEATURES
from train import CALL_SCENARIOS, atomic, digest, summary

SEEDS = (84211, 52793)
COMPARISONS = {
    "absolute-relative": {
        "absolute": {"objective": "absolute", "anchor_strength": 0.25},
        "relative": {"objective": "relative", "anchor_strength": 0.25},
    },
    "anchor-strength": {
        "anchor-control": {"objective": "relative", "anchor_strength": 0.25},
        "anchor-quarter": {"objective": "relative", "anchor_strength": 0.0625},
    },
    "pair-selection": {
        "pair-control": {
            "objective": "relative",
            "anchor_strength": 0.25,
            "pairing": "uniform",
        },
        "pair-focused": {
            "objective": "relative",
            "anchor_strength": 0.25,
            "pairing": "teacher-random",
        },
    },
    "data-scale": {
        "data-control": {
            "objective": "relative",
            "anchor_strength": 0.25,
            "pairing": "teacher-random",
            "source_fraction": 0.25,
            "sampling": "quantile",
        },
        "data-diverse": {
            "objective": "relative",
            "anchor_strength": 0.25,
            "pairing": "teacher-random",
            "source_fraction": 1.0,
            "sampling": "quantile",
        },
    },
}
SOURCE_FILES = (
    "src/game.js",
    "src/messages.js",
    "src/bot-structure.js",
    "src/bot-declaration.js",
    "research/dmc/policy.mjs",
    "research/deep/policy.mjs",
    "research/bots/baseline.js",
    "research/bots/candidate.js",
    "research/day/experiment.mjs",
    "research/torch/models.py",
    "research/torch/experience.py",
    "research/torch/train.py",
    "research/torch/telemetry.py",
    "research/torch/actor.mjs",
    "research/torch/call-scenarios.mjs",
    "research/torch/strategy-metrics.mjs",
    "research/torch/recovery.py",
    "research/torch/counterfactual-data.mjs",
    "research/torch/counterfactual_fit.py",
    "research/torch/counterfactual_eval.py",
    "research/torch/counterfactual_study.py",
    "research/torch/uv.lock",
    "package-lock.json",
)


def selection(reports, control="absolute", candidate="relative"):
    """Preregistered two-seed paired score and team-behavior screening."""
    if control == candidate or "initial" in (control, candidate):
        raise ValueError("Distinct control and candidate are required")
    if len(reports) != 2:
        raise ValueError("Two independent initial seeds are required")
    if len({r["manifestHash"] for r in reports}) != 2:
        raise ValueError("Duplicate evaluation reports cannot count as two seeds")
    initial_changes, control_changes, means, guards = [], [], [], []
    for report in reports:
        if not report["complete"]:
            raise ValueError("Incomplete evaluation")
        values = {
            key: np.asarray(report["results"][key], dtype=float).reshape(-1, 2)
            for key in ("initial", control, candidate)
        }
        if len({v.shape for v in values.values()}) != 1 or any(
            not np.isfinite(v).all() for v in values.values()
        ):
            raise ValueError("Unmatched or nonfinite paired evaluation")
        delta = values[candidate] - values["initial"]
        initial_changes.append(delta)
        control_changes.append(values[candidate] - values[control])
        means.append(float(delta.mean()))
        before, after = (report["behavior"][k]["rates"] for k in ("initial", candidate))
        guards.append(
            {
                "overcallChange": after["overcallPartner"] - before["overcallPartner"],
                "missedFinishChange": after["missedFinish"] - before["missedFinish"],
                "firstOutChange": after["firstOut"] - before["firstOut"],
            }
        )
    prior = summary(np.concatenate(initial_changes))
    versus_control = summary(np.concatenate(control_changes))
    return {
        "control": control,
        "candidate": candidate,
        "vsInitial": prior,
        "vsControl": versus_control,
        "seedMeanChanges": means,
        "behaviorGuards": guards,
        "eligible": bool(
            prior["mean"] >= 5
            and prior["interval95"][0] > 0
            and versus_control["interval95"][0] > 0
            and min(means) >= 0
            and all(
                g["overcallChange"] <= 0.02
                and g["missedFinishChange"] <= 0.02
                and g["firstOutChange"] >= -0.02
                for g in guards
            )
        ),
        "unit": "paired score change conditional on two trained seeds",
        "limitations": "Behavior thresholds are pragmatic guards; this is not evidence of human-team strength.",
        "deployed": False,
    }


def read_json(path):
    return json.loads(path.read_text())


def whole_round_prefix(round_ids, fraction):
    """Choose nested complete source rounds, even when a round emits <4 rows."""
    if fraction == 1.0:
        return None
    if fraction != 0.25 or not round_ids:
        raise ValueError("Invalid source-round fraction")
    starts, seen, previous = [], set(), None
    for index, round_id in enumerate(round_ids):
        key = json.dumps(round_id)
        if key != previous:
            if key in seen:
                raise ValueError("Source rounds must be contiguous")
            seen.add(key)
            starts.append(index)
            previous = key
    count = len(starts) // 4
    if count < 1:
        raise ValueError("Too few source rounds for diversity comparison")
    return starts[count]


def verify_data_scale_alignment(reports):
    """Different training pools share heldout groups, exposure and anchor draws."""
    if len(reports) != 2:
        raise ValueError("Two data-scale arms required")
    control, candidate = reports
    for key in (
        "datasetHash",
        "initialHash",
        "steps",
        "quantileScheduleHash",
        "anchorScheduleHash",
    ):
        if not control.get(key) or control[key] != candidate.get(key):
            raise ValueError("Data-scale fit contract or random draws differ")
    subsets = [r["trainingSubset"] for r in reports]
    if any(
        subsets[0][key] != subsets[1][key]
        for key in ("masterPairs", "heldoutPairs", "heldoutIndicesHash")
    ) or not (0 < subsets[0]["trainRounds"] < subsets[1]["trainRounds"]):
        raise ValueError("Data-scale pools or common heldout differ")
    contracts = [
        {
            key: value
            for key, value in r["contract"].items()
            if key != "dataset_prefix_pairs"
        }
        for r in reports
    ]
    if contracts[0] != contracts[1] or (
        control["contract"]["sampling"] != "quantile"
        or not control["contract"]["dataset_prefix_pairs"]
        or candidate["contract"]["dataset_prefix_pairs"] is not None
    ):
        raise ValueError("Data-scale comparison changes more than data coverage")
    return {
        "aligned": True,
        "datasetHash": control["datasetHash"],
        "quantileScheduleHash": control["quantileScheduleHash"],
        "subsets": subsets,
        "note": "Actual sample indices intentionally differ; uniform draws and anchor indices match.",
    }


def verify_initial(path, seed):
    record = read_json(path)
    if record.get("modelSeed") != seed or record.get("warmRounds") != 1000:
        raise ValueError("Initializer seed does not match study arm")
    for key in ("weights", "anchors"):
        if digest(record[key]) != record[key + "Hash"]:
            raise ValueError("Initial artifact checksum changed")
    # Research infrastructure may evolve, but engine/input/continuation must match.
    for source in (*SOURCE_FILES[:8], "research/torch/models.py"):
        if record["sourceHashes"][source] != digest(source):
            raise ValueError("Initializer engine/features differ from experiment")
    return {"path": str(path), "hash": digest(path)}


def verify_pairing_alignment(paths, namespace, source_hashes):
    """Different actions/returns must originate from the same visible situations."""
    if (
        len(source_hashes) != 2
        or source_hashes[0] != source_hashes[1]
        or any(
            len(h) != 64 or any(c not in "0123456789abcdef" for c in h)
            for h in source_hashes
        )
    ):
        raise ValueError("Source-state fingerprints do not match")
    datasets = [load_dataset(path, namespace) for path in paths]
    if len(datasets) != 2:
        raise ValueError("Pair selection requires two datasets")
    first, second = datasets
    # Current 221-feature contract: own hand [0:52], remaining hand [52:104],
    # special retention [104:108], public state [108:208], action [208:221].
    state_columns = [*range(52), *range(108, FEATURES - 13)]
    if (
        first["roundIds"] != second["roundIds"]
        or first["rowScenarios"] != second["rowScenarios"]
        or any(not np.array_equal(first[s], second[s]) for s in ("train", "heldout"))
        or first["features"].shape != second["features"].shape
        or not np.array_equal(
            first["features"][:, 0, state_columns],
            second["features"][:, 0, state_columns],
        )
        or not np.array_equal(
            first["features"][:, :, 104:108] > 0, second["features"][:, :, 104:108] > 0
        )
        or any(
            not np.array_equal(
                data["features"][:, 0, state_columns],
                data["features"][:, 1, state_columns],
            )
            or not np.array_equal(
                data["features"][:, 0, 104:108] > 0,
                data["features"][:, 1, 104:108] > 0,
            )
            for data in datasets
        )
    ):
        raise ValueError("Paired datasets do not share source states and splits")
    return {
        "aligned": True,
        "sourceStatesHash": source_hashes[0],
        "datasetHashes": [data["hash"] for data in datasets],
        "pairs": len(first["roundIds"]),
        "sourceRounds": len(set(first["roundIds"])),
        "trainingPairs": len(first["train"]),
        "heldoutPairs": len(first["heldout"]),
    }


async def run(args):
    os.umask(0o077)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    with output_lock(out):
        await run_locked(args, out)


async def run_locked(args, out):
    pointer = out / "study.json"
    if pointer.exists() and read_json(pointer)["status"] in (
        "complete",
        "needs_revision",
        "confirmation_failed",
        "confirmation_passed_review_required",
    ):
        raise ValueError("Completed experiment cannot be resumed")
    state = {"status": "running", "phase": "initializing", "pid": os.getpid()}

    def progress(**values):
        state.update(values, updatedAt=time.time())
        atomic(pointer, state)

    try:
        arms = COMPARISONS[args.comparison]
        control, candidate = arms
        initial = {
            str(seed): verify_initial(
                args.initial_root / f"seed-{seed}-control/initial.json", seed
            )
            for seed in SEEDS
        }
        node_version = await asyncio.create_subprocess_exec(
            args.node, "--version", stdout=asyncio.subprocess.PIPE
        )
        node_output, _ = await node_version.communicate()
        if node_version.returncode:
            raise ValueError("Node version check failed")
        settings = {
            "comparison": args.comparison,
            "arms": arms,
            "deadline": args.deadline,
            "initial": initial,
            "dataPairs": args.data_pairs,
            "steps": args.steps,
            "batch": args.batch,
            "pairs": args.pairs,
            "confirmationPairs": args.confirmation_pairs,
            "device": args.device,
            "sourceHashes": {path: digest(path) for path in SOURCE_FILES},
            "runtime": {
                "python": platform.python_version(),
                "torch": torch.__version__,
                "numpy": np.__version__,
                "node": node_output.decode().strip(),
            },
        }
        manifest_path = out / "manifest.json"
        if manifest_path.exists():
            manifest = read_json(manifest_path)
            if not args.resume or manifest["settings"] != settings:
                raise ValueError("Explicit resume with unchanged settings required")
            previous = read_json(pointer)
            if previous["status"] in (
                "complete",
                "needs_revision",
                "confirmation_failed",
                "confirmation_passed_review_required",
            ):
                raise ValueError("Completed experiment cannot be resumed")
        else:
            if args.resume:
                raise ValueError("No study to resume")
            manifest = {
                "namespace": "six-t-counterfactual-" + str(uuid.uuid4()),
                "settings": settings,
            }
            atomic(manifest_path, manifest)
        namespace = manifest["namespace"]
        progress(
            comparison=args.comparison,
            arms=arms,
            namespace=namespace,
            deadline=args.deadline,
            manifestHash=digest(manifest_path),
        )
        modes = list(
            dict.fromkeys(arm.get("pairing", "uniform") for arm in arms.values())
        )
        datasets = {}
        data_manifests = {}
        data_workers = {}

        async def prepare_data(mode):
            stem = "data" if len(modes) == 1 else f"data-{mode}"
            dataset = out / f"{stem}.jsonl"
            data_manifest = out / f"{stem}-manifest.json"
            datasets[mode] = dataset
            data_manifests[mode] = data_manifest
            if data_manifest.exists():
                saved = read_json(data_manifest)
                if digest(dataset) != saved["hash"] or saved["pairing"] != mode:
                    raise ValueError("Frozen rollout dataset changed")
                return
            if dataset.exists() or Path(str(dataset) + ".partial").exists():
                raise ValueError(
                    "Uncommitted dataset exists; audit rather than overwrite"
                )
            if time.time() >= args.deadline:
                return
            command = [
                args.node,
                "research/torch/counterfactual-data.mjs",
                "--out",
                str(dataset),
                "--namespace",
                namespace + ":training-data",
                "--pairs",
                str(args.data_pairs),
                "--seed",
                "0",
                "--deadline",
                str(args.deadline),
                "--pairing",
                mode,
            ]
            with (out / f"{stem}.log").open("ab") as log:
                child = await asyncio.create_subprocess_exec(
                    *command, stdout=log, stderr=log
                )
                data_workers[mode] = child.pid
                progress(phase="generating-fixed-data", childPids=dict(data_workers))
                try:
                    result = await child.wait()
                finally:
                    if child.returncode is None:
                        child.terminate()
                        await child.wait()
                    data_workers.pop(mode, None)
                    progress(childPids=dict(data_workers))
            if result:
                raise RuntimeError(
                    f"Counterfactual generation failed; inspect {stem}.log"
                )
            generated = json.loads((out / f"{stem}.log").read_text().splitlines()[-1])
            if generated["pairs"] != args.data_pairs:
                raise ValueError("Generated dataset has the wrong pair count")
            atomic(
                data_manifest,
                {
                    "path": str(dataset),
                    "hash": digest(dataset),
                    "pairs": args.data_pairs,
                    "pairing": mode,
                    "sourceStatesHash": generated["sourceStatesHash"],
                },
            )

        async with asyncio.TaskGroup() as group:
            for mode in modes:
                group.create_task(prepare_data(mode))
        if any(not path.exists() for path in datasets.values()):
            progress(status="deadline_reached")
            return
        if len(modes) == 2:
            alignment = verify_pairing_alignment(
                [datasets[mode] for mode in modes],
                namespace + ":fit",
                [read_json(data_manifests[mode])["sourceStatesHash"] for mode in modes],
            )
            atomic(out / "data-alignment.json", alignment)
            progress(dataAlignment=alignment)
        reports, weight_sets = [], []
        prefixes = {}
        if args.comparison == "data-scale":
            master = load_dataset(datasets[modes[0]], namespace + ":fit")
            prefixes = {
                label: whole_round_prefix(master["roundIds"], arm["source_fraction"])
                for label, arm in arms.items()
            }
            atomic(out / "data-prefixes.json", prefixes)
        for seed in SEEDS:
            weights = {
                "initial": Path(read_json(Path(initial[str(seed)]["path"]))["weights"])
            }
            fit_reports = []
            for label, arm in arms.items():
                directory = out / f"seed-{seed}-{label}"
                result_path = directory / "report.json"
                progress(phase=f"fit-{seed}-{label}", childPid=None)
                result = fit(
                    FitConfig(
                        dataset=datasets[arm.get("pairing", "uniform")],
                        initial=Path(initial[str(seed)]["path"]),
                        out=directory,
                        objective=arm["objective"],
                        namespace=namespace + ":fit",
                        steps=args.steps,
                        batch=args.batch,
                        anchor_strength=arm["anchor_strength"],
                        device=args.device,
                        deadline=args.deadline,
                        seed=seed,
                        resume=(directory / "checkpoint.json").exists(),
                        dataset_prefix_pairs=prefixes.get(label),
                        sampling=arm.get("sampling", "legacy"),
                    )
                )
                if result is None:
                    result = read_json(result_path)
                if not result["complete"]:
                    progress(status="deadline_reached", phase=f"fit-{seed}-{label}")
                    return
                if set(result["scenarios"]) != set(CALL_SCENARIOS):
                    raise ValueError("Rollout data is missing declaration contexts")
                if args.data_pairs >= 4096 and set(
                    result["splitScenarios"]["train"]
                ) != set(CALL_SCENARIOS):
                    raise ValueError("Training split is missing declaration contexts")
                fit_reports.append(result)
                weights[label] = directory / "weights.pt"
            if args.comparison == "data-scale":
                alignment = verify_data_scale_alignment(fit_reports)
                atomic(out / f"seed-{seed}-data-alignment.json", alignment)
                progress(dataAlignment=alignment)
            elif (
                fit_reports[0]["sampleScheduleHash"]
                != fit_reports[1]["sampleScheduleHash"]
            ):
                raise ValueError("Matched arms have different minibatch schedules")
            progress(phase=f"development-{seed}")
            reports.append(
                await evaluate(
                    out / f"seed-{seed}-evaluation",
                    weights,
                    namespace + f":development:{seed}",
                    args.pairs,
                    args.node,
                )
            )
            weight_sets.append(weights)
        selected = selection(reports, control, candidate)
        atomic(out / "selection.json", selected)
        progress(selection=selected)
        if not selected["eligible"]:
            progress(status="needs_revision", phase="development-complete")
            return
        # No further optimization: independently test the fixed selected artifacts.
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
                )
            )
        confirmed = selection(confirmations, control, candidate)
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
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--initial-root", required=True, type=Path)
    p.add_argument("--deadline", required=True, type=float)
    p.add_argument("--node", default="node")
    p.add_argument("--device", choices=("cpu", "mps"), default="mps")
    p.add_argument(
        "--comparison", choices=tuple(COMPARISONS), default="absolute-relative"
    )
    p.add_argument("--data-pairs", type=int, default=4096)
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
        (112 if args.comparison == "data-scale" else 28)
        <= args.data_pairs
        <= (16384 if args.comparison == "data-scale" else 4096)
        and 1 <= args.steps <= 4096
        and 2 <= args.batch <= 2048
        and 7 <= args.pairs <= 1000
        and 7 <= args.confirmation_pairs <= 1000
    ):
        cli.error("Invalid bounded study size")
    if not np.isfinite(args.deadline):
        cli.error("Invalid deadline")
    asyncio.run(run(args))
