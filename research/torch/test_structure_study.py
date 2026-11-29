import asyncio
import copy
import uuid
from pathlib import Path

import pytest

from counterfactual_eval import evaluate
from structure_study import ARMS, select_structure, verify_matched_fits


def fits():
    control = {
        "complete": True,
        "datasetHash": "shared-data",
        "initialHash": "shared-initial",
        "steps": 128,
        "sampleScheduleHash": "shared-groups-draws",
        "actualNegativeScheduleHash": "shared-negatives",
        "splitIndicesHash": {"train": "shared-train", "heldout": "shared-heldout"},
        "contract": {
            "feature_mode": "structure-control",
            "negative": "random",
            "namespace": "shared-round-split",
            "seed": 84211,
            "steps": 128,
            "batch": 256,
            "sources": {"engine": "unchanged"},
        },
    }
    candidate = copy.deepcopy(control)
    candidate["contract"]["feature_mode"] = "structure-feature"
    return [control, candidate]


def report(candidate=20, teacher=5):
    values = {
        "initial": 0,
        "structure-control": 2,
        "structure-feature": candidate,
        "teacher-reference": teacher,
    }
    rates = {"overcallPartner": 0.0, "missedFinish": 0.1, "firstOut": 0.4}
    return {
        "complete": True,
        "manifestHash": uuid.uuid4().hex,
        "results": {key: [value] * 28 for key, value in values.items()},
        "behavior": {key: {"rates": copy.deepcopy(rates)} for key in values},
    }


def test_structure_arms_change_only_feature_and_share_actual_negatives():
    assert list(ARMS.values()) == ["structure-control", "structure-feature"]
    verify_matched_fits(fits())
    for key, value in (
        ("datasetHash", "changed"),
        ("actualNegativeScheduleHash", "changed"),
        ("sampleScheduleHash", "changed"),
        ("complete", False),
    ):
        changed = fits()
        changed[1][key] = value
        with pytest.raises(ValueError):
            verify_matched_fits(changed)
    for key, value in (("seed", 52793), ("batch", 128), ("negative", "mean")):
        changed = fits()
        changed[1]["contract"][key] = value
        with pytest.raises(ValueError, match="Only the residual"):
            verify_matched_fits(changed)
    changed = fits()
    for item in changed:
        item["contract"]["negative"] = "mean"
    with pytest.raises(ValueError, match="random-negative"):
        verify_matched_fits(changed)


def test_teacher_reference_is_an_additional_gate_not_a_weaker_control():
    outcome = select_structure([report(), report()])
    assert outcome["eligible"] and outcome["learningEligible"]
    assert outcome["vsTeacherReference"]["mean"] == 15
    outcome = select_structure([report(teacher=25), report(teacher=25)])
    assert outcome["learningEligible"] and not outcome["eligible"]
    assert not outcome["teacherReferenceGate"]
    outcome = select_structure([report(teacher=21), report(teacher=-20)])
    assert outcome["vsTeacherReference"]["interval95"][0] > 0
    assert not outcome["eligible"], "One initializer lost to the teacher reference"
    bad = report()
    bad["behavior"]["structure-feature"]["rates"]["missedFinish"] += 0.021
    assert not select_structure([bad, report()])["eligible"]
    bad = report()
    bad["results"]["teacher-reference"] = [float("nan")] * 28
    with pytest.raises(ValueError, match="nonfinite teacher"):
        select_structure([bad, report()])
    bad = report()
    with pytest.raises(ValueError, match="Duplicate evaluation"):
        select_structure([bad, bad])


def test_structure_eval_modes_and_teacher_flag_fail_before_launch(tmp_path):
    weights = {"initial": Path("unused")}
    invalid = [
        {"teacher_reference": True},
        {"teacher_reference": 1},
        {"structure_modes": {}},
        {"structure_modes": {"initial": "base"}},
        {"structure_modes": {"wrong": "structure-control"}},
    ]
    for kwargs in invalid:
        with pytest.raises(ValueError):
            asyncio.run(
                evaluate(tmp_path, weights, "fresh-development", 7, "node", **kwargs)
            )
