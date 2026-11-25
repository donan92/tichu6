"""Training-only exact scalar calibration with immutable warm base weights."""

import hashlib
import json
import math
import os
import platform
import time
from collections import Counter
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np
import torch

from counterfactual_fit import _save_torch
from imitation_fit import load_dataset
from structure_model import load_structure_student
from train import atomic, digest


class DeadlineReached(RuntimeError):
    pass


def check_deadline(deadline):
    if time.time() >= deadline:
        raise DeadlineReached("Calibration deadline reached")


@dataclass(frozen=True)
class Config:
    dataset: Path
    initial: Path
    out: Path
    namespace: str
    deadline: float
    device: str = "cpu"
    mode: str = "structure-feature"
    resume: bool = False


def _terms(a, b, weights):
    a, b, weights = (np.asarray(v, dtype=np.float64) for v in (a, b, weights))
    if (
        a.ndim != 1
        or not len(a)
        or a.shape != b.shape
        or a.shape != weights.shape
        or any(not np.isfinite(v).all() for v in (a, b, weights))
        or np.any(weights <= 0)
    ):
        raise ValueError("Invalid finite weighted hinge terms")
    return a, b, weights


def hinge_objective(a, b, weights, value):
    if not math.isfinite(value):
        raise ValueError("Nonfinite scalar")
    with np.errstate(over="raise", invalid="raise"):
        result = float(np.dot(weights, np.maximum(0, a + b * value)))
    if not math.isfinite(result):
        raise ValueError("Nonfinite hinge objective")
    return result


def _exact_objective(a, b, weights, value, deadline):
    """Compare lattice neighbors without losing tiny loss differences to rounding."""
    scalar = value if isinstance(value, Fraction) else Fraction.from_float(float(value))
    total = Fraction(0)
    for i, (intercept, slope, weight) in enumerate(zip(a, b, weights)):
        if i % 1024 == 0:
            check_deadline(deadline)
        inside = (
            Fraction.from_float(float(intercept))
            + Fraction.from_float(float(slope)) * scalar
        )
        if inside > 0 and weight:
            total += Fraction.from_float(float(weight)) * inside
    return total


def solve_hinge(a, b, weights, *, deadline=math.inf):
    """Exact binary-rational knots/slopes for finite float64 input coefficients."""
    check_deadline(deadline)
    a, b, weights = _terms(a, b, weights)
    active = np.flatnonzero((b != 0) & (weights != 0))
    lower = upper = None
    if len(active):
        jumps, initial_slope = {}, Fraction(0)
        for n, index in enumerate(active):
            if n % 1024 == 0:
                check_deadline(deadline)
            slope = Fraction.from_float(float(b[index]))
            knot = -Fraction.from_float(float(a[index])) / slope
            try:
                finite_knot = math.isfinite(float(knot))
            except OverflowError:
                finite_knot = False
            if not finite_knot:
                raise ValueError("Nonfinite hinge breakpoint")
            derivative = Fraction.from_float(float(weights[index])) * slope
            initial_slope += min(derivative, 0)
            jumps[knot] = jumps.get(knot, Fraction(0)) + abs(derivative)
        ordered = sorted(jumps)
        check_deadline(deadline)
        slope = initial_slope
        if slope == 0:
            upper = ordered[0]
        else:
            for i, knot in enumerate(ordered):
                if i % 1024 == 0:
                    check_deadline(deadline)
                slope += jumps[knot]
                if slope > 0:
                    lower = upper = knot
                    break
                if slope == 0:
                    lower = knot
                    upper = ordered[i + 1] if i + 1 < len(ordered) else None
                    break
            else:
                raise ArithmeticError("Convex hinge slope failed to cross zero")
    value = (
        lower
        if lower is not None and lower > 0
        else upper
        if upper is not None and upper < 0
        else Fraction(0)
    )
    exact_value = value
    value = float(value) + 0.0
    try:
        continuous = float(_exact_objective(a, b, weights, exact_value, deadline))
    except OverflowError as error:
        raise ValueError("Nonfinite hinge objective") from error
    if not math.isfinite(continuous):
        raise ValueError("Nonfinite hinge objective")
    with np.errstate(over="ignore", invalid="ignore"):
        rounded = np.float32(value)
    if not np.isfinite(rounded):
        raise ValueError("Continuous minimizer cannot be represented by finite float32")
    neighbors = {
        float(rounded) + 0.0,
        float(np.nextafter(rounded, np.float32(-np.inf))),
        float(np.nextafter(rounded, np.float32(np.inf))),
    }
    candidates = []
    for candidate in sorted(v for v in neighbors if math.isfinite(v)):
        check_deadline(deadline)
        exact = _exact_objective(a, b, weights, candidate, deadline)
        candidates.append((exact, abs(candidate), candidate))
    chosen = min(candidates)[2] + 0.0
    return {
        "continuousWeight": value,
        "minimizerInterval": {
            "lower": float(lower) if lower is not None else None,
            "upper": float(upper) if upper is not None else None,
        },
        "minimizerIntervalExact": {
            "lower": str(lower) if lower is not None else None,
            "upper": str(upper) if upper is not None else None,
        },
        "continuousWeightExact": str(exact_value),
        "continuousObjective": continuous,
        "float32Weight": chosen,
        "float32Objective": hinge_objective(a, b, weights, chosen),
        "roundingDelta": chosen - value,
        "float32Candidates": [
            {"weight": entry[2], "objective": hinge_objective(a, b, weights, entry[2])}
            for entry in candidates
        ],
        "method": "exact binary-rational knots/slopes; minimum absolute minimizer; exact neighbor-loss comparisons",
    }


def tensor_state_hash(state):
    result = hashlib.sha256()
    for name, value in sorted(state.items()):
        tensor = value.detach().cpu().contiguous()
        result.update(
            json.dumps([name, str(tensor.dtype), list(tensor.shape)]).encode()
        )
        result.update(tensor.numpy().tobytes())
    return result.hexdigest()


def verify_calibrated_ancestor(initial):
    """Keep a bomb initializer bound to the complete immutable upstream fit."""
    report_path = Path(initial["calibrationReport"])
    completion_path = report_path.with_name("completion.json")
    warm_path = Path(initial["warmInitial"])
    for path, expected in (
        (report_path, initial["calibrationReportHash"]),
        (completion_path, initial["calibrationCompletionHash"]),
        (warm_path, initial["warmInitialHash"]),
    ):
        if digest(path) != expected:
            raise ValueError("Calibrated ancestor checksum changed")
    report, completion, warm = (
        json.loads(path.read_text())
        for path in (report_path, completion_path, warm_path)
    )
    if (
        report.get("complete") is not True
        or report.get("baseUnchanged") is not True
        or report.get("featureMode") != "structure-feature"
        or report.get("kind") != "frozen-base-training-only-scalar-calibration"
        or report["contract"]["initial"] != str(warm_path)
        or report["initialHash"] != initial["warmInitialHash"]
        or completion["reportHash"] != initial["calibrationReportHash"]
        or completion["weightsHash"] != initial["weightsHash"]
        or report["weightsHash"] != initial["weightsHash"]
        or report["weights"] != initial["weights"]
        or any(warm[key] != initial[key] for key in ("anchors", "anchorsHash"))
        or any(
            digest(warm[key]) != warm[key + "Hash"] for key in ("weights", "anchors")
        )
    ):
        raise ValueError("Calibrated ancestor contract changed")


def coefficients(network, data, deadline):
    """Only training groups contribute to the scalar objective or selection."""
    arrays = [[], [], []]
    total = len(data["train"])
    with torch.inference_mode():
        for start in range(0, total, 32):
            check_deadline(deadline)
            ids = data["train"][start : start + 32]
            rows = [data["rows"][i] for i in ids]
            lengths = [len(row) for row in rows]
            scores = (
                network.base(
                    torch.from_numpy(np.concatenate(rows)[:, :-1]).to(
                        next(network.parameters()).device
                    )
                )
                .cpu()
                .numpy()
                .reshape(-1)
                .astype(np.float64)
            )
            offset = 0
            for index, row, count in zip(ids, rows, lengths):
                teacher = int(data["teachers"][index])
                q = scores[offset : offset + count]
                phi = row[:, -1].astype(np.float64)
                other = np.arange(count) != teacher
                arrays[0].append(0.1 - q[teacher] + q[other])
                arrays[1].append(phi[other] - phi[teacher])
                arrays[2].append(np.full(count - 1, 1.0 / (total * (count - 1))))
                offset += count
    return _terms(*(np.concatenate(values) for values in arrays))


def _diagnostics(network, data, deadline):
    result = {}
    with torch.inference_mode():
        for split in ("train", "heldout"):
            correct, objective = 0, 0.0
            for start in range(0, len(data[split]), 32):
                check_deadline(deadline)
                ids = data[split][start : start + 32]
                rows = [data["rows"][i] for i in ids]
                values = (
                    network(
                        torch.from_numpy(np.concatenate(rows)).to(
                            next(network.parameters()).device
                        )
                    )
                    .cpu()
                    .numpy()
                    .reshape(-1)
                )
                if not np.isfinite(values).all():
                    raise ValueError("Nonfinite deployed scalar-model scores")
                offset = 0
                for index, row in zip(ids, rows):
                    q = values[offset : offset + len(row)]
                    teacher = int(data["teachers"][index])
                    correct += int(q.argmax() == teacher)
                    objective += float(
                        np.maximum(0, 0.1 - q[teacher] + np.delete(q, teacher)).mean()
                    )
                    offset += len(row)
            result[split] = {
                "groups": len(data[split]),
                "top1TeacherAgreement": correct / len(data[split]),
                "runtimeFloat32ExpectedHinge": objective / len(data[split]),
            }
    return result


def calibrate(config):
    if config.mode not in (
        "structure-control",
        "structure-feature",
        "bomb-control",
        "bomb-feature",
    ) or config.device not in ("cpu", "mps"):
        raise ValueError("Invalid calibration mode or device")
    if (
        not config.namespace
        or len(config.namespace) > 256
        or not math.isfinite(config.deadline)
    ):
        raise ValueError("Invalid calibration namespace or deadline")
    out = Path(config.out).resolve()
    try:
        return _calibrate(config, out)
    except DeadlineReached:
        return {"complete": False, "status": "deadline_reached"}


def _calibrate(config, out):
    bomb = config.mode.startswith("bomb-")
    sources = (
        "structure_calibrate.py",
        "structure_model.py",
        "imitation_fit.py",
        "counterfactual_fit.py",
        "models.py",
        "experience.py",
        "train.py",
    )
    if bomb:
        sources = (*sources, "bomb_model.py")
    initial = json.loads(Path(config.initial).read_text())
    if bomb:
        verify_calibrated_ancestor(initial)
    for name in ("weights", "anchors"):
        if digest(initial[name]) != initial[name + "Hash"]:
            raise ValueError("Initial artifact checksum mismatch")
    contract = {
        k: str(v.resolve()) if isinstance(v, Path) else v
        for k, v in asdict(config).items()
        if k not in ("out", "resume")
    }
    contract.update(
        datasetHash=digest(config.dataset),
        initialHash=digest(config.initial),
        sources={name: digest(Path(__file__).with_name(name)) for name in sources},
        runtime={
            "python": platform.python_version(),
            "torch": torch.__version__,
            "numpy": np.__version__,
        },
    )
    manifest = out / "manifest.json"
    if manifest.exists():
        if not config.resume:
            raise ValueError("Existing calibration requires explicit resume")
        if json.loads(manifest.read_text())["contract"] != contract:
            raise ValueError("Calibration contract changed")
        completion = out / "completion.json"
        if not completion.exists():
            raise ValueError("Incomplete calibration output requires audit")
        done = json.loads(completion.read_text())
        if (
            digest(out / "report.json") != done["reportHash"]
            or digest(out / "weights.pt") != done["weightsHash"]
        ):
            raise ValueError("Completed calibration checksum mismatch")
        report = json.loads((out / "report.json").read_text())
        if (
            report["contract"] != contract
            or not report["complete"]
            or report["weightsHash"] != done["weightsHash"]
            or report["weights"] != str(out / "weights.pt")
            or report.get("baseUnchanged") is not True
            or report["datasetHash"] != contract["datasetHash"]
            or report["initialHash"] != contract["initialHash"]
            or report["featureMode"] != config.mode
        ):
            raise ValueError("Completed calibration report mismatch")
        return report
    if config.resume:
        raise ValueError("No completed calibration to resume")
    check_deadline(config.deadline)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Uncommitted calibration output requires audit")
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = out / "calibration.lock"
    with lock.open("x") as stream:
        stream.write(str(os.getpid()))
    try:
        atomic(manifest, {"contract": contract})
        check_deadline(config.deadline)
        data = load_dataset(config.dataset, config.namespace, config.mode)
        if data["hash"] != contract["datasetHash"]:
            raise ValueError("Dataset changed while loading")
        if config.device == "mps" and not torch.backends.mps.is_available():
            raise RuntimeError("Metal GPU unavailable; refusing silent fallback")
        torch.set_num_threads(2)
        if bomb:
            from bomb_model import load_bomb_student

            network = load_bomb_student(
                initial["weights"], config.mode, device=config.device
            )
        else:
            network = load_structure_student(
                initial["weights"], config.mode, device=config.device
            )
        before = tensor_state_hash(network.base.state_dict())
        a, b, weights = coefficients(network, data, config.deadline)
        coefficient_hash = hashlib.sha256(
            b"".join(v.astype("<f8").tobytes() for v in (a, b, weights))
        ).hexdigest()
        check_deadline(config.deadline)
        solution = (
            solve_hinge(a, b, weights, deadline=config.deadline)
            if config.mode.endswith("-feature")
            else None
        )
        value = solution["float32Weight"] if solution else 0.0
        with torch.no_grad():
            scalar = network.reserve_weight if bomb else network.residual_weight
            scalar.fill_(value)
        diagnostics = _diagnostics(network, data, config.deadline)
        after = tensor_state_hash(network.base.state_dict())
        if before != after:
            raise AssertionError("Frozen base weights changed")
        check_deadline(config.deadline)
        pending = out / "weights.partial.pt"
        _save_torch(
            pending, {"student": network.state_dict(), "featureMode": config.mode}
        )
        report = {
            "complete": True,
            "status": "complete",
            "kind": "frozen-calibrated-base-bomb-reserve"
            if bomb
            else "frozen-base-training-only-scalar-calibration",
            "weights": str(out / "weights.pt"),
            "weightsHash": digest(pending),
            "datasetHash": data["hash"],
            "initialHash": digest(config.initial),
            "baseWeightsHash": before,
            "baseUnchanged": True,
            "coefficientHash": coefficient_hash,
            "coefficientTerms": len(a),
            "reserveWeight" if bomb else "residualWeight": value,
            "featureMode": config.mode,
            "solver": solution,
            "zeroWeightObjective": hinge_objective(a, b, weights, 0.0),
            "selectedSurrogateObjective": hinge_objective(a, b, weights, value),
            "diagnostics": diagnostics,
            "sourceGroups": len(data["rows"]),
            "sourceRounds": len(set(data["roundIds"])),
            "scenarios": data["scenarios"],
            "splitScenarios": {
                split: dict(Counter(data["rowScenarios"][i] for i in data[split]))
                for split in ("train", "heldout")
            },
            "splitIndicesHash": {
                split: hashlib.sha256(data[split].astype("<i8").tobytes()).hexdigest()
                for split in ("train", "heldout")
            },
            "contract": contract,
        }
        if (
            digest(config.dataset) != contract["datasetHash"]
            or digest(config.initial) != contract["initialHash"]
            or any(
                digest(initial[name]) != initial[name + "Hash"]
                for name in ("weights", "anchors")
            )
            or any(
                digest(Path(__file__).with_name(name)) != value
                for name, value in contract["sources"].items()
            )
        ):
            raise ValueError("Calibration inputs changed before publication")
        if bomb:
            verify_calibrated_ancestor(initial)
        check_deadline(config.deadline)
        pending.replace(out / "weights.pt")
        atomic(out / "report.json", report)
        atomic(
            out / "completion.json",
            {
                "reportHash": digest(out / "report.json"),
                "weightsHash": report["weightsHash"],
            },
        )
        return report
    finally:
        lock.unlink(missing_ok=True)
