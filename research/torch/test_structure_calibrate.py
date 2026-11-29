import json
import math
import time
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest
import torch

import structure_calibrate as calibration
from imitation_fit import load_dataset
from structure_calibrate import (
    Config,
    calibrate,
    coefficients,
    solve_hinge,
    tensor_state_hash,
)
from structure_model import load_structure_student
from test_counterfactual_fit import make_initial
from test_imitation_fit import make_dataset
from train import digest


@pytest.fixture
def config(tmp_path):
    dataset = tmp_path / "groups.jsonl"
    groups = make_dataset(dataset)
    for group in groups:
        for index, row in enumerate(group["rows"]):
            row.append(float(index != group["teacher"]))
    dataset.write_text("".join(json.dumps(group) + "\n" for group in groups))
    return Config(
        dataset,
        make_initial(tmp_path / "initial"),
        tmp_path / "fit",
        "unit-scalar-calibration",
        time.time() + 120,
    )


@pytest.mark.parametrize(
    ("a", "b", "weights", "interval", "value"),
    [
        ([1], [-1], [1], (1, None), 1),
        ([1], [1], [1], (None, -1), -1),
        ([-2, 1], [1, -1], [1, 1], (1, 2), 1),
        ([1, 1], [1, -1], [1, 1], (-1, 1), 0),
        ([1, 1], [-1, 1], [2, 1], (1, 1), 1),
        ([2, -3], [0, 0], [1, 1], (None, None), 0),
        ([-0.0], [1], [1], (None, 0), 0),
    ],
)
def test_exact_kinks_flats_rays_and_signed_zero(a, b, weights, interval, value):
    for scale in (1.0, 1e-20, 1e20):
        result = solve_hinge(a, b, np.asarray(weights) * scale)
        assert result["minimizerInterval"] == dict(zip(("lower", "upper"), interval))
        assert result["continuousWeight"] == value
        assert result["float32Weight"] == value
        if value == 0:
            assert math.copysign(1, result["float32Weight"]) == 1


def test_rounding_chooses_neighbor_using_training_loss_not_nearest_decimal():
    result = solve_hinge([1], [-3], [1])
    assert result["continuousWeightExact"] == "1/3"
    assert result["float32Weight"] == float(np.float32(1 / 3))
    assert result["float32Objective"] == 0
    lower = float(np.nextafter(np.float32(1 / 3), np.float32(-math.inf)))
    assert 1 - 3 * lower > 0
    negative = solve_hinge([1], [3], [1])
    assert negative["float32Weight"] == -result["float32Weight"]
    with pytest.raises(ValueError, match="float32"):
        solve_hinge([1e100], [-1], [1])


def test_duplicate_knots_permutation_and_large_bounded_input():
    a = np.tile([1.0, 1.0, -3.0], 1000)
    b = np.tile([-1.0, 1.0, 0.0], 1000)
    weights = np.tile([2.0, 1.0, 1.0], 1000) / 1000
    result = solve_hinge(a, b, weights)
    order = np.random.default_rng(1).permutation(len(a))
    reordered = solve_hinge(a[order], b[order], weights[order])
    for key in ("continuousWeightExact", "minimizerIntervalExact", "float32Weight"):
        assert result[key] == reordered[key]
    assert result["float32Weight"] == 1
    # Distinct exact rational knots can round to the same binary64 value.
    p = float(np.nextafter(1.0, 2.0))
    q = float(np.nextafter(np.nextafter(3.0, 4.0), 4.0))
    lower, upper = Fraction.from_float(p) / Fraction.from_float(q), Fraction(1, 3)
    assert lower < upper and float(lower) == float(upper)
    almost = solve_hinge([-1, p], [3, -q], [q, 3])
    assert almost["minimizerIntervalExact"] == {
        "lower": str(lower),
        "upper": str(upper),
    }
    assert almost["continuousWeightExact"] == str(lower)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -float("inf")])
def test_nonfinite_terms_and_invalid_weights_rejected(bad):
    for a, b, weights in (([bad], [1], [1]), ([1], [bad], [1]), ([1], [1], [bad])):
        with pytest.raises(ValueError):
            solve_hinge(a, b, weights)
    for weight in (0, -1):
        with pytest.raises(ValueError):
            solve_hinge([1], [1], [weight])
    with pytest.raises(ValueError):
        solve_hinge([1, 2], [1], [1])
    with pytest.raises(ValueError, match="breakpoint"):
        solve_hinge([1e308], [1e-308], [1])


def test_coefficients_weight_groups_equally_and_never_read_heldout(config):
    initial = json.loads(config.initial.read_text())
    network = load_structure_student(initial["weights"], config.mode)
    row = np.zeros((2, 222), dtype=np.float32)
    row[1, -1] = 1
    other = np.zeros((4, 222), dtype=np.float32)
    other[:, -1] = (0, 0.2, 0.4, 1)
    data = {
        "rows": [row, other, np.full((2, 222), np.nan)],
        "teachers": np.array([0, 1, 0]),
        "train": np.array([0, 1]),
    }
    a, b, weights = coefficients(network, data, config.deadline)
    np.testing.assert_allclose(a, 0.1)
    assert weights[0] == 0.5
    np.testing.assert_allclose(weights[1:], 1 / 6)
    assert weights.sum() == pytest.approx(1)
    assert len(b) == 4


def test_calibration_freezes_base_and_control_has_same_coefficients(config):
    initial = json.loads(config.initial.read_text())
    before = digest(initial["weights"])
    candidate = calibrate(config)
    control = calibrate(
        replace(config, mode="structure-control", out=config.out.parent / "control")
    )
    assert candidate["complete"] and control["complete"]
    assert candidate["baseUnchanged"] and control["baseUnchanged"]
    assert candidate["baseWeightsHash"] == control["baseWeightsHash"]
    assert candidate["coefficientHash"] == control["coefficientHash"]
    assert candidate["splitIndicesHash"] == control["splitIndicesHash"]
    assert control["residualWeight"] == 0
    assert candidate["residualWeight"] < 0
    assert candidate["selectedSurrogateObjective"] <= candidate["zeroWeightObjective"]
    warm = torch.load(initial["weights"], weights_only=True)["models"]["student"]
    for report in (candidate, control):
        loaded = load_structure_student(report["weights"], report["featureMode"])
        assert tensor_state_hash(loaded.base.state_dict()) == tensor_state_hash(warm)
        assert all(
            torch.equal(value, loaded.base.state_dict()[key])
            for key, value in warm.items()
        )
    assert digest(initial["weights"]) == before


def test_heldout_changes_do_not_change_selected_scalar_or_coefficient_hash(config):
    first = calibrate(config)
    data = load_dataset(config.dataset, config.namespace, config.mode)
    groups = [json.loads(line) for line in config.dataset.read_text().splitlines()]
    for index in data["heldout"]:
        group = groups[index]
        group["teacher"] = (group["teacher"] + 1) % len(group["rows"])
        for row in group["rows"]:
            row[0] += 3
            row[-1] = 1 - row[-1]
    other = config.dataset.parent / "different-heldout.jsonl"
    other.write_text("".join(json.dumps(group) + "\n" for group in groups))
    second = calibrate(
        replace(config, dataset=other, out=config.out.parent / "heldout-change")
    )
    assert second["coefficientHash"] == first["coefficientHash"]
    assert second["residualWeight"] == first["residualWeight"]
    assert second["solver"] == first["solver"]


def test_completed_reuse_is_read_only_and_rejects_changed_contract_or_weights(config):
    result = calibrate(config)
    before = {p.name: p.read_bytes() for p in config.out.iterdir()}
    assert calibrate(replace(config, resume=True)) == result
    assert before == {p.name: p.read_bytes() for p in config.out.iterdir()}
    with pytest.raises(ValueError, match="explicit resume"):
        calibrate(config)
    with pytest.raises(ValueError, match="contract"):
        calibrate(replace(config, mode="structure-control", resume=True))
    with Path(result["weights"]).open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        calibrate(replace(config, resume=True))


def test_deadline_before_work_and_before_publication_has_no_usable_weights(
    config, monkeypatch
):
    assert calibrate(replace(config, deadline=time.time() - 1)) == {
        "complete": False,
        "status": "deadline_reached",
    }
    assert not config.out.exists()
    original = calibration._save_torch

    def save_then_expire(path, value):
        original(path, value)
        monkeypatch.setattr(calibration.time, "time", lambda: config.deadline + 1)

    monkeypatch.setattr(calibration, "_save_torch", save_then_expire)
    assert calibrate(config)["status"] == "deadline_reached"
    assert (config.out / "weights.partial.pt").exists()
    assert not (config.out / "weights.pt").exists()
    assert not (config.out / "report.json").exists()
    with pytest.raises(ValueError, match="Incomplete"):
        calibrate(replace(config, resume=True))


def test_mutated_warm_artifact_is_rejected_and_solver_obeys_deadline(config):
    initial = json.loads(config.initial.read_text())
    with Path(initial["anchors"]).open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises(ValueError, match="Initial artifact"):
        calibrate(config)
    assert not config.out.exists()
    with pytest.raises(calibration.DeadlineReached):
        solve_hinge([1], [-1], [1], deadline=time.time() - 1)
