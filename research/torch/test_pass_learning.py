import copy

import pytest

from train_day_teacher import validate_teacher_data


def data(namespace):
    return {
        "manifest": {
            "continuation": "pass-base-v1",
            "actionSpace": "pass-v1",
            "parentSHA256": "head",
            "parentThreshold": 5,
            "cardBaseSHA256": "base",
            "modelSHA256": "reference",
            "namespace": namespace,
        },
        "deals": {namespace},
    }


def test_pass_splits_require_same_frozen_base_and_distinct_deals():
    train, validation = data("train"), data("validation")
    validate_teacher_data(train, validation, "head", 5, "pass", "base")
    for field in ("cardBaseSHA256", "actionSpace", "continuation"):
        changed = copy.deepcopy(validation)
        changed["manifest"][field] = "wrong"
        with pytest.raises(ValueError):
            validate_teacher_data(train, changed, "head", 5, "pass", "base")
    with pytest.raises(ValueError):
        validate_teacher_data(train, train, "head", 5, "pass", "base")
    with pytest.raises(ValueError):
        validate_teacher_data(train, validation, "head", 5)


def test_pass_evaluation_uses_expanded_policy_for_candidate_and_active_parent(
    tmp_path, monkeypatch
):
    import json

    import train_local as local

    for name in ("parent.json", "candidate.json", "card-base.json"):
        (tmp_path / name).write_text("{}")
    (tmp_path / "reference.json").write_text('{"parameters":[],"threshold":5}')
    requests = []

    class Bridge:
        def __init__(self, *args):
            pass

        def request(self, **request):
            requests.append(request)
            return {"models": [[], []]}

        def close(self):
            pass

    monkeypatch.setattr(local, "Bridge", Bridge)
    monkeypatch.setattr(local, "validate_rows", lambda *args: None)
    monkeypatch.setattr(local, "verify_runtime", lambda *args: None)
    for active in (False, True):
        local.evaluate_matches(
            tmp_path,
            {
                "action_space": "pass",
                "pass_parent_active": active,
                "actors": 1,
                "pairs": 4,
                "namespace": "fresh",
            },
            tmp_path,
            1e20,
        )
        for request in requests[-3:]:
            assert request["models"][0]["kind"] == "neural-pass"
            assert request["models"][1]["kind"] == (
                "neural-pass" if active else "neural"
            )
            assert request["opponent"] == request["models"][1]
        selection = json.loads((tmp_path / "selection.json").read_text())
        assert selection["candidate"]["cardBasePath"].endswith("card-base.json")
