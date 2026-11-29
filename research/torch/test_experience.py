import argparse
import base64
import copy
import json
import time
from pathlib import Path

import numpy as np
import pytest
import torch

from experience import GROUPS, Anchors, DiverseReplay, ranking_loss
from models import FEATURES
from telemetry import Timings
from train import CALL_SCENARIOS, Learner, scenario_reports


def rows(n, value=0):
    return np.full((n, FEATURES), value, dtype=np.float32)


def args(tmp_path, profile="combined", resume=False):
    return argparse.Namespace(
        out=str(tmp_path),
        device="cpu",
        deadline=time.time() + 3600,
        smoke=True,
        actors=1,
        resume=resume,
        profile=profile,
        initial=None,
        call_scenarios=False,
        namespace="unit-test-only",
        warm_rounds=4,
        train_rounds=4,
        validation_pairs=2,
        final_pairs=2,
        validation_seconds=7200,
        batch=32,
        inference_batch_ms=1,
        template="unused",
        node="node",
    )


def test_diverse_replay_bounds_balance_and_old_experience(tmp_path):
    replay = DiverseReplay(512)
    rng = np.random.default_rng(8)
    for j, group in enumerate(GROUPS):
        # Highly imbalanced source volumes must not dominate sampled batches.
        for i in range(10 if j == 0 else 2):
            replay.add(rows(64, j), np.full(64, i), group, rng)
    x, _ = replay.sample(rng, 400)
    assert [int((x[:, 0] == j).sum()) for j in range(4)] == [100] * 4
    assert replay.size == 512
    recent, old = replay.buckets["self"]
    assert np.all(recent.targets == 9)
    assert np.any(old.targets < 8)
    path = tmp_path / "replay.npz"
    np.savez(path, **replay.pack())
    restored = DiverseReplay(512)
    with np.load(path, allow_pickle=False) as data:
        restored.restore(data)
    a = replay.sample(np.random.default_rng(99), 128)
    b = restored.sample(np.random.default_rng(99), 128)
    for left, right in zip(a, b):
        np.testing.assert_array_equal(left, right)
    with pytest.raises(ValueError):
        replay.add(rows(1), [0], "evaluation", rng)


def test_anchors_are_bounded_frozen_and_restorable():
    a = Anchors(4)
    a.add(
        np.arange(12 * FEATURES, dtype=np.float32).reshape(12, FEATURES),
        [0.1, -0.1] * 6,
        np.random.default_rng(1),
    )
    assert a.size == 4 and a.seen == 6
    a.frozen = True
    with pytest.raises(ValueError):
        a.add(rows(2), [0.1, -0.1], np.random.default_rng())
    b = Anchors(4)
    b.restore(a.pack())
    assert b.frozen and b.seen == 6
    np.testing.assert_array_equal(a.chosen[:4], b.chosen[:4])
    bad = a.pack()
    bad["anchorOther"] = rows(3)
    with pytest.raises(ValueError):
        b.restore(bad)


def test_anchor_gradient_preserves_order_not_absolute_q_value():
    network = torch.nn.Linear(FEATURES, 1)
    torch.nn.init.zeros_(network.weight)
    torch.nn.init.zeros_(network.bias)
    chosen, other = torch.ones(4, FEATURES), torch.zeros(4, FEATURES)
    opt = torch.optim.SGD(network.parameters(), lr=0.001)
    before = ranking_loss(network, chosen, other).item()
    ranking_loss(network, chosen, other).backward()
    assert network.bias.grad.item() == pytest.approx(0)
    opt.step()
    assert ranking_loss(network, chosen, other).item() < before


def test_timing_rejects_bad_samples_and_scopes_phases():
    t = Timings()
    t.add("train.update", 0.1)
    t.add("train.update", 0.3)
    t.add("validation.inference", 0.8)
    assert t.report()["train.update"]["meanMs"] == 200
    with pytest.raises(ValueError):
        t.add("x", float("nan"))


def test_checkpoint_restores_anchors_replay_rng_optimizer_and_config(tmp_path):
    learner = Learner(args(tmp_path))
    try:
        learner.state["stage"] = "train"
        learner.replay = DiverseReplay(1024)
        learner.anchors.add(rows(4), [0.1, -0.1] * 2, learner.anchor_rng)
        learner.anchors.frozen = True
        for group in GROUPS:
            learner.replay.add(rows(32, 0.2), [0.1] * 32, group, learner.rng)
        learner.update()
        learner.save()
        expected = copy.deepcopy(learner.models["teacher"].state_dict())
        expected_rows = learner.replay.sample(learner.rng, 16)[0]
    finally:
        learner.lock.unlink(missing_ok=True)
    restored = Learner(args(tmp_path, resume=True))
    try:
        assert restored.state["teacherUpdates"] == 4
        assert restored.anchors.frozen and restored.anchors.size == 2
        assert restored.optimizers["teacher"].state
        for key, value in restored.models["teacher"].state_dict().items():
            torch.testing.assert_close(value, expected[key], rtol=0, atol=0)
        np.testing.assert_array_equal(
            restored.replay.sample(restored.rng, 16)[0], expected_rows
        )
    finally:
        restored.lock.unlink(missing_ok=True)
    with pytest.raises(ValueError, match="settings changed"):
        Learner(args(tmp_path, profile="control", resume=True))
    checkpoint = json.loads((tmp_path / "checkpoint.json").read_text())
    Path(checkpoint["replay"]).write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        Learner(args(tmp_path, resume=True))


def test_evaluation_never_enters_replay_or_updates_weights(tmp_path):
    learner = Learner(args(tmp_path))
    try:
        learner.state["stage"] = "validation"
        learner.state["evaluation"] = {
            "results": {"test": [None] * 4},
            "agreement": {},
            "completed": 0,
            "total": 4,
            "final": False,
            "scenarios": {"test": [None] * 4},
            "callOutcomes": {},
        }
        learner.pending[1] = {
            "kind": "evaluation",
            "modelTeam": 0,
            "condition": "test",
            "index": 0,
        }
        before = learner.models["teacher"][0].weight.detach().clone()
        learner.result(
            {
                "task": 1,
                "delta": [100, 0],
                "rows": base64.b64encode(rows(2).tobytes()).decode(),
                "targets": [0.1, -0.1],
            }
        )
        assert (
            learner.replay.size
            == learner.anchors.size
            == learner.state["teacherUpdates"]
            == 0
        )
        torch.testing.assert_close(
            before, learner.models["teacher"][0].weight, rtol=0, atol=0
        )
    finally:
        learner.lock.unlink(missing_ok=True)


def test_schedule_covers_sides_opponents_mixed_partners_and_exact_limit(tmp_path):
    learner = Learner(args(tmp_path))
    try:
        learner.state["stage"] = "train"
        learner.state["experiment"]["trainLimit"] = 96
        tasks = []
        for i in range(96):
            t = learner.task()
            tasks.append(t)
            learner.pending.pop(t["id"])
            learner.state["trainingRounds"] += 1
        assert len({t["seed"] for t in tasks}) == 96
        assert sum(t["modelTeam"] is None for t in tasks) == 24
        for opponent in GROUPS[1:]:
            group = [
                t
                for t in tasks
                if t["modelTeam"] is not None and t["opponent"] == opponent
            ]
            assert len(group) == 24
            assert {t["modelTeam"] for t in group} == {0, 1}
            assert {t["modelSeats"] for t in group} == {1, 2, 3}
        assert learner.training_limit_reached()
    finally:
        learner.lock.unlink(missing_ok=True)


def test_call_schedule_covers_each_scenario_with_each_opponent_and_side(tmp_path):
    config = args(tmp_path)
    config.call_scenarios = True
    learner = Learner(config)
    try:
        learner.state["stage"] = "train"
        learner.state["experiment"]["trainLimit"] = 168
        groups = {}
        for _ in range(168):
            task = learner.task()
            name = CALL_SCENARIOS[task["seed"] % 7]
            assert task["callScenarios"]
            groups.setdefault(name, set()).add((task["opponent"], task["modelTeam"]))
            learner.pending.pop(task["id"])
            learner.state["trainingRounds"] += 1
        assert len(groups) == 7
        assert all(len(group) == 7 for group in groups.values())
        assert groups["self-small"] == groups["partner-large"]
    finally:
        learner.lock.unlink(missing_ok=True)


def test_call_reports_keep_mirrors_and_do_not_learn_evaluation_rows(tmp_path):
    report = scenario_reports(
        {"teacher": [100, 200, -50, -50, 0, 0]},
        {"teacher": ["self-small"] * 2 + ["partner-large"] * 2 + ["self-small"] * 2},
    )["teacher"]
    assert report["self-small"]["pairs"] == 2
    assert report["self-small"]["mean"] == 75
    assert report["partner-large"]["mean"] == -50
    with pytest.raises(ValueError, match="mirrored pair"):
        scenario_reports({"x": [1, 2]}, {"x": ["self-small", "self-large"]})
    config = args(tmp_path)
    config.call_scenarios = True
    learner = Learner(config)
    try:
        learner.state["stage"] = "validation"
        learner.state["evaluation"] = {
            "results": {"test": [None] * 4},
            "scenarios": {"test": [None] * 4},
            "agreement": {},
            "callOutcomes": {},
            "completed": 0,
            "total": 4,
            "final": False,
        }
        learner.pending[1] = {
            "kind": "evaluation",
            "modelTeam": 1,
            "condition": "test",
            "index": 0,
            "seed": 4,
            "callScenarios": True,
        }
        learner.result(
            {
                "task": 1,
                "delta": [0, 200],
                "rows": None,
                "callScenario": "partner-large",
                "callCoverage": {"partner": 3},
                "callOutcomes": [{"seat": 5, "points": 200, "success": True}],
            }
        )
        evaluation = learner.state["evaluation"]
        assert evaluation["scenarios"]["test"][0] == "partner-large"
        assert evaluation["results"]["test"][0] == 200
        assert evaluation["callOutcomes"]["test"]["ownTeam-200"] == {
            "calls": 1,
            "successes": 1,
        }
        assert learner.state["callCoverage"]["evaluation"]["partner"] == 3
        assert (
            learner.replay.size
            == learner.anchors.size
            == learner.state["teacherUpdates"]
            == 0
        )
    finally:
        learner.lock.unlink(missing_ok=True)


def test_profile_arms_start_from_identical_models_optimizers_and_anchors(tmp_path):
    origin = tmp_path / "origin"
    first = Learner(args(origin, profile="control"))
    try:
        first.state["warmRounds"] = 4
        first.anchors.add(rows(4, 0.2), [0.1, -0.1] * 2, first.anchor_rng)
        first.replay.add(rows(32, 0.2), [0.1] * 32)
        first.update()
        first.anchors.frozen = True
        first.save_initial()
        expected = copy.deepcopy(first.models["teacher"].state_dict())
    finally:
        first.lock.unlink(missing_ok=True)
    a = args(tmp_path / "new-arm")
    a.initial = str(origin / "initial.json")
    second = Learner(a)
    try:
        assert second.start_from_initial and second.state["trainingRounds"] == 0
        assert second.state["validations"] == [] and second.state["best"] == {}
        assert second.state["teacherUpdates"] == 4
        assert second.replay.size == 0 and second.anchors.frozen
        for key, value in second.models["teacher"].state_dict().items():
            torch.testing.assert_close(value, expected[key], rtol=0, atol=0)
    finally:
        second.lock.unlink(missing_ok=True)
    mismatch = args(tmp_path / "mismatched-curriculum")
    mismatch.initial = str(origin / "initial.json")
    mismatch.call_scenarios = True
    with pytest.raises(ValueError, match="curriculum mismatch"):
        Learner(mismatch)
