import copy

import pytest

from imitation_study import ARMS, verify_matched_fits


def fits():
    base = {
        "complete": True,
        "datasetHash": "same-data",
        "initialHash": "same-initial",
        "steps": 128,
        "sampleScheduleHash": "same-states-and-draws",
        "splitIndicesHash": {"train": "same-train", "heldout": "same-heldout"},
        "actualNegativeScheduleHash": "different-random-other",
        "contract": {
            "negative": "random",
            "namespace": "common-whole-round-split",
            "seed": 84211,
            "steps": 128,
            "batch": 256,
            "sources": {"engine": "unchanged"},
        },
    }
    hard = copy.deepcopy(base)
    hard["contract"]["negative"] = "hard"
    hard["actualNegativeScheduleHash"] = "different-max-other"
    return [base, hard]


def test_only_negative_selection_may_differ():
    assert list(ARMS.values()) == ["random", "hard"]
    verify_matched_fits(fits())
    for key, value in (
        ("seed", 52793),
        ("namespace", "different-split"),
        ("steps", 256),
        ("negative", "random"),
        ("sources", {"engine": "changed"}),
    ):
        reports = fits()
        reports[1]["contract"][key] = value
        with pytest.raises(ValueError, match="Only negative"):
            verify_matched_fits(reports)


def test_incomplete_or_unmatched_samples_are_rejected():
    for key, value in (
        ("complete", False),
        ("datasetHash", "changed"),
        ("initialHash", "changed"),
        ("steps", 127),
        ("sampleScheduleHash", "changed"),
        ("splitIndicesHash", {"train": "changed", "heldout": "changed"}),
    ):
        reports = fits()
        reports[1][key] = value
        with pytest.raises(ValueError):
            verify_matched_fits(reports)
    with pytest.raises(ValueError, match="Two complete"):
        verify_matched_fits(fits()[:1])
