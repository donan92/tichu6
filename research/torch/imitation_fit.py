"""Matched full-choice teacher imitation; no outcome rewards or promotion."""

import argparse
import hashlib
import json
import math
import os
import platform
import time
import uuid
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch

from counterfactual_fit import _save_torch, round_split
from experience import Anchors
from models import FEATURES
from structure_model import (
    FEATURE_MODES,
    STRUCTURE_FEATURES,
    validate_feature_mode,
    warm_student,
)
from train import CALL_SCENARIOS, atomic, digest

MAX_GROUPS = 4096
MAX_OPTIONS = 1024


@dataclass(frozen=True)
class FitConfig:
    dataset: Path
    initial: Path
    out: Path
    negative: str
    namespace: str
    deadline: float
    steps: int = 128
    batch: int = 256
    device: str = "mps"
    seed: int = 917
    resume: bool = False
    feature_mode: str = "base"


def load_dataset(path, namespace, feature_mode="base"):
    """Keep each complete option set and split only by original source round."""
    bomb = feature_mode in ("bomb-control", "bomb-feature")
    if not bomb:
        validate_feature_mode(feature_mode)
    dimension = (
        STRUCTURE_FEATURES + 1
        if bomb
        else FEATURES
        if feature_mode == "base"
        else STRUCTURE_FEATURES
    )
    path = Path(path)
    if path.stat().st_size > 500 * 1024 * 1024:
        raise ValueError("Imitation dataset exceeds size bound")
    groups, teachers, ids, scenarios = [], [], [], []
    counts = Counter()
    with path.open() as stream:
        for line in stream:
            if len(groups) >= MAX_GROUPS or len(line) > 8 * 1024 * 1024:
                raise ValueError("Imitation dataset exceeds group bound")
            item = json.loads(line)
            if not isinstance(item, dict) or set(item) != {
                "roundId",
                "scenario",
                "seat",
                "rows",
                "teacher",
            }:
                raise ValueError("Invalid imitation group schema")
            round_id = item["roundId"]
            if (
                type(round_id) not in (str, int)
                or not str(round_id)
                or len(str(round_id)) > 256
                or item["scenario"] not in CALL_SCENARIOS
                or type(item["seat"]) is not int
                or not 0 <= item["seat"] < 6
            ):
                raise ValueError("Invalid imitation source context")
            key = json.dumps(round_id)
            counts[key] += 1
            if counts[key] > 4:
                raise ValueError("More than four groups from a source round")
            rows = np.asarray(item["rows"], dtype=np.float32)
            teacher = item["teacher"]
            if (
                rows.ndim != 2
                or rows.shape[1] != dimension
                or not 2 <= len(rows) <= MAX_OPTIONS
                or not np.isfinite(rows).all()
                or np.abs(rows).max() > 10_000
                or type(teacher) is not int
                or not 0 <= teacher < len(rows)
            ):
                raise ValueError("Invalid imitation options or teacher index")
            if feature_mode != "base":
                phi = np.asarray(
                    [row[FEATURES] for row in item["rows"]], dtype=np.float64
                )
                if np.any((phi < 0) | (phi > 1)):
                    raise ValueError("Residual cost must be in [0, 1]")
                if bomb and any(row[-1] not in (0, 1) for row in item["rows"]):
                    raise ValueError("Bomb reserve must be binary")
            # Physical duplicate cards must be canonicalized before labelling.
            # Identical model inputs cannot carry opposing teacher/negative labels.
            rows[rows == 0] = 0.0  # Treat +0 and -0 as the same model input.
            seen = {}
            for row in rows:
                key = row[:FEATURES].tobytes()
                if key in seen:
                    if feature_mode != "base" and seen[key] != tuple(row[FEATURES:]):
                        raise ValueError("Inconsistent residual cost for base aliases")
                    raise ValueError("Duplicate option features must be canonicalized")
                seen[key] = tuple(row[FEATURES:])
            groups.append(rows)
            teachers.append(teacher)
            ids.append(round_id)
            scenarios.append(item["scenario"])
    if not groups:
        raise ValueError("Empty imitation dataset")
    splits = {
        split: np.asarray(
            [i for i, r in enumerate(ids) if round_split(namespace, r) == split],
            dtype=np.int64,
        )
        for split in ("train", "heldout")
    }
    if any(not len(indices) for indices in splits.values()):
        raise ValueError("Both source-round splits must be nonempty")
    return {
        "rows": groups,
        "teachers": np.asarray(teachers, dtype=np.int64),
        "roundIds": ids,
        "rowScenarios": scenarios,
        "scenarios": dict(Counter(scenarios)),
        "hash": digest(path),
        **splits,
    }


def _batch(data, indices, device):
    groups = [data["rows"][i] for i in indices]
    width = max(len(rows) for rows in groups)
    rows = np.zeros((len(groups), width, groups[0].shape[1]), dtype=np.float32)
    valid = np.zeros((len(groups), width), dtype=bool)
    for i, group in enumerate(groups):
        rows[i, : len(group)] = group
        valid[i, : len(group)] = True
    return (
        torch.from_numpy(rows).to(device),
        torch.from_numpy(valid).to(device),
        torch.from_numpy(data["teachers"][indices]).to(device),
    )


def group_ranking_loss(
    scores, valid_mask, teacher, uniform_draws, negative, *, return_indices=False
):
    """Every arm scores all options; only the negative estimator changes."""
    if negative not in ("random", "hard", "mean"):
        raise ValueError("Unknown negative selection")
    if (
        scores.ndim != 2
        or valid_mask.shape != scores.shape
        or valid_mask.dtype != torch.bool
        or teacher.shape != (len(scores),)
        or teacher.dtype != torch.int64
    ):
        raise ValueError("Invalid padded scores or teacher indices")
    counts = valid_mask.sum(dim=1).detach().cpu().numpy()
    positions = np.arange(scores.shape[1])[None, :]
    if (
        np.any(counts < 2)
        or not np.array_equal(
            valid_mask.detach().cpu().numpy(), positions < counts[:, None]
        )
        or torch.any(teacher < 0)
        or torch.any(teacher >= torch.as_tensor(counts, device=teacher.device))
    ):
        raise ValueError("Invalid option mask or teacher index")
    draws = np.asarray(uniform_draws, dtype=np.float64)
    if (
        draws.shape != (len(scores),)
        or not np.isfinite(draws).all()
        or np.any((draws < 0) | (draws >= 1))
    ):
        raise ValueError("Invalid negative uniform draws")
    teacher_ids = teacher.detach().cpu().numpy()
    selected = np.floor(draws * (counts - 1)).astype(np.int64)
    selected += selected >= teacher_ids
    random_ids = torch.from_numpy(selected).to(scores.device)
    eligible = valid_mask.clone()
    eligible.scatter_(1, teacher[:, None], False)
    hard_scores, hard_ids = scores.masked_fill(~eligible, -torch.inf).max(dim=1)
    random_scores = scores.gather(1, random_ids[:, None]).squeeze(1)
    teacher_scores = scores.gather(1, teacher[:, None]).squeeze(1)
    if negative == "mean":
        # Exact conditional expectation of uniform random-negative hinge.
        # Normalize each source state before averaging states, so large choice
        # sets do not gain extra weight. The uniform draws are still consumed.
        penalties = torch.relu(0.1 - teacher_scores[:, None] + scores)
        loss = (
            penalties.masked_fill(~eligible, 0).sum(dim=1) / eligible.sum(dim=1)
        ).mean()
        # All alternatives contribute; -1 is an audit sentinel, never an action.
        selected_ids = torch.full_like(teacher, -1)
    else:
        other = random_scores if negative == "random" else hard_scores
        loss = torch.relu(0.1 - teacher_scores + other).mean()
        selected_ids = random_ids if negative == "random" else hard_ids
    if return_indices:
        return loss, selected_ids
    return loss


def _diagnostics(network, data, device):
    result = {}
    network.eval()
    with torch.inference_mode():
        for split in ("train", "heldout"):
            top1 = strict = margin_sum = loss_sum = 0.0
            for start in range(0, len(data[split]), 64):
                ids = data[split][start : start + 64]
                rows, valid, teacher = _batch(data, ids, device)
                q = network(rows.reshape(-1, rows.shape[-1])).reshape(rows.shape[:2])
                top1 += int(
                    (q.masked_fill(~valid, -torch.inf).argmax(dim=1) == teacher).sum()
                )
                eligible = valid.clone()
                eligible.scatter_(1, teacher[:, None], False)
                margin = (
                    q.gather(1, teacher[:, None]).squeeze(1)
                    - q.masked_fill(~eligible, -torch.inf).max(dim=1).values
                )
                strict += int((margin > 0).sum())
                margin_sum += float(margin.sum())
                loss_sum += float(torch.relu(0.1 - margin).sum())
            count = len(data[split])
            result[split] = {
                "groups": count,
                "top1TeacherAgreement": top1 / count,
                "strictTop1TeacherAgreement": strict / count,
                "marginLoss": loss_sum / count,
                "meanTeacherMargin": margin_sum / count,
            }
    network.train()
    return result


def _anchor_agreement(network, anchors, device):
    correct = margin_sum = 0.0
    with torch.inference_mode():
        for start in range(0, anchors.size, 1024):
            chosen = torch.from_numpy(
                anchors.chosen[start : min(start + 1024, anchors.size)]
            ).to(device)
            other = torch.from_numpy(
                anchors.other[start : min(start + 1024, anchors.size)]
            ).to(device)
            gap = network(chosen) - network(other)
            correct += int((gap > 0).sum())
            margin_sum += float(torch.relu(0.1 - gap).sum())
    return {
        "pairs": anchors.size,
        "orderAgreement": correct / anchors.size,
        "marginLoss": margin_sum / anchors.size,
    }


def _validate(config):
    validate_feature_mode(config.feature_mode)
    if config.negative not in ("random", "hard", "mean") or config.device not in (
        "cpu",
        "mps",
    ):
        raise ValueError("Invalid negative selection or device")
    if (
        not config.namespace
        or len(config.namespace) > 256
        or not math.isfinite(config.deadline)
    ):
        raise ValueError("Invalid namespace or deadline")
    if (
        type(config.steps) is not int
        or not 1 <= config.steps <= 100_000
        or type(config.batch) is not int
        or not 1 <= config.batch <= 256
        or type(config.seed) is not int
        or not 0 <= config.seed < 2**32
    ):
        raise ValueError("Invalid update, batch or sampler bound")
    if config.device == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("Metal GPU unavailable; refusing silent fallback")


def fit(config, *, stop_after=None):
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
    data = load_dataset(config.dataset, config.namespace, config.feature_mode)
    initial = json.loads(Path(config.initial).read_text())
    for name in ("weights", "anchors"):
        if digest(initial[name]) != initial[name + "Hash"]:
            raise ValueError("Initial artifact checksum mismatch")
    contract = {
        key: str(value.resolve()) if isinstance(value, Path) else value
        for key, value in asdict(config).items()
        if key not in ("out", "resume")
    }
    contract.update(
        datasetHash=data["hash"],
        initialHash=digest(config.initial),
        sources={
            name: digest(Path(__file__).with_name(name))
            for name in (
                "imitation_fit.py",
                "counterfactual_fit.py",
                "models.py",
                "structure_model.py",
                "experience.py",
                "train.py",
            )
        },
        runtime={
            "python": platform.python_version(),
            "torch": torch.__version__,
            "numpy": np.__version__,
        },
    )
    saved = torch.load(
        initial["weights"], map_location=config.device, weights_only=True
    )
    network, optimizer = warm_student(saved, config.feature_mode, config.device)
    torch.set_rng_state(saved["rng"].cpu())
    anchors = Anchors()
    with np.load(initial["anchors"], allow_pickle=False) as archive:
        anchors.restore(archive)
    if not anchors.frozen or not anchors.size:
        raise ValueError("Nonempty frozen warm anchors required for diagnostics")
    rng = np.random.default_rng(config.seed)
    step, schedule_hash = 0, "0" * 64
    negative_hash = "0" * 64
    pointer = out / "checkpoint.json"
    if pointer.exists():
        if not config.resume:
            raise ValueError("Existing fit requires explicit resume")
        checkpoint = json.loads(pointer.read_text())
        if (
            checkpoint["contract"] != contract
            or digest(checkpoint["path"]) != checkpoint["hash"]
        ):
            raise ValueError("Imitation checkpoint contract/checksum mismatch")
        state = torch.load(
            checkpoint["path"], map_location=config.device, weights_only=True
        )
        network.load_state_dict(state["student"])
        optimizer.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["torchRng"].cpu())
        if config.device == "mps":
            torch.mps.set_rng_state(state["mpsRng"].cpu())
        rng.bit_generator.state = checkpoint["rng"]
        step, schedule_hash = checkpoint["step"], checkpoint["scheduleHash"]
        negative_hash = checkpoint["actualNegativeScheduleHash"]
        if not 0 <= step <= config.steps:
            raise ValueError("Invalid checkpoint update count")
        if step == config.steps and "report" in checkpoint:
            if digest(checkpoint["report"]) != checkpoint["reportHash"]:
                raise ValueError("Completed imitation report checksum mismatch")
            report = json.loads(Path(checkpoint["report"]).read_text())
            if (
                report["contract"] != contract
                or not report["complete"]
                or report["steps"] != step
                or digest(report["weights"]) != report["weightsHash"]
            ):
                raise ValueError("Completed imitation report/weights mismatch")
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
                "actualNegativeScheduleHash": negative_hash,
            },
        )

    if not pointer.exists():
        checkpoint()
    limit = config.steps if stop_after is None else stop_after
    while step < limit and time.time() < config.deadline:
        ids = data["train"][rng.integers(len(data["train"]), size=config.batch)]
        draws = rng.random(config.batch)
        rows, valid, teacher = _batch(data, ids, config.device)
        optimizer.zero_grad(set_to_none=True)
        scores = network(rows.reshape(-1, rows.shape[-1])).reshape(rows.shape[:2])
        loss, negative_ids = group_ranking_loss(
            scores, valid, teacher, draws, config.negative, return_indices=True
        )
        if not torch.isfinite(loss):
            raise ValueError("Non-finite imitation loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(network.parameters(), 5, error_if_nonfinite=True)
        optimizer.step()
        step += 1
        schedule_hash = hashlib.sha256(
            bytes.fromhex(schedule_hash)
            + ids.astype("<i8").tobytes()
            + draws.astype("<f8").tobytes()
        ).hexdigest()
        negative_hash = hashlib.sha256(
            bytes.fromhex(negative_hash)
            + ids.astype("<i8").tobytes()
            + negative_ids.detach().cpu().numpy().astype("<i8").tobytes()
        ).hexdigest()
        if step % 16 == 0:
            checkpoint()
    checkpoint()
    weights = out / "weights.pt"
    _save_torch(
        weights,
        {"student": network.state_dict(), "featureMode": config.feature_mode},
    )
    report = {
        "status": "complete"
        if step == config.steps
        else "deadline_reached"
        if time.time() >= config.deadline
        else "paused",
        "complete": step == config.steps,
        "kind": "fixed-teacher-imitation-not-game-evaluation",
        "negative": config.negative,
        "featureMode": config.feature_mode,
        "residualWeight": (
            None
            if config.feature_mode == "base"
            else float(network.residual_weight.detach().cpu())
        ),
        "steps": step,
        "plannedSteps": config.steps,
        "weights": str(weights),
        "weightsHash": digest(weights),
        "datasetHash": data["hash"],
        "initialHash": digest(config.initial),
        "sampleScheduleHash": schedule_hash,
        "actualNegativeScheduleHash": negative_hash,
        "negativeScheduleMeaning": (
            "all alternatives; -1 per-group sentinel, not a selected action"
            if config.negative == "mean"
            else "one selected non-teacher option index per group"
        ),
        "sourceGroups": len(data["rows"]),
        "sourceRounds": len({json.dumps(r) for r in data["roundIds"]}),
        "scenarios": data["scenarios"],
        "splitScenarios": {
            split: dict(Counter(data["rowScenarios"][i] for i in data[split]))
            for split in ("train", "heldout")
        },
        "splitIndicesHash": {
            split: hashlib.sha256(data[split].astype("<i8").tobytes()).hexdigest()
            for split in ("train", "heldout")
        },
        "diagnostics": _diagnostics(network, data, config.device),
        "anchors": {
            **_anchor_agreement(network, anchors, config.device),
            "scope": (
                "original 221-feature inputs"
                if config.feature_mode == "base"
                else "base-only compatibility: missing residual cost is zero; not full-feature policy preservation"
            ),
        },
        "contract": contract,
    }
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
    parser.add_argument("--negative", choices=("random", "hard", "mean"), required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--steps", type=int, default=128)
    parser.add_argument("--batch", type=int, default=256)
    parser.add_argument("--device", choices=("cpu", "mps"), default="mps")
    parser.add_argument("--seed", type=int, default=917)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--feature-mode", choices=FEATURE_MODES, default="base")
    fit(FitConfig(**vars(parser.parse_args())))
