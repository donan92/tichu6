"""Matched, fixed-data student loss ablation; no online games or promotion."""

import argparse
import hashlib
import json
import math
import os
import platform
import tempfile
import time
import uuid
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch

from experience import Anchors, ranking_loss
from models import FEATURES, model
from train import CALL_SCENARIOS, atomic, digest


@dataclass(frozen=True)
class FitConfig:
    dataset: Path
    initial: Path
    out: Path
    objective: str
    namespace: str
    deadline: float
    steps: int = 128
    batch: int = 256
    anchor_strength: float = 0.25
    device: str = "mps"
    seed: int = 917
    resume: bool = False
    dataset_prefix_pairs: int | None = None
    sampling: str = "legacy"
    feature_mode: str = "base"
    anchors_path: Path | None = None
    anchor_mode: str = "fixed"


def paired_loss(qa, qb, ga, gb, objective):
    """Matched scaling; signed hinge removes ties and already adequate margins."""
    ea, eb = qa - ga, qb - gb
    if objective == "absolute":
        return (ea.square() + eb.square()).mean() / 2
    if objective == "relative":
        return (ea - eb).square().mean() / 4
    if objective == "relative-hinge":
        delta = ga - gb
        # Exact target ties have sign zero and contribute zero loss/gradient.
        # Keep the entire batch denominator, including inactive examples.
        shortfall = torch.relu(delta.abs() - delta.sign() * (qa - qb))
        return shortfall.square().mean() / 4
    raise ValueError("Unknown paired objective")


def round_split(namespace, round_id):
    """Assign complete source rounds, never individual decisions, to one split."""
    key = json.dumps([namespace, round_id], separators=(",", ":"))
    return (
        "heldout"
        if int(hashlib.sha256(key.encode()).hexdigest(), 16) % 5 == 0
        else "train"
    )


def load_dataset(path, namespace, prefix_pairs=None, feature_mode="base"):
    if feature_mode not in ("base", "bomb-feature"):
        raise ValueError("Invalid paired feature mode")
    dimension = FEATURES if feature_mode == "base" else FEATURES + 2
    path = Path(path)
    if path.stat().st_size > 512 * 1024 * 1024:
        raise ValueError("Dataset exceeds size bound")
    rows, ids, scenarios = [], [], []
    counts = Counter()
    with path.open() as stream:
        for line in stream:
            if len(rows) >= 100_000 or len(line) > 100_000:
                raise ValueError("Dataset exceeds row bound")
            item = json.loads(line)
            if not isinstance(item, dict) or set(item) != {
                "roundId",
                "scenario",
                "seat",
                "rowA",
                "rowB",
                "returnA",
                "returnB",
            }:
                raise ValueError("Invalid paired dataset record")
            round_id = item["roundId"]
            if (
                type(round_id) not in (str, int)
                or not str(round_id)
                or len(str(round_id)) > 256
            ):
                raise ValueError("Invalid source round identifier")
            key = json.dumps(round_id)
            counts[key] += 1
            if counts[key] > 4:
                raise ValueError("More than four samples from a source round")
            if (
                item["scenario"] not in CALL_SCENARIOS
                or type(item["seat"]) is not int
                or not 0 <= item["seat"] < 6
            ):
                raise ValueError("Invalid declaration scenario or seat")
            vectors = np.asarray([item["rowA"], item["rowB"]], dtype=np.float32)
            if feature_mode == "bomb-feature":
                from incumbent_fit_support import validate_rows

                vectors = validate_rows([item["rowA"], item["rowB"]])
            targets = np.asarray([item["returnA"], item["returnB"]], dtype=np.float32)
            if (
                vectors.shape != (2, dimension)
                or not np.isfinite(vectors).all()
                or np.abs(vectors).max() > 10_000
            ):
                raise ValueError("Invalid paired features")
            if (
                targets.shape != (2,)
                or not np.isfinite(targets).all()
                or np.abs(targets).max() > 10
            ):
                raise ValueError("Invalid paired rewards")
            rows.append((vectors, targets))
            ids.append(round_id)
            scenarios.append(item["scenario"])
    if not rows:
        raise ValueError("Empty paired dataset")
    prefix = len(rows) if prefix_pairs is None else prefix_pairs
    if type(prefix) is not int or not 1 <= prefix <= len(rows):
        raise ValueError("Invalid whole-round dataset prefix")
    keys = [json.dumps(round_id) for round_id in ids]
    if prefix_pairs is not None:
        # The scale study chooses leading complete source rounds. Reject a
        # reordered master rather than silently treating recurring IDs as groups.
        visited, previous = set(), None
        for key in keys:
            if key != previous:
                if key in visited:
                    raise ValueError("Dataset prefix requires contiguous source rounds")
                visited.add(key)
                previous = key
        if set(keys[:prefix]).intersection(keys[prefix:]):
            raise ValueError("Dataset prefix cuts a source round")
    train = np.asarray(
        [
            i
            for i, r in enumerate(ids)
            if i < prefix and round_split(namespace, r) == "train"
        ],
        dtype=np.int64,
    )
    heldout = np.asarray(
        [i for i, r in enumerate(ids) if round_split(namespace, r) == "heldout"],
        dtype=np.int64,
    )
    if not len(train) or not len(heldout):
        raise ValueError("Both source-round data splits must be nonempty")
    return {
        "features": np.stack([r[0] for r in rows]),
        "targets": np.stack([r[1] for r in rows]),
        "train": train,
        "heldout": heldout,
        "roundIds": ids,
        "rowScenarios": scenarios,
        "scenarios": dict(Counter(scenarios)),
        "hash": digest(path),
        "trainingSubset": {
            "masterPairs": len(rows),
            "prefixPairs": prefix,
            "prefixRounds": len(set(keys[:prefix])),
            "trainPairs": len(train),
            "trainRounds": len({keys[i] for i in train}),
            "trainIndicesHash": hashlib.sha256(
                train.astype("<i8").tobytes()
            ).hexdigest(),
            # Both scale arms are diagnosed on this entire common master holdout.
            # Extra master training rows outside the prefix enter neither metric.
            "heldoutPairs": len(heldout),
            "heldoutIndicesHash": hashlib.sha256(
                heldout.astype("<i8").tobytes()
            ).hexdigest(),
        },
    }


def _save_torch(path, value):
    """Commit one immutable payload before publishing a checksummed pointer."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        torch.save(value, temp)
        os.chmod(temp, 0o600)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def _validate(config):
    if config.anchor_mode not in ("fixed", "initial-capped") or (
        config.anchor_mode == "initial-capped" and config.feature_mode != "bomb-feature"
    ):
        raise ValueError("Initial capped anchors require the full223 incumbent")
    if config.feature_mode not in ("base", "bomb-feature") or (
        (config.feature_mode == "base" and config.anchors_path is not None)
        or (config.feature_mode == "bomb-feature" and config.anchors_path is None)
    ):
        raise ValueError("Full incumbent fitting requires explicit fresh anchors")
    if config.feature_mode == "bomb-feature" and (
        config.objective not in ("relative", "relative-hinge")
        or config.anchor_strength != 0.25
    ):
        raise ValueError(
            "Incumbent study requires a relative objective and 0.25 anchors"
        )
    if config.sampling not in ("legacy", "quantile"):
        raise ValueError("Invalid sampling mode")
    if config.dataset_prefix_pairs is not None and (
        type(config.dataset_prefix_pairs) is not int
        or not 1 <= config.dataset_prefix_pairs <= 100_000
    ):
        raise ValueError("Invalid whole-round dataset prefix")
    objectives = (
        ("absolute", "relative")
        if config.feature_mode == "base"
        else ("relative", "relative-hinge")
    )
    if config.objective not in objectives or config.device not in (
        "cpu",
        "mps",
    ):
        raise ValueError("Invalid objective or device")
    if (
        not config.namespace
        or len(config.namespace) > 256
        or not math.isfinite(config.deadline)
    ):
        raise ValueError("Invalid experiment namespace or deadline")
    if (
        type(config.steps) is not int
        or not 1 <= config.steps <= 100_000
        or type(config.batch) is not int
        or not 1 <= config.batch <= 4096
    ):
        raise ValueError("Invalid update or batch bound")
    if (
        not math.isfinite(config.anchor_strength)
        or not 0 <= config.anchor_strength <= 10
        or type(config.seed) is not int
        or not 0 <= config.seed < 2**32
    ):
        raise ValueError("Invalid anchor strength or sampler seed")
    if config.device == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("Metal GPU unavailable; refusing silent fallback")


def _diagnostics(network, data, device):
    """Fit diagnostics only, not game-performance or model-selection evidence."""
    result = {}
    network.eval()
    with torch.no_grad():
        for split in ("train", "heldout"):
            total_abs = total_relative = 0.0
            for start in range(0, len(data[split]), 256):
                ids = data[split][start : start + 256]
                x = torch.from_numpy(data["features"][ids]).to(device)
                y = torch.from_numpy(data["targets"][ids]).to(device)
                q = network(x.reshape(-1, data["features"].shape[-1])).reshape(-1, 2)
                total_abs += float(
                    paired_loss(q[:, 0], q[:, 1], y[:, 0], y[:, 1], "absolute")
                ) * len(ids)
                total_relative += float(
                    paired_loss(q[:, 0], q[:, 1], y[:, 0], y[:, 1], "relative")
                ) * len(ids)
            result[split] = {
                "pairs": len(data[split]),
                "absoluteMSE": total_abs / len(data[split]),
                "relativeMSE": total_relative / len(data[split]),
            }
    network.train()
    return result


def fit(config, *, stop_after=None):
    """Return a report; resume checks all inputs and restores sampler/Adam state.

    stop_after is a test/preemption hook, measured in total committed updates.
    It never changes the planned steps. A stale lock requires operator inspection.
    """
    _validate(config)
    if stop_after is not None and (
        type(stop_after) is not int or not 0 <= stop_after <= config.steps
    ):
        raise ValueError("Invalid stop point")
    out = Path(config.out).resolve()
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = out / "fit.lock"
    with lock.open("x") as stream:
        stream.write(str(os.getpid()))
    try:
        return _fit_locked(config, out, stop_after)
    finally:
        lock.unlink(missing_ok=True)


def _fit_locked(config, out, stop_after):
    torch.set_num_threads(2)
    incumbent = config.feature_mode == "bomb-feature"
    data = load_dataset(
        config.dataset,
        config.namespace,
        config.dataset_prefix_pairs,
        config.feature_mode,
    )
    dimension = data["features"].shape[-1]
    initial = json.loads(Path(config.initial).read_text())
    for name in ("weights", "anchors"):
        if digest(initial[name]) != initial[name + "Hash"]:
            raise ValueError("Initial artifact checksum mismatch")
    contract = {
        k: str(v.resolve()) if isinstance(v, Path) else v
        for k, v in asdict(config).items()
        if k not in ("out", "resume")
    }
    if config.anchor_mode == "fixed":
        # The opt-in feature must not change existing checkpoint contracts.
        contract.pop("anchor_mode")
    if not incumbent:
        # Preserve the legacy contract shape and numeric path.
        contract.pop("feature_mode")
        contract.pop("anchors_path")
    contract.update(
        datasetHash=data["hash"],
        initialHash=digest(config.initial),
        sources={
            p.name: digest(p)
            for p in (
                Path(__file__),
                Path(__file__).with_name("models.py"),
                Path(__file__).with_name("experience.py"),
                Path(__file__).with_name("train.py"),
            )
        },
        runtime={
            "python": platform.python_version(),
            "torch": torch.__version__,
            "numpy": np.__version__,
        },
    )
    if incumbent:
        from incumbent_fit_support import (
            ANCHOR_ORDER_TOLERANCE,
            check_anchor_reference,
            check_frozen_heads,
            initial_anchor_reference,
            initial_capped_ranking_loss,
            load_anchors,
            load_incumbent,
            verify_incumbent,
        )

        network, optimizer, inherited = load_incumbent(initial, config.device)
        anchors = load_anchors(config.anchors_path, initial, network, data["roundIds"])
        reference = None
        if config.anchor_mode == "initial-capped":
            # This is still the original initializer, before checkpoint loading.
            reference, reference_metadata = initial_anchor_reference(
                network, initial, inherited, anchors, config.batch
            )
            contract["anchorReference"] = reference_metadata
        contract.update(
            **inherited,
            anchorsHash=anchors.hash,
            anchorContract={
                **anchors.metadata,
                "orderCheckTolerance": ANCHOR_ORDER_TOLERANCE,
                "minimumCheckedMargin": anchors.minimum_margin,
            },
        )
        contract["sources"].update(
            {
                name: digest(Path(__file__).with_name(name))
                for name in (
                    "incumbent_fit_support.py",
                    "bomb_model.py",
                    "structure_model.py",
                    "structure_calibrate.py",
                    "counterfactual_study.py",
                )
            }
        )
    else:
        network = model(False).to(config.device)
        optimizer = torch.optim.Adam(network.parameters(), lr=0.0003)
        saved = torch.load(
            initial["weights"], map_location=config.device, weights_only=True
        )
        network.load_state_dict(saved["models"]["student"])
        optimizer.load_state_dict(saved["optimizers"]["student"])
        torch.set_rng_state(saved["rng"].cpu())
        anchors = Anchors()
        with np.load(initial["anchors"], allow_pickle=False) as archive:
            anchors.restore(archive)
        if not anchors.frozen or not anchors.size:
            raise ValueError("Nonempty frozen strategy anchors required")

    def validate_incumbent_inputs():
        if not incumbent:
            return
        check_frozen_heads(network, inherited["frozenHeadsHash"])
        if reference is not None:
            check_anchor_reference(reference, contract["anchorReference"])
        verify_incumbent(initial)
        if (
            digest(config.initial) != contract["initialHash"]
            or digest(config.dataset) != contract["datasetHash"]
            or digest(config.anchors_path) != contract["anchorsHash"]
            or any(
                digest(Path(__file__).with_name(name)) != value
                for name, value in contract["sources"].items()
            )
            or any(digest(p) != h for p, h in anchors.metadata["sourceHashes"].items())
        ):
            raise ValueError("Incumbent fit inputs changed before publication")

    rng = np.random.default_rng(config.seed)
    step, schedule_hash = 0, "0" * 64
    quantile_hash = "0" * 64 if config.sampling == "quantile" else None
    anchor_hash = "0" * 64
    pointer = out / "checkpoint.json"
    if pointer.exists():
        if not config.resume:
            raise ValueError("Existing fit requires explicit resume")
        checkpoint = json.loads(pointer.read_text())
        if (
            checkpoint["contract"] != contract
            or digest(checkpoint["path"]) != checkpoint["hash"]
        ):
            raise ValueError("Fit checkpoint contract/checksum mismatch")
        state = torch.load(
            checkpoint["path"], map_location=config.device, weights_only=True
        )
        network.load_state_dict(state["student"])
        if incumbent:
            if state.get("featureMode") != "bomb-feature":
                raise ValueError("Incumbent checkpoint feature mode changed")
            check_frozen_heads(network, inherited["frozenHeadsHash"])
        optimizer.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["torchRng"].cpu())
        if config.device == "mps":
            torch.mps.set_rng_state(state["mpsRng"].cpu())
        rng.bit_generator.state = checkpoint["rng"]
        step, schedule_hash = checkpoint["step"], checkpoint["scheduleHash"]
        quantile_hash = checkpoint["quantileScheduleHash"]
        anchor_hash = checkpoint["anchorScheduleHash"]
        if not 0 <= step <= config.steps:
            raise ValueError("Invalid checkpoint update count")
        if step == config.steps and "report" in checkpoint:
            if digest(checkpoint["report"]) != checkpoint["reportHash"]:
                raise ValueError("Completed fit report checksum mismatch")
            report = json.loads(Path(checkpoint["report"]).read_text())
            if (
                report["contract"] != contract
                or not report["complete"]
                or report["steps"] != step
                or digest(report["weights"]) != report["weightsHash"]
                or (
                    incumbent
                    and (
                        report.get("featureMode") != "bomb-feature"
                        or report.get("frozenHeadsHash") != inherited["frozenHeadsHash"]
                        or report.get("frozenHeadsUnchanged") is not True
                    )
                )
            ):
                raise ValueError("Completed fit report/weights mismatch")
            validate_incumbent_inputs()
            return report
    elif config.resume:
        raise ValueError("No checkpoint to resume")

    def checkpoint():
        path = out / f"checkpoint-{step}-{uuid.uuid4().hex}.pt"
        payload = {
            "student": network.state_dict(),
            "optimizer": optimizer.state_dict(),
            "torchRng": torch.get_rng_state(),
        }
        if incumbent:
            check_frozen_heads(network, inherited["frozenHeadsHash"])
            if reference is not None:
                check_anchor_reference(reference, contract["anchorReference"])
            payload["featureMode"] = "bomb-feature"
        if config.device == "mps":
            payload["mpsRng"] = torch.mps.get_rng_state()
        _save_torch(path, payload)
        atomic(
            pointer,
            {
                "contract": contract,
                "path": str(path),
                "hash": digest(path),
                "step": step,
                "rng": rng.bit_generator.state,
                "scheduleHash": schedule_hash,
                "quantileScheduleHash": quantile_hash,
                "anchorScheduleHash": anchor_hash,
            },
        )

    if not pointer.exists():
        checkpoint()
    limit = config.steps if stop_after is None else stop_after
    while step < limit and time.time() < config.deadline:
        if config.sampling == "quantile":
            quantiles = rng.random(config.batch)
            offsets = np.floor(quantiles * len(data["train"])).astype(np.int64)
        else:
            offsets = rng.integers(len(data["train"]), size=config.batch)
        ids = data["train"][offsets]
        anchor_ids = rng.integers(anchors.size, size=config.batch)
        x = torch.from_numpy(data["features"][ids]).to(config.device)
        y = torch.from_numpy(data["targets"][ids]).to(config.device)
        chosen = torch.from_numpy(anchors.chosen[anchor_ids]).to(config.device)
        other = torch.from_numpy(anchors.other[anchor_ids]).to(config.device)
        optimizer.zero_grad(set_to_none=True)
        q = network(x.reshape(-1, dimension)).reshape(-1, 2)
        loss = paired_loss(q[:, 0], q[:, 1], y[:, 0], y[:, 1], config.objective)
        anchor_loss = (
            initial_capped_ranking_loss(network, reference, chosen, other)
            if config.anchor_mode == "initial-capped"
            else ranking_loss(network, chosen, other)
        )
        loss = loss + config.anchor_strength * anchor_loss
        if not torch.isfinite(loss):
            raise ValueError("Non-finite paired training loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(network.parameters(), 5, error_if_nonfinite=True)
        optimizer.step()
        step += 1
        schedule_hash = hashlib.sha256(
            bytes.fromhex(schedule_hash)
            + ids.astype("<i8").tobytes()
            + anchor_ids.astype("<i8").tobytes()
        ).hexdigest()
        anchor_hash = hashlib.sha256(
            bytes.fromhex(anchor_hash) + anchor_ids.astype("<i8").tobytes()
        ).hexdigest()
        if config.sampling == "quantile":
            quantile_hash = hashlib.sha256(
                bytes.fromhex(quantile_hash)
                + quantiles.astype("<f8").tobytes()
                + anchor_ids.astype("<i8").tobytes()
            ).hexdigest()
        if step % 16 == 0:
            checkpoint()
    checkpoint()
    validate_incumbent_inputs()
    weights = out / "weights.pt"
    exported = {"student": network.state_dict()}
    if incumbent:
        exported["featureMode"] = "bomb-feature"
    _save_torch(weights, exported)
    report = {
        "status": "complete"
        if step == config.steps
        else "deadline_reached"
        if time.time() >= config.deadline
        else "paused",
        "complete": step == config.steps,
        "kind": "fixed-rollout-fit-not-game-evaluation",
        "objective": config.objective,
        "steps": step,
        "plannedSteps": config.steps,
        "weights": str(weights),
        "weightsHash": digest(weights),
        "datasetHash": data["hash"],
        "initialHash": digest(config.initial),
        "sampleScheduleHash": schedule_hash,
        "quantileScheduleHash": quantile_hash,
        "anchorScheduleHash": anchor_hash,
        "trainingSubset": data["trainingSubset"],
        "anchorPairs": anchors.size,
        "sourceRounds": len({json.dumps(r) for r in data["roundIds"]}),
        "scenarios": data["scenarios"],
        "splitScenarios": {
            split: dict(Counter(data["rowScenarios"][i] for i in data[split]))
            for split in ("train", "heldout")
        },
        "diagnostics": _diagnostics(network, data, config.device),
        "contract": contract,
    }
    if incumbent:
        report.update(
            featureMode="bomb-feature",
            frozenHeadsUnchanged=True,
            **inherited,
            anchorsHash=anchors.hash,
            anchorContract=contract["anchorContract"],
        )
        if reference is not None:
            report.update(
                anchorMode="initial-capped",
                anchorReference=contract["anchorReference"],
            )
    validate_incumbent_inputs()
    atomic(out / "report.json", report)
    committed = json.loads(pointer.read_text())
    committed.update(
        report=str(out / "report.json"), reportHash=digest(out / "report.json")
    )
    atomic(pointer, committed)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("dataset", "initial", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument(
        "--objective", choices=("absolute", "relative", "relative-hinge"), required=True
    )
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--steps", type=int, default=128)
    parser.add_argument("--batch", type=int, default=256)
    parser.add_argument("--anchor-strength", type=float, default=0.25)
    parser.add_argument("--device", choices=("cpu", "mps"), default="mps")
    parser.add_argument("--seed", type=int, default=917)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dataset-prefix-pairs", type=int)
    parser.add_argument("--sampling", choices=("legacy", "quantile"), default="legacy")
    parser.add_argument(
        "--feature-mode", choices=("base", "bomb-feature"), default="base"
    )
    parser.add_argument("--anchors-path", type=Path)
    parser.add_argument(
        "--anchor-mode", choices=("fixed", "initial-capped"), default="fixed"
    )
    fit(FitConfig(**vars(parser.parse_args())))
