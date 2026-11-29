import copy

import pytest

from calibrate_day_choice import SCENARIOS, THRESHOLDS, policies, run
from day_program import TRAINING_END


def controls():
    base = {"kind": "neural", "parameters": list(range(9)), "threshold": 10}
    return {**base, "path": "parent"}, {**base, "path": "student"}


def test_fixed_grid_keeps_two_controls_and_isolates_configuration():
    parent, student = controls()
    original = copy.deepcopy((parent, student))
    models = policies(parent, student)
    assert len(models) == 6
    assert tuple(row["threshold"] for row in models[2:]) == THRESHOLDS
    assert all(row["path"] == "student" for row in models[2:])
    models[2]["parameters"][0] = 999
    assert (parent, student) == original
    assert models[0]["parameters"][0] == 0
    assert models[1]["parameters"][0] == 0
    assert len(policies(parent, student, 0)) == 3


@pytest.mark.parametrize("selected", [10, 3, False, True, float("nan")])
def test_old_or_unregistered_threshold_cannot_advance(selected):
    with pytest.raises(ValueError, match="Unregistered"):
        policies(*controls(), selected)


def test_calibration_cannot_change_declarations_or_parameters():
    parent, student = controls()
    student = copy.deepcopy(student)
    student["declarations"] = {"small": 7, "large": 3.5}
    with pytest.raises(ValueError, match="Declaration"):
        policies(parent, student)
    del student["declarations"]
    student["parameters"][0] = 1
    with pytest.raises(ValueError, match="parameters"):
        policies(parent, student)


def test_sample_totals_and_cutoff_reserve(monkeypatch, tmp_path):
    assert sum(v[0] for v in SCENARIOS["screen"].values()) * 6 * 2 == 15360
    assert sum(v[0] for v in SCENARIOS["replicate"].values()) * 3 * 2 == 39936
    monkeypatch.setattr("calibrate_day_choice.time.time", lambda: TRAINING_END - 10799)
    with pytest.raises(ValueError, match="three hours"):
        run(tmp_path, tmp_path, tmp_path / "output", 16)
    assert not (tmp_path / "output").exists()
