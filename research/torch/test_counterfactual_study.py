import copy
import uuid

import numpy as np
import pytest

import counterfactual_study
from counterfactual_study import (
    COMPARISONS,
    selection,
    verify_data_scale_alignment,
    verify_pairing_alignment,
    whole_round_prefix,
)


def report(initial=0, absolute=2, relative=20):
    rates = {"overcallPartner": 0.0, "missedFinish": 0.1, "firstOut": 0.4}
    return {
        "complete": True,
        "manifestHash": uuid.uuid4().hex,
        "results": {
            "initial": [initial] * 28,
            "absolute": [absolute] * 28,
            "relative": [relative] * 28,
        },
        "behavior": {
            key: {"rates": copy.deepcopy(rates)}
            for key in ("initial", "absolute", "relative")
        },
    }


def test_both_seeds_and_behavior_are_required():
    assert selection([report(), report()])["eligible"]
    assert not selection([report(relative=-20), report()])["eligible"]
    assert not selection([report(absolute=30), report(absolute=30)])["eligible"]
    worse = report()
    worse["behavior"]["relative"]["rates"]["missedFinish"] += 0.021
    assert not selection([worse, report()])["eligible"]
    with pytest.raises(ValueError, match="Two independent"):
        selection([report()])


def test_incomplete_nonfinite_and_unmatched_results_rejected():
    bad = report()
    bad["complete"] = False
    with pytest.raises(ValueError, match="Incomplete"):
        selection([bad, report()])
    bad = report()
    bad["results"]["relative"][0] = float("nan")
    with pytest.raises(ValueError, match="nonfinite"):
        selection([bad, report()])
    bad = report()
    bad["results"]["relative"] = [1.0, 2.0]
    with pytest.raises(ValueError, match="Unmatched"):
        selection([bad, report()])


def test_duplicate_evaluation_cannot_supply_two_seeds():
    item = report()
    with pytest.raises(ValueError, match="Duplicate evaluation"):
        selection([item, item])


def test_anchor_study_changes_only_preservation_strength():
    control, candidate = COMPARISONS["anchor-strength"].values()
    assert control["objective"] == candidate["objective"] == "relative"
    assert control["anchor_strength"] == 0.25
    assert candidate["anchor_strength"] == 0.0625
    values = [report(), report()]
    for item in values:
        for field in ("results", "behavior"):
            item[field]["anchor-control"] = item[field].pop("absolute")
            item[field]["anchor-quarter"] = item[field].pop("relative")
    outcome = selection(values, "anchor-control", "anchor-quarter")
    assert outcome["eligible"]
    assert outcome["vsControl"]["mean"] == 18
    values[0]["behavior"]["anchor-quarter"]["rates"]["firstOut"] -= 0.021
    assert not selection(values, "anchor-control", "anchor-quarter")["eligible"]
    with pytest.raises(ValueError, match="Distinct"):
        selection(values, "anchor-quarter", "anchor-quarter")


def test_pair_study_changes_only_pairing_and_requires_matched_states(monkeypatch):
    control, focused = COMPARISONS["pair-selection"].values()
    assert control["objective"] == focused["objective"] == "relative"
    assert control["anchor_strength"] == focused["anchor_strength"] == 0.25
    assert (control["pairing"], focused["pairing"]) == ("uniform", "teacher-random")
    base = {
        "roundIds": ["round0", "round0", "round1", "round1"],
        "rowScenarios": ["none"] * 4,
        "train": np.array([0, 1]),
        "heldout": np.array([2, 3]),
        "features": np.zeros((4, 2, 221)),
        "hash": "control",
    }
    changed = copy.deepcopy(base)
    changed["hash"] = "focused"
    # Different selected cards/actions are intended, but the source state is fixed.
    changed["features"][:, 0, 52] = 0.5
    changed["features"][:, 1, 208] = 1
    data = {"a": base, "b": changed}
    monkeypatch.setattr(
        counterfactual_study, "load_dataset", lambda path, _: data[path]
    )
    assert verify_pairing_alignment(["a", "b"], "shared", ["a" * 64] * 2)["aligned"]
    changed["features"][0, 0, 0] = 0.5
    with pytest.raises(ValueError, match="source states"):
        verify_pairing_alignment(["a", "b"], "shared", ["a" * 64] * 2)
    changed["features"][0, 0, 0] = 0
    changed["train"] = np.array([2, 3])
    with pytest.raises(ValueError, match="splits"):
        verify_pairing_alignment(["a", "b"], "shared", ["a" * 64] * 2)


def test_pair_dataset_fingerprints_must_match():
    with pytest.raises(ValueError, match="fingerprints"):
        verify_pairing_alignment([], "shared", ["a" * 64, "b" * 64])


def test_data_scale_uses_complete_nested_source_groups():
    # Some source rounds emit fewer than four choices; count groups, not rows.
    groups = ["a"] * 3 + ["b"] * 4 + ["c"] * 2 + ["d"] * 4
    assert whole_round_prefix(groups, 0.25) == 3
    assert whole_round_prefix(groups, 1.0) is None
    with pytest.raises(ValueError, match="contiguous"):
        whole_round_prefix(["a", "b", "a", "c", "d"], 0.25)
    with pytest.raises(ValueError, match="Too few"):
        whole_round_prefix(["a", "b", "c"], 0.25)
    with pytest.raises(ValueError, match="fraction"):
        whole_round_prefix(groups, 0.5)


def test_data_scale_rejects_unmatched_holdout_random_draws_and_other_changes():
    arms = list(COMPARISONS["data-scale"].values())
    assert arms[0] | {"source_fraction": 1.0} == arms[1]
    base = {
        "datasetHash": "master",
        "initialHash": "initial",
        "steps": 128,
        "quantileScheduleHash": "same-draws",
        "anchorScheduleHash": "same-anchors",
        "sampleScheduleHash": "different-actual-indices",
        "trainingSubset": {
            "masterPairs": 112,
            "heldoutPairs": 24,
            "heldoutIndicesHash": "same-holdout",
            "trainRounds": 5,
        },
        "contract": {
            "objective": "relative",
            "anchor_strength": 0.25,
            "batch": 256,
            "sampling": "quantile",
            "dataset_prefix_pairs": 28,
            "namespace": "same-split",
            "seed": 84211,
        },
    }
    large = copy.deepcopy(base)
    large["trainingSubset"]["trainRounds"] = 22
    large["contract"]["dataset_prefix_pairs"] = None
    large["sampleScheduleHash"] = "intentionally-different"
    assert verify_data_scale_alignment([base, large])["aligned"]
    for field, key, value in (
        (None, "quantileScheduleHash", "changed"),
        (None, "anchorScheduleHash", "changed"),
        (None, "datasetHash", "changed"),
        (None, "initialHash", "changed"),
        ("trainingSubset", "heldoutIndicesHash", "changed"),
        ("trainingSubset", "trainRounds", 5),
        ("contract", "anchor_strength", 0.0625),
        ("contract", "namespace", "changed"),
        ("contract", "seed", 52793),
        ("contract", "dataset_prefix_pairs", 112),
    ):
        bad = copy.deepcopy(large)
        (bad if field is None else bad[field])[key] = value
        with pytest.raises(ValueError):
            verify_data_scale_alignment([base, bad])
