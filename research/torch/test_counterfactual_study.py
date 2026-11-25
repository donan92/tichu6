import copy
import uuid

import pytest

from counterfactual_study import selection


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
