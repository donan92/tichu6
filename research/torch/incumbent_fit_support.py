"""Strict full-policy inputs for the opt-in 223-column outcome experiment."""

import copy
import hashlib
import json
import re
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch

from bomb_model import BOMB_FEATURES, load_bomb_student
from train import CALL_SCENARIOS, atomic, digest

MAX_ANCHORS = 32_000
ANCHOR_ORDER_TOLERANCE = 1e-6


def _json(path):
    return json.loads(Path(path).read_text())


def state_hash(value):
    """Hash tensor values and optimizer structure without serialization IDs."""
    result = hashlib.sha256()

    def visit(item):
        if isinstance(item, torch.Tensor):
            tensor = item.detach().cpu().contiguous()
            result.update(json.dumps([str(tensor.dtype), list(tensor.shape)]).encode())
            result.update(tensor.numpy().tobytes())
        elif isinstance(item, dict):
            result.update(b"dict")
            for key in sorted(item, key=lambda k: (type(k).__name__, str(k))):
                visit(key)
                visit(item[key])
        elif isinstance(item, (list, tuple)):
            result.update(json.dumps([type(item).__name__, len(item)]).encode())
            for child in item:
                visit(child)
        else:
            result.update(
                json.dumps([type(item).__name__, item], allow_nan=False).encode()
            )

    visit(value)
    return result.hexdigest()


def frozen_heads_hash(network):
    return state_hash(
        {
            "residual_weight": network.base.residual_weight,
            "reserve_weight": network.reserve_weight,
        }
    )


def check_frozen_heads(network, expected):
    heads = (network.base.residual_weight, network.reserve_weight)
    if (
        frozen_heads_hash(network) != expected
        or any(p.requires_grad or p.grad is not None for p in heads)
        or network.feature_mode != "bomb-feature"
        or network.base.feature_mode != "structure-feature"
    ):
        raise ValueError("Inherited incumbent heads changed or were disabled")


def verify_incumbent(initial):
    """Bind the bomb fit, its residual fit and the original warm Adam ancestor."""
    from counterfactual_study import verify_initial
    from structure_calibrate import verify_calibrated_ancestor

    paths = {
        "bombReport": Path(initial["bombReport"]),
        "bombInitial": Path(initial["bombInitial"]),
        "warmInitial": Path(initial["warmInitial"]),
    }
    paths["bombCompletion"] = paths["bombReport"].with_name("completion.json")
    for key, path in paths.items():
        if digest(path) != initial[key + "Hash"]:
            raise ValueError("Incumbent ancestor checksum changed")
    report, completion, prior, warm = (
        _json(paths[key])
        for key in ("bombReport", "bombCompletion", "bombInitial", "warmInitial")
    )
    verify_calibrated_ancestor(prior)
    verify_initial(paths["warmInitial"], initial["modelSeed"])
    if (
        report.get("complete") is not True
        or report.get("baseUnchanged") is not True
        or report.get("featureMode") != "bomb-feature"
        or report.get("kind") != "frozen-calibrated-base-bomb-reserve"
        or report["contract"]["initial"] != str(paths["bombInitial"])
        or report["initialHash"] != initial["bombInitialHash"]
        or completion["reportHash"] != initial["bombReportHash"]
        or report["weights"] != initial["weights"]
        or report["weightsHash"] != initial["weightsHash"]
        or completion["weightsHash"] != initial["weightsHash"]
        or digest(initial["weights"]) != initial["weightsHash"]
        or prior["warmInitial"] != str(paths["warmInitial"])
        or prior["warmInitialHash"] != initial["warmInitialHash"]
        or any(
            warm[k] != initial[k]
            for k in ("anchors", "anchorsHash", "modelSeed", "warmRounds")
        )
    ):
        raise ValueError("Incumbent ancestor contract changed")
    return report, prior, warm


def prepare_initial(bomb_report_path, destination):
    """Create an immutable full-policy wrapper without modifying any ancestor."""
    report_path = Path(bomb_report_path).resolve()
    report = _json(report_path)
    prior_path = Path(report["contract"]["initial"])
    prior = _json(prior_path)
    warm_path = Path(prior["warmInitial"])
    warm = _json(warm_path)
    initial = {
        **warm,
        "weights": report["weights"],
        "weightsHash": report["weightsHash"],
        "bombReport": str(report_path),
        "bombReportHash": digest(report_path),
        "bombCompletionHash": digest(report_path.with_name("completion.json")),
        "bombInitial": str(prior_path),
        "bombInitialHash": digest(prior_path),
        "warmInitial": str(warm_path),
        "warmInitialHash": digest(warm_path),
    }
    verify_incumbent(initial)
    destination = Path(destination).resolve()
    if destination.exists():
        if _json(destination) != initial:
            raise ValueError("Existing incumbent initializer changed")
    else:
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        atomic(destination, initial)
    return {"path": str(destination), "hash": digest(destination)}


def load_incumbent(initial, device):
    """Restore only the unchanged warm MLP's Adam, retaining both learned heads."""
    from structure_calibrate import tensor_state_hash

    report, prior, warm = verify_incumbent(initial)
    network = load_bomb_student(initial["weights"], "bomb-feature", device=device)
    residual_report = _json(prior["calibrationReport"])
    if (
        tensor_state_hash(network.base.state_dict()) != report["baseWeightsHash"]
        or network.reserve_weight.item() != report["reserveWeight"]
        or network.base.residual_weight.item() != residual_report["residualWeight"]
    ):
        raise ValueError("Incumbent model does not match its completed calibration")
    saved = torch.load(warm["weights"], map_location=device, weights_only=True)
    mlp = network.base.base
    mlp_hash = state_hash(mlp.state_dict())
    if mlp_hash != state_hash(saved["models"]["student"]):
        raise ValueError("Incumbent MLP differs from its warm Adam ancestor")
    mlp.requires_grad_(True)
    optimizer = torch.optim.Adam(mlp.parameters(), lr=0.0003)
    optimizer.load_state_dict(saved["optimizers"]["student"])
    if len(optimizer.param_groups) != 1 or optimizer.param_groups[0]["lr"] != 0.0003:
        raise ValueError("Expected the original single-group warm Adam")
    adam_hash = state_hash(optimizer.state_dict())
    if adam_hash != state_hash(saved["optimizers"]["student"]):
        raise ValueError("Warm Adam state changed during restore")
    torch.set_rng_state(saved["rng"].cpu())
    head_hash = frozen_heads_hash(network)
    check_frozen_heads(network, head_hash)
    return (
        network,
        optimizer,
        {
            "initialMLPHash": mlp_hash,
            "initialAdamHash": adam_hash,
            "frozenHeadsHash": head_hash,
        },
    )


def validate_rows(value):
    """Validate before float32 conversion, including exact binary input values."""
    raw = np.asarray(value, dtype=np.float64)
    if (
        raw.ndim < 2
        or raw.shape[-1] != BOMB_FEATURES
        or not np.isfinite(raw).all()
        or np.abs(raw[..., :221]).max(initial=0) > 10_000
        or np.any((raw[..., 221] < 0) | (raw[..., 221] > 1))
        or not np.isin(raw[..., 222], (0, 1)).all()
    ):
        raise ValueError(
            "Invalid full incumbent features: require finite 223 rows and binary bomb"
        )
    return raw.astype(np.float32)


@dataclass
class IncumbentAnchors:
    chosen: np.ndarray
    other: np.ndarray
    metadata: dict
    hash: str
    minimum_margin: float

    @property
    def size(self):
        return len(self.chosen)


def load_anchors(path, initial, network, round_ids):
    """Fresh training-only incumbent choices, never the old 221 teacher anchors."""
    path = Path(path)
    original_hash = digest(path)
    if path.stat().st_size > 256 * 1024**2:
        raise ValueError("Incumbent anchors exceed size bound")
    with zipfile.ZipFile(path) as archive:
        if sum(item.file_size for item in archive.infolist()) > 256 * 1024**2:
            raise ValueError("Expanded incumbent anchors exceed size bound")
    with np.load(path, allow_pickle=False) as archive:
        if set(archive.files) != {
            "chosen",
            "other",
            "roundIds",
            "scenarios",
            "seats",
            "metadata",
        }:
            raise ValueError("Invalid incumbent anchor archive schema")
        raw_chosen, raw_other = archive["chosen"], archive["other"]
        if any(
            a.dtype.kind != "f" or a.dtype.itemsize != 4
            for a in (raw_chosen, raw_other)
        ):
            raise ValueError("Incumbent anchors must store float32 features")
        chosen = validate_rows(raw_chosen)
        other = validate_rows(raw_other)
        ids, scenarios, seats = (archive[k] for k in ("roundIds", "scenarios", "seats"))
        raw_metadata = archive["metadata"]
        if raw_metadata.shape != () or raw_metadata.dtype.kind != "U":
            raise ValueError("Anchor metadata must be a JSON string scalar")
        metadata = json.loads(raw_metadata.item())
    count = len(chosen)
    if (
        chosen.shape != (count, BOMB_FEATURES)
        or other.shape != chosen.shape
        or not 1 <= count <= MAX_ANCHORS
        or ids.shape != (count,)
        or scenarios.shape != (count,)
        or seats.shape != (count,)
        or ids.dtype.kind != "U"
        or scenarios.dtype.kind != "U"
        or seats.dtype.kind not in "iu"
        or np.any((seats < 0) | (seats >= 6))
        or not set(scenarios).issubset(CALL_SCENARIOS)
        or any(len(r) > 256 for r in ids)
        or max(Counter(ids).values()) > 4
        or set(ids).intersection(str(r) for r in round_ids)
        or np.any(np.all(chosen[:, :221] == other[:, :221], axis=1))
    ):
        raise ValueError("Invalid incumbent anchor rows or source separation")
    if not isinstance(metadata, dict):
        raise TypeError("Invalid incumbent anchor provenance")
    namespace = metadata.get("namespace")
    sources = metadata.get("sourceHashes")
    if (
        type(metadata.get("schema")) is not int
        or metadata["schema"] != 1
        or metadata.get("kind") != "frozen-incumbent-anchors"
        or metadata.get("featureMode") != "bomb-feature"
        or metadata.get("partition") != "train"
        or metadata.get("policyWeightsHash") != initial["weightsHash"]
        or type(metadata.get("pairs")) is not int
        or metadata["pairs"] != count
        or not isinstance(namespace, str)
        or not 1 <= len(namespace) <= 200
        or any(
            word in namespace.lower()
            for word in (
                "final",
                "heldout",
                "holdout",
                "test",
                "sealed",
                "development",
                "confirmation",
            )
        )
        or any(not r.startswith(namespace + ":") for r in ids)
        or not re.fullmatch(r"[0-9a-f]{64}", str(metadata.get("sourceStatesHash")))
        or not isinstance(sources, dict)
        or not 1 <= len(sources) <= 128
        or any(
            not isinstance(p, str) or not re.fullmatch(r"[0-9a-f]{64}", str(h))
            for p, h in sources.items()
        )
    ):
        raise ValueError("Invalid incumbent anchor provenance")
    if any(digest(p) != h for p, h in sources.items()):
        raise ValueError("Incumbent anchor source checksum changed")
    # Generation labels use the frozen CPU scorer. Validate in that same
    # arithmetic without consuming RNG or changing the live training module.
    reference = copy.deepcopy(network).cpu().eval().requires_grad_(False)
    minimum_margin = float("inf")
    with torch.inference_mode():
        for start in range(0, count, 512):
            a = reference(torch.from_numpy(chosen[start : start + 512]))
            b = reference(torch.from_numpy(other[start : start + 512]))
            minimum_margin = min(minimum_margin, float((a - b).min()))
            if (
                not torch.isfinite(a).all()
                or not torch.isfinite(b).all()
                or minimum_margin < -ANCHOR_ORDER_TOLERANCE
            ):
                raise ValueError("Anchor choice contradicts the frozen full incumbent")
    if digest(path) != original_hash:
        raise ValueError("Incumbent anchors changed while loading")
    return IncumbentAnchors(chosen, other, metadata, original_hash, minimum_margin)


def capped_anchor_loss(current_gap, reference_gap):
    """Preserve the initial gap up to .1, including tolerated negative gaps."""
    if (
        current_gap.shape != reference_gap.shape
        or not current_gap.numel()
        or current_gap.device != reference_gap.device
        or current_gap.dtype != reference_gap.dtype
        or not torch.isfinite(current_gap).all()
        or not torch.isfinite(reference_gap).all()
        or torch.any(reference_gap < -ANCHOR_ORDER_TOLERANCE)
    ):
        raise ValueError("Invalid initial capped anchor gaps")
    target = torch.minimum(reference_gap.detach(), torch.full_like(reference_gap, 0.1))
    return torch.relu(target - current_gap).mean()


def initial_capped_ranking_loss(network, reference, chosen, other):
    """Identical forward grouping gives exactly zero initial loss and gradient."""
    if any(p.requires_grad or p.grad is not None for p in reference.parameters()):
        raise ValueError("Initial anchor reference must remain frozen")
    with torch.no_grad():
        reference_gap = reference(chosen) - reference(other)
    current_gap = network(chosen) - network(other)
    return capped_anchor_loss(current_gap, reference_gap)


def initial_anchor_reference(network, initial, inherited, anchors, batch):
    """Snapshot the freshly loaded initializer before restoring learner state.

    Deep-copying creates independent tensors without consuming CPU or MPS RNG.
    The caller must construct this before loading any resumed learner weights.
    """
    reference = copy.deepcopy(network).eval().requires_grad_(False)
    if digest(initial["weights"]) != initial["weightsHash"]:
        raise ValueError("Initial anchor reference artifact changed")
    metadata = {
        "weightsHash": initial["weightsHash"],
        "fullStateHash": state_hash(reference.state_dict()),
        "initialMLPHash": inherited["initialMLPHash"],
        "frozenHeadsHash": inherited["frozenHeadsHash"],
        "device": next(reference.parameters()).device.type,
        "pairs": anchors.size,
        "anchorsHash": anchors.hash,
        "cap": 0.1,
        "orderTolerance": ANCHOR_ORDER_TOLERANCE,
    }
    if (
        state_hash(reference.base.base.state_dict()) != metadata["initialMLPHash"]
        or frozen_heads_hash(reference) != metadata["frozenHeadsHash"]
    ):
        raise ValueError("Anchor reference is not the original full initializer")
    minimum, maximum, negative, tied, positive = float("inf"), -float("inf"), 0, 0, 0
    with torch.no_grad():
        for start in range(0, anchors.size, batch):
            chosen = torch.from_numpy(anchors.chosen[start : start + batch]).to(
                metadata["device"]
            )
            other = torch.from_numpy(anchors.other[start : start + batch]).to(
                metadata["device"]
            )
            gap = reference(chosen) - reference(other)
            if not torch.isfinite(gap).all() or torch.any(
                gap < -ANCHOR_ORDER_TOLERANCE
            ):
                raise ValueError(
                    "Anchor reference gap exceeds original order tolerance"
                )
            minimum = min(minimum, float(gap.min()))
            maximum = max(maximum, float(gap.max()))
            negative += int((gap < 0).sum())
            tied += int((gap == 0).sum())
            positive += int((gap > 0).sum())
    metadata.update(
        rawMinimumGap=minimum,
        rawMaximumGap=maximum,
        negativeGapPairs=negative,
        tiedGapPairs=tied,
        positiveGapPairs=positive,
    )
    check_anchor_reference(reference, metadata)
    return reference, metadata


def check_anchor_reference(reference, metadata):
    check_frozen_heads(reference, metadata["frozenHeadsHash"])
    if (
        state_hash(reference.state_dict()) != metadata["fullStateHash"]
        or any(p.requires_grad or p.grad is not None for p in reference.parameters())
        or next(reference.parameters()).device.type != metadata["device"]
    ):
        raise ValueError("Frozen initial anchor reference changed")
