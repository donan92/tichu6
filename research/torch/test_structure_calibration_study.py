import copy
import json

import pytest

from counterfactual_eval import EvaluationState, build_tasks, checksum
from structure_calibration_study import (
    parser,
    verify_fixed_control,
    verify_matched_calibrations,
)
from test_counterfactual_eval import result


def calibrations():
    control = {
        "complete": True,
        "datasetHash": "same-data",
        "initialHash": "same-warm-initializer",
        "baseWeightsHash": "same-frozen-tensors",
        "coefficientHash": "same-training-only-coefficients",
        "splitIndicesHash": {"train": "same-train", "heldout": "same-heldout"},
        "baseUnchanged": True,
        "residualWeight": 0,
        "contract": {
            "mode": "structure-control",
            "namespace": "shared-round-split",
            "objective": "expected-random-hinge",
            "sources": {"engine": "unchanged"},
        },
    }
    candidate = copy.deepcopy(control)
    candidate["contract"]["mode"] = "structure-feature"
    candidate["residualWeight"] = -0.8
    return [control, candidate]


def test_only_scalar_changes_and_base_coefficients_remain_identical():
    verify_matched_calibrations(calibrations())
    for key, value in (
        ("baseUnchanged", False),
        ("baseWeightsHash", "changed"),
        ("coefficientHash", "changed"),
        ("splitIndicesHash", {"train": "different", "heldout": "different"}),
        ("complete", False),
    ):
        changed = calibrations()
        changed[1][key] = value
        with pytest.raises(ValueError):
            verify_matched_calibrations(changed)
    changed = calibrations()
    changed[1]["contract"]["objective"] = "different"
    with pytest.raises(ValueError, match="Only use of"):
        verify_matched_calibrations(changed)
    changed = calibrations()
    changed[0]["residualWeight"] = 0.001
    with pytest.raises(ValueError, match="zero residual"):
        verify_matched_calibrations(changed)


def completed_evaluation(path):
    names = ["initial", "structure-control", "structure-feature", "teacher-reference"]
    manifest = {
        "weights": {name: {} for name in names},
        "namespace": "fresh-calibration-development",
        "pairs": 7,
    }
    tasks = build_tasks(names, manifest["namespace"], 7)
    state = EvaluationState(path, manifest, tasks)
    while state.completed < len(tasks):
        task = state.assign("actor")
        state.accept("actor", result(task))
    return state.report(), state


def test_zero_head_control_has_identical_rounds_but_is_not_another_sample(tmp_path):
    report, state = completed_evaluation(tmp_path)
    assert verify_fixed_control(report, tmp_path) == {
        "identical": True,
        "rounds": 14,
        "independentObservations": False,
    }
    changed = copy.deepcopy(report)
    changed["results"]["structure-control"][0] += 1
    with pytest.raises(ValueError, match="differ"):
        verify_fixed_control(changed, tmp_path)
    # Moves are not present in aggregate report fields, but remain a mandatory
    # frozen-control check even with an otherwise valid recomputed checksum.
    index = next(t["id"] for t in state.tasks if t["model"] == "structure-control")
    path = tmp_path / "evaluation-snapshot.json"
    saved = json.loads(path.read_text())
    saved["snapshot"]["records"][index]["moves"] += 1
    saved["hash"] = checksum(saved["snapshot"])
    path.write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="round records differ"):
        verify_fixed_control(report, tmp_path)


def test_snapshot_integrity_and_no_gradient_schedule_knobs(tmp_path):
    report, _ = completed_evaluation(tmp_path)
    path = tmp_path / "evaluation-snapshot.json"
    saved = json.loads(path.read_text())
    saved["hash"] = "corrupt"
    path.write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="checksum"):
        verify_fixed_control(report, tmp_path)
    args = parser().parse_args(
        ["--out", "output", "--initial-root", "initial", "--deadline", "1795668384.678"]
    )
    assert not hasattr(args, "steps") and not hasattr(args, "batch")
