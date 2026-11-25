import copy
import json

import pytest
import torch

from recovery import COUNTERS, RecoveryLearner, record_development
from recovery_study import RATIOS, select_candidate
from test_experience import args as base_args
from test_experience import rows
from train import Learner, digest


def arguments(path, updates=1, every=4, **changes):
    args = base_args(path)
    args.rl_updates = updates
    args.update_every = every
    args.model_seed = 84211
    args.validation_rounds = 4
    args.development_only = True
    for key, value in changes.items():
        setattr(args, key, value)
    return args


def test_sparse_updates_are_real_and_resume_preserves_cadence(tmp_path):
    learner = RecoveryLearner(arguments(tmp_path))
    try:
        learner.anchored = False
        learner.state["stage"] = "train"
        learner.replay.add(rows(32, 0.2), [0.1] * 32)
        before = copy.deepcopy(learner.models["teacher"].state_dict())
        for count in range(3):
            learner.state["trainingRounds"] = count
            learner.update()
        assert learner.state["teacherUpdates"] == 0
        learner.state["trainingRounds"] = 3
        learner.save()
    finally:
        learner.lock.unlink(missing_ok=True)
    resumed = RecoveryLearner(arguments(tmp_path, resume=True))
    try:
        resumed.anchored = False
        resumed.update()
        assert resumed.state["teacherUpdates"] == resumed.state["studentUpdates"] == 1
        assert any(
            not torch.equal(before[k], v)
            for k, v in resumed.models["teacher"].state_dict().items()
        )
        resumed.state["trainingRounds"] = 4
        resumed.update()
        assert resumed.state["teacherUpdates"] == 1
        resumed.save()
    finally:
        resumed.lock.unlink(missing_ok=True)
    with pytest.raises(ValueError, match="settings changed"):
        RecoveryLearner(arguments(tmp_path, every=1, resume=True))


def test_warm_training_unchanged_and_development_never_opens_final(tmp_path):
    learner = RecoveryLearner(arguments(tmp_path))
    try:
        assert learner.update_batches() == 4
        learner.state["stage"] = "train"
        learner.state["lastDevelopmentEvaluation"] = {"path": "test", "hash": "test"}
        learner.state["behaviorHistory"] = []
        learner.finish_training()
        assert learner.stopping and learner.state["status"] == "complete"
        assert not (tmp_path / "final-manifest.json").exists()
        report = json.loads((tmp_path / "development-report.json").read_text())
        assert report["kind"] == "development-not-holdout"
        assert digest(report["weights"]) == report["weightsHash"]
    finally:
        learner.lock.unlink(missing_ok=True)


def test_validation_boundary_waits_for_pending_rounds(tmp_path):
    learner = RecoveryLearner(arguments(tmp_path))
    try:
        learner.state["stage"] = "train"
        learner.state["experiment"]["trainLimit"] = 100
        learner.state["trainingRounds"] = 3
        task = learner.task()
        assert task["kind"] == "train"
        assert learner.task() == {"wait": True}
        learner.pending.clear()
        learner.state["trainingRounds"] = 4
        task = learner.task()
        assert task["kind"] == "evaluation" and task["behaviorMetrics"]
    finally:
        learner.lock.unlink(missing_ok=True)


def test_evaluation_returns_actor_ack_and_never_trains(tmp_path):
    learner = RecoveryLearner(arguments(tmp_path))
    try:
        learner.state["stage"] = "train"
        learner.begin_evaluation()
        task = learner.task()
        before = learner.models["teacher"][0].weight.detach().clone()
        reply = learner.result(
            {
                "task": task["id"],
                "delta": [100, 0],
                "behavior": dict.fromkeys(COUNTERS, 0),
                "firstOut": True,
                "rows": None,
                "targets": [],
                "moves": 1,
            }
        )
        assert reply == {"ok": True}
        assert learner.state["teacherUpdates"] == learner.replay.size == 0
        torch.testing.assert_close(
            before, learner.models["teacher"][0].weight, rtol=0, atol=0
        )
    finally:
        learner.lock.unlink(missing_ok=True)


def crash_after_development_report(path, monkeypatch):
    learner = RecoveryLearner(arguments(path))
    before = {
        key: copy.deepcopy(net.state_dict()) for key, net in learner.models.items()
    }
    try:
        learner.state["stage"] = "train"
        learner.begin_evaluation()
        total = learner.state["evaluation"]["total"]
        for index in range(total):
            task = learner.task()
            message = {
                "task": task["id"],
                "delta": [100, 0],
                "behavior": dict.fromkeys(COUNTERS, 0),
                "firstOut": True,
                "rows": None,
                "targets": [],
                "moves": 1,
            }
            if index < total - 1:
                assert learner.result(message) == {"ok": True}
                continue
            # The pending final result is saved, but its report is not yet known.
            learner.save()

            def crash_before_completion(_):
                raise RuntimeError("simulated crash before completion checkpoint")

            with monkeypatch.context() as patch:
                patch.setattr(Learner, "finish_evaluation", crash_before_completion)
                with pytest.raises(RuntimeError, match="simulated crash"):
                    learner.result(message)
            checkpoint = json.loads((path / "checkpoint.json").read_text())
            assert checkpoint["state"]["validations"] == []
            assert not checkpoint["state"].get("behaviorHistory")
            assert (path / "development-0.json").exists()
            return message, before
    finally:
        # Simulate a dead writer without running its graceful final checkpoint.
        learner.lock.unlink(missing_ok=True)


def test_resume_reconciles_identical_report_without_duplicate_completion(
    tmp_path, monkeypatch
):
    message, before = crash_after_development_report(tmp_path, monkeypatch)
    path = tmp_path / "development-0.json"
    report = json.loads(path.read_text())
    # Whitespace and object-key ordering do not change the report's full content.
    path.write_text(
        json.dumps(dict(reversed(list(report.items()))), separators=(",", ":"))
    )
    original_bytes = path.read_bytes()
    resumed = RecoveryLearner(arguments(tmp_path, resume=True))
    try:
        assert resumed.task()["id"] == message["task"]
        assert resumed.result(message) == {"ok": True}
        assert path.read_bytes() == original_bytes
        assert resumed.state["lastDevelopmentEvaluation"]["hash"] == digest(path)
        assert len(resumed.state["validations"]) == 1
        assert len(resumed.state["behaviorHistory"]) == 1
        assert resumed.state["teacherUpdates"] == resumed.state["studentUpdates"] == 0
        assert resumed.replay.size == resumed.anchors.size == 0
        for key, net in resumed.models.items():
            for name, value in net.state_dict().items():
                torch.testing.assert_close(value, before[key][name], rtol=0, atol=0)
            assert all(parameter.grad is None for parameter in net.parameters())
        saved = json.loads((tmp_path / "checkpoint.json").read_text())["state"]
        assert len(saved["validations"]) == len(saved["behaviorHistory"]) == 1
    finally:
        resumed.lock.unlink(missing_ok=True)


@pytest.mark.parametrize("change", ["score", "extra", "type"])
def test_resume_rejects_changed_report_without_overwrite(tmp_path, monkeypatch, change):
    message, _ = crash_after_development_report(tmp_path, monkeypatch)
    path = tmp_path / "development-0.json"
    report = json.loads(path.read_text())
    if change == "score":
        report["results"]["teacher-mixed-3"][0] += 1
    elif change == "extra":
        report["unexpected"] = True
    else:
        # Python equality would consider True == 1; canonical JSON must not.
        report["complete"] = 1
    path.write_text(json.dumps(report))
    original_bytes = path.read_bytes()
    resumed = RecoveryLearner(arguments(tmp_path, resume=True))
    try:
        assert resumed.task()["id"] == message["task"]
        with pytest.raises(ValueError, match="Existing development evaluation differs"):
            resumed.result(message)
        assert path.read_bytes() == original_bytes
        assert not resumed.state["validations"]
        assert not resumed.state.get("behaviorHistory")
        assert resumed.state["teacherUpdates"] == resumed.state["studentUpdates"] == 0
        assert all(
            parameter.grad is None
            for net in resumed.models.values()
            for parameter in net.parameters()
        )
    finally:
        resumed.lock.unlink(missing_ok=True)


def test_duplicate_json_keys_cannot_hide_conflicting_report_content(tmp_path):
    path = tmp_path / "development-0.json"
    path.write_text('{"complete":false,"complete":true}')
    original_bytes = path.read_bytes()
    with pytest.raises(ValueError, match="duplicate keys"):
        record_development(path, {"complete": True})
    assert path.read_bytes() == original_bytes


def test_seed_changes_initial_weights_and_mismatched_initial_rejected(tmp_path):
    a = RecoveryLearner(arguments(tmp_path / "a"))
    b = RecoveryLearner(arguments(tmp_path / "b", model_seed=52793))
    try:
        assert not torch.equal(
            a.models["teacher"][0].weight, b.models["teacher"][0].weight
        )
        a.state["warmRounds"] = 4
        a.anchors.frozen = True
        a.save_initial()
        with pytest.raises(ValueError, match="seed mismatch"):
            RecoveryLearner(
                arguments(
                    tmp_path / "c",
                    model_seed=52793,
                    initial=str(a.out / "initial.json"),
                )
            )
    finally:
        a.lock.unlink(missing_ok=True)
        b.lock.unlink(missing_ok=True)


def fixture_reports(root):
    key = "student-mixed-3"
    for seed in [1, 2]:
        for name in RATIOS:
            p = root / f"seed-{seed}-{name}"
            p.mkdir()
            values = [10, 10] * 16 if name != "control" else [-10, -10] * 16
            initial = {
                "results": {key: [0, 0] * 16},
                "behavior": {
                    key: {
                        "rates": {
                            "overcallPartner": 0.1,
                            "missedFinish": 0.1,
                            "firstOut": 0.5,
                        }
                    }
                },
            }
            latest = copy.deepcopy(initial)
            latest["results"][key] = values
            if name == "sixteenth":
                # Better raw score cannot excuse worse team cooperation.
                latest["results"][key] = [20, 20] * 16
                latest["behavior"][key]["rates"]["overcallPartner"] = 0.3
            (p / "development-0.json").write_text(json.dumps(initial))
            f = p / "development-1.json"
            f.write_text(json.dumps(latest))
            weights = p / "weights.pt"
            weights.write_bytes(b"fixture-only")
            (p / "development-report.json").write_text(
                json.dumps(
                    {
                        "complete": True,
                        "rounds": 2048,
                        "deadlineReached": False,
                        "weights": str(weights),
                        "weightsHash": digest(weights),
                        "latestEvaluation": {"path": str(f), "hash": digest(f)},
                    }
                )
            )
            (p / "status.json").write_text(
                json.dumps({"status": "complete", "errors": 0})
            )


def test_selection_requires_both_seeds_and_team_behavior(tmp_path):
    fixture_reports(tmp_path)
    result = select_candidate(tmp_path, [1, 2])
    assert result["chosen"] == "quarter"
    assert not result["comparisons"]["sixteenth"]["eligible"]
    p = tmp_path / "seed-2-quarter/development-1.json"
    latest = json.loads(p.read_text())
    latest["results"]["student-mixed-3"] = [-1, -1] * 16
    p.write_text(json.dumps(latest))
    report_path = p.parent / "development-report.json"
    report = json.loads(report_path.read_text())
    report["latestEvaluation"]["hash"] = digest(p)
    report_path.write_text(json.dumps(report))
    assert select_candidate(tmp_path, [1, 2])["chosen"] is None


def test_selection_rejects_changed_initial_validation(tmp_path):
    fixture_reports(tmp_path)
    p = tmp_path / "seed-1-quarter/development-0.json"
    value = json.loads(p.read_text())
    value["results"]["student-mixed-3"][0] = 1
    p.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="different validation"):
        select_candidate(tmp_path, [1, 2])
