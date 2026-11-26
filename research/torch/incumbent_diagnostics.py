"""Read-only common-heldout pair diagnostics for the continuation comparison."""

import json
from itertools import zip_longest
from pathlib import Path

import numpy as np
import torch

from bomb_model import load_bomb_student
from counterfactual_fit import load_dataset
from incumbent_fit_support import (
    ANCHOR_ORDER_TOLERANCE,
    frozen_heads_hash,
    load_anchors,
)
from train import digest


def _distribution(values):
    values = np.asarray(values, dtype=np.float64)
    if not len(values) or not np.isfinite(values).all():
        raise ValueError("Expected nonempty finite diagnostic values")
    quantiles = np.quantile(values, [0, 0.05, 0.25, 0.5, 0.75, 0.95, 1])
    return {
        "count": len(values),
        "mean": float(values.mean()),
        "std": float(values.std()),
        **dict(
            zip(
                ("min", "p05", "p25", "median", "p75", "p95", "max"),
                map(float, quantiles),
                strict=True,
            )
        ),
    }


def _scores(network, rows):
    output = []
    with torch.inference_mode():
        for start in range(0, len(rows), 512):
            values = network(torch.from_numpy(rows[start : start + 512])).reshape(-1)
            if not torch.isfinite(values).all():
                raise ValueError("Nonfinite diagnostic prediction")
            output.append(values.numpy().astype(np.float64))
    return np.concatenate(output)


def _ordering(predicted, target, *, margin_diagnostics=False):
    nontie = target != 0
    count = int(nontie.sum())
    correct = int(
        np.count_nonzero(np.sign(predicted[nontie]) == np.sign(target[nontie]))
    )
    metrics = {
        "pairs": len(target),
        "targetTies": int(np.count_nonzero(~nontie)),
        "nonTiedPairs": count,
        "nonTiedCorrect": correct,
        "nonTiedSignAccuracy": correct / count if count else None,
        "predictedTiesOnNonTiedTargets": int(np.count_nonzero(predicted[nontie] == 0)),
        "relativeMSE": float(np.mean(np.square(predicted - target)) / 4),
    }
    if margin_diagnostics:
        # Exact target ties contribute zero, while the denominator remains all
        # pairs. No tolerance, margin parameter or non-tie renormalization.
        shortfall = np.abs(target) - np.sign(target) * predicted
        active = nontie & (shortfall > 0)
        losses = np.where(nontie, np.maximum(shortfall, 0), 0)
        metrics.update(
            activeNonTiedPairs=int(np.count_nonzero(active)),
            satisfiedNonTiedPairs=int(np.count_nonzero(nontie & ~active)),
            squaredHingeLoss=float(np.mean(np.square(losses)) / 4),
        )
    return metrics


def _anchor_losses(gap, reference_gap):
    """Float64 summaries of CPU float32 predictions, not MPS fit telemetry."""
    gap = np.asarray(gap, dtype=np.float64)
    reference_gap = np.asarray(reference_gap, dtype=np.float64)
    if (
        gap.ndim != 1
        or not len(gap)
        or reference_gap.shape != gap.shape
        or not np.isfinite(gap).all()
        or not np.isfinite(reference_gap).all()
        or np.any(reference_gap < -ANCHOR_ORDER_TOLERANCE)
    ):
        raise ValueError("Invalid anchor diagnostic reference gaps")
    return {
        "fixedHingeMean": float(np.maximum(0.1 - gap, 0).mean()),
        "initialCappedHingeMean": float(
            np.maximum(np.minimum(0.1, reference_gap) - gap, 0).mean()
        ),
    }


def _same_pairs(paths):
    """Compare original record fields too, before float32 could hide differences."""
    left, right = paths
    with Path(left).open() as a, Path(right).open() as b:
        for x, y in zip_longest(a, b):
            if x is None or y is None:
                raise ValueError("Continuation datasets have different pair counts")
            records = [json.loads(line) for line in (x, y)]
            contexts = [
                {
                    key: value
                    for key, value in record.items()
                    if key not in ("returnA", "returnB")
                }
                for record in records
            ]
            if contexts[0] != contexts[1]:
                raise ValueError("Continuation datasets must differ only in returns")


def diagnostics(
    weights: dict,
    datasets: dict,
    namespace: str,
    anchors: Path,
    *,
    margin_diagnostics=False,
    anchor_margin_diagnostics=False,
):
    """Score one or two target sets on excluded rows; never fit or select."""
    if (
        not isinstance(weights, dict)
        or "initial" not in weights
        or len(weights) < 2
        or not isinstance(datasets, dict)
        or len(datasets) not in (1, 2)
        or type(margin_diagnostics) is not bool
        or type(anchor_margin_diagnostics) is not bool
        or not isinstance(namespace, str)
        or not 1 <= len(namespace) <= 256
        or any(not isinstance(name, str) or not name for name in (*weights, *datasets))
    ):
        raise ValueError(
            "Require initial, fitted policies and one or two named label datasets"
        )
    weight_paths = {name: Path(path) for name, path in weights.items()}
    data_paths = {name: Path(path) for name, path in datasets.items()}
    anchors = Path(anchors)
    paths = [*weight_paths.values(), *data_paths.values(), anchors]
    before = {str(path.resolve()): digest(path) for path in paths}
    source_paths = [
        Path(__file__).with_name(name)
        for name in (
            "incumbent_diagnostics.py",
            "incumbent_fit_support.py",
            "counterfactual_fit.py",
            "bomb_model.py",
            "structure_model.py",
            "models.py",
            "train.py",
        )
    ]
    sources = {str(path.resolve()): digest(path) for path in source_paths}
    previous_threads = torch.get_num_threads()
    previous_rng = torch.get_rng_state().clone()
    torch.set_num_threads(2)
    try:
        data = {
            name: load_dataset(path, namespace, feature_mode="bomb-feature")
            for name, path in data_paths.items()
        }
        first = next(iter(data.values()))
        if len(data) == 2:
            _same_pairs(list(data_paths.values()))
            _, other = data.values()
            if (
                not np.array_equal(first["features"], other["features"])
                or not np.array_equal(first["heldout"], other["heldout"])
                or not np.array_equal(first["train"], other["train"])
                or first["roundIds"] != other["roundIds"]
            ):
                raise ValueError(
                    "Continuation datasets do not share heldout inputs and split"
                )
        networks = {
            name: load_bomb_student(path, "bomb-feature", device="cpu")
            for name, path in weight_paths.items()
        }
        reference = networks["initial"]
        expected_heads = frozen_heads_hash(reference)
        if any(
            frozen_heads_hash(network) != expected_heads
            for network in networks.values()
        ):
            raise ValueError("Inherited scalar heads differ from the initializer")
        preservation = load_anchors(
            anchors,
            {"weightsHash": before[str(weight_paths["initial"].resolve())]},
            reference,
            first["roundIds"],
        )
        sources.update(
            {
                str(Path(path).resolve()): expected
                for path, expected in preservation.metadata["sourceHashes"].items()
            }
        )
        heldout = first["heldout"]
        values = first["features"][heldout]
        targets = {
            name: dataset["targets"][heldout].astype(np.float64)
            for name, dataset in data.items()
        }
        gaps = {name: target[:, 0] - target[:, 1] for name, target in targets.items()}
        reference_margin = (
            _scores(reference, preservation.chosen)
            - _scores(reference, preservation.other)
            if anchor_margin_diagnostics
            else None
        )
        policies = {}
        for name, network in networks.items():
            q = _scores(network, values.reshape(-1, 223)).reshape(-1, 2)
            predicted = q[:, 0] - q[:, 1]
            anchor_margin = _scores(network, preservation.chosen) - _scores(
                network, preservation.other
            )
            policies[name] = {
                "featureMode": network.feature_mode,
                "frozenHeadsHash": frozen_heads_hash(network),
                "headsMatchInitial": True,
                "residualWeight": float(network.base.residual_weight),
                "reserveWeight": float(network.reserve_weight),
                "predictedGap": _distribution(predicted),
                "absolutePredictedGap": _distribution(np.abs(predicted)),
                "targets": {
                    label: _ordering(
                        predicted, gap, margin_diagnostics=margin_diagnostics
                    )
                    for label, gap in gaps.items()
                },
                "anchors": {
                    "scope": "Fresh training preservation pairs, not heldout or full-option accuracy",
                    "pairs": preservation.size,
                    "chosenAtLeastOther": int(np.count_nonzero(anchor_margin >= 0)),
                    "strictlyChosenHigher": int(np.count_nonzero(anchor_margin > 0)),
                    "ties": int(np.count_nonzero(anchor_margin == 0)),
                    "agreement": float(np.mean(anchor_margin >= 0)),
                    "margin": _distribution(anchor_margin),
                },
            }
            if anchor_margin_diagnostics:
                policies[name]["anchors"].update(
                    _anchor_losses(anchor_margin, reference_margin)
                )
        if any(
            digest(path) != expected for path, expected in {**before, **sources}.items()
        ):
            raise ValueError("Diagnostic input or source changed during scoring")
        result = {
            "complete": True,
            "scope": "Read-only common-heldout pair ordering; no fitting, full-option claim or policy selection",
            "device": "cpu",
            "threads": 2,
            "namespace": namespace,
            "inputHashes": before,
            "sourceHashes": sources,
            "heldout": {
                "pairs": len(heldout),
                "sourceRounds": len({first["roundIds"][i] for i in heldout}),
                "indicesHash": first["trainingSubset"]["heldoutIndicesHash"],
            },
            "labels": {
                name: {
                    "targetTies": int(np.count_nonzero(gap == 0)),
                    "nonTiedPairs": int(np.count_nonzero(gap != 0)),
                    "targetGap": _distribution(gap),
                }
                for name, gap in gaps.items()
            },
            "policies": policies,
        }
        if anchor_margin_diagnostics:
            result["anchorReference"] = {
                "scope": "Training-only CPU float32 scores summarized in float64; MPS fitting telemetry is separate",
                "weightsHash": before[str(weight_paths["initial"].resolve())],
                "negativeGapPairs": int(np.count_nonzero(reference_margin < 0)),
                "tiedGapPairs": int(np.count_nonzero(reference_margin == 0)),
                "rawGap": _distribution(reference_margin),
            }
        return result
    finally:
        torch.set_rng_state(previous_rng)
        torch.set_num_threads(previous_threads)
