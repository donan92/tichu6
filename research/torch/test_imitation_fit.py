import copy
import hashlib
import itertools
import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import torch

from imitation_fit import FitConfig, fit, group_ranking_loss, load_dataset
from models import FEATURES
from test_counterfactual_fit import make_initial
from train import CALL_SCENARIOS


def make_dataset(path):
    rng = np.random.default_rng(432)
    groups = []
    for round_id in range(40):
        for decision in range(2):
            rows = rng.uniform(-0.5, 0.5, (2 + round_id % 4, FEATURES)).astype(
                np.float32
            )
            groups.append(
                {
                    "roundId": f"round-{round_id}",
                    "scenario": CALL_SCENARIOS[round_id % len(CALL_SCENARIOS)],
                    "seat": round_id % 6,
                    "rows": rows.tolist(),
                    "teacher": (round_id + decision) % len(rows),
                }
            )
    path.write_text("".join(json.dumps(row) + "\n" for row in groups))
    return groups


@pytest.fixture
def config(tmp_path):
    dataset = tmp_path / "groups.jsonl"
    make_dataset(dataset)
    return FitConfig(
        dataset=dataset,
        initial=make_initial(tmp_path / "initial"),
        out=tmp_path / "fit",
        negative="random",
        namespace="unit-imitation-groups",
        deadline=time.time() + 120,
        steps=8,
        batch=16,
        device="cpu",
    )


def test_hard_negative_excludes_teacher_and_padding_and_has_correct_gradients():
    scores = torch.tensor(
        [[0.4, 0.2, 0.8, 1000.0], [0.6, 0.7, -1000.0, 1000.0]], requires_grad=True
    )
    valid = torch.tensor([[True, True, True, False], [True, True, False, False]])
    teacher = torch.tensor([0, 1])
    loss, chosen = group_ranking_loss(
        scores, valid, teacher, [0.0, 0.99], "hard", return_indices=True
    )
    assert chosen.tolist() == [2, 0]
    torch.testing.assert_close(loss, torch.tensor(0.25))
    loss.backward()
    assert scores.grad[0].tolist() == [-0.5, 0, 0.5, 0]
    assert scores.grad[:, 3].tolist() == [0, 0]
    shifted = group_ranking_loss(
        scores.detach() + 9, valid, teacher, [0.0, 0.99], "hard"
    )
    torch.testing.assert_close(loss, shifted)


def test_random_negative_uniform_mapping_excludes_teacher_at_each_position():
    scores = torch.tensor([[1.0, 2.0, 3.0]] * 3)
    valid = torch.ones_like(scores, dtype=torch.bool)
    teacher = torch.tensor([0, 1, 2])
    _, first = group_ranking_loss(
        scores, valid, teacher, [0, 0, 0], "random", return_indices=True
    )
    _, last = group_ranking_loss(
        scores, valid, teacher, [0.9999] * 3, "random", return_indices=True
    )
    assert first.tolist() == [1, 0, 0]
    assert last.tolist() == [2, 2, 1]
    for draws in ([1, 0, 0], [-0.1, 0, 0], [float("nan")] * 3):
        with pytest.raises(ValueError, match="draws"):
            group_ranking_loss(scores, valid, teacher, draws, "random")
    with pytest.raises(ValueError, match="mask"):
        group_ranking_loss(
            scores, torch.tensor([[True, False, True]] * 3), teacher, [0] * 3, "hard"
        )
    with pytest.raises(ValueError, match="teacher"):
        group_ranking_loss(scores, valid, torch.tensor([0, 1, 3]), [0] * 3, "hard")


def test_complete_groups_split_by_source_round_and_invalid_options_rejected(config):
    data = load_dataset(config.dataset, config.namespace)
    train = {data["roundIds"][i] for i in data["train"]}
    heldout = {data["roundIds"][i] for i in data["heldout"]}
    assert train and heldout and not train.intersection(heldout)
    assert len(train | heldout) == 40
    assert set(data["scenarios"]) == set(CALL_SCENARIOS)
    groups = make_dataset(config.dataset)
    invalid = []
    for field, value in (
        ("teacher", True),
        ("teacher", 9),
        ("seat", True),
        ("roundId", False),
        ("scenario", "unknown"),
        ("rows", [[0] * FEATURES]),
    ):
        invalid.append({**groups[0], field: value})
    bad = copy.deepcopy(groups[0])
    bad["rows"][0][0] = float("nan")
    invalid.append(bad)
    bad = copy.deepcopy(groups[0])
    bad["rows"][0].pop()
    invalid.append(bad)
    bad = copy.deepcopy(groups[0])
    bad["rows"][0][0] = 10_001
    invalid.append(bad)
    bad = copy.deepcopy(groups[0])
    bad["rows"][1] = bad["rows"][0]
    invalid.append(bad)
    bad = copy.deepcopy(groups[0])
    bad["rows"] = [[0.0] * FEATURES, [-0.0] * FEATURES]
    invalid.append(bad)
    for row in invalid:
        config.dataset.write_text(json.dumps(row) + "\n")
        with pytest.raises(ValueError):
            load_dataset(config.dataset, config.namespace)
    config.dataset.write_text("".join(json.dumps(groups[0]) + "\n" for _ in range(5)))
    with pytest.raises(ValueError, match="four groups"):
        load_dataset(config.dataset, config.namespace)


def test_matched_arms_have_same_groups_and_draws_but_different_negatives(config):
    random = fit(config)
    hard = fit(replace(config, negative="hard", out=config.out.parent / "hard"))
    assert random["complete"] and hard["complete"]
    assert random["sampleScheduleHash"] == hard["sampleScheduleHash"]
    assert random["actualNegativeScheduleHash"] != hard["actualNegativeScheduleHash"]
    assert random["datasetHash"] == hard["datasetHash"]
    assert random["initialHash"] == hard["initialHash"]
    assert random["splitIndicesHash"] == hard["splitIndicesHash"]
    data = load_dataset(config.dataset, config.namespace)
    rng = np.random.default_rng(config.seed)
    expected = "0" * 64
    for _ in range(config.steps):
        ids = data["train"][rng.integers(len(data["train"]), size=config.batch)]
        assert not set(ids).intersection(data["heldout"])
        draws = rng.random(config.batch)
        expected = hashlib.sha256(
            bytes.fromhex(expected)
            + ids.astype("<i8").tobytes()
            + draws.astype("<f8").tobytes()
        ).hexdigest()
    assert random["sampleScheduleHash"] == expected
    for report in (random, hard):
        for split in ("train", "heldout"):
            assert report["diagnostics"][split]["groups"] == len(data[split])
            assert 0 <= report["diagnostics"][split]["top1TeacherAgreement"] <= 1
            assert sum(report["splitScenarios"][split].values()) == len(data[split])
        assert report["anchors"]["pairs"] == 16
    a, b = [
        torch.load(r["weights"], weights_only=True)["student"] for r in (random, hard)
    ]
    assert any(not torch.equal(a[key], b[key]) for key in a)


@pytest.mark.parametrize("negative", ["random", "hard", "mean"])
def test_resume_restores_exact_weights_optimizer_rng_and_both_schedules(
    config, negative
):
    config = replace(config, negative=negative)
    full = fit(replace(config, out=config.out.parent / "full"))
    paused = fit(config, stop_after=3)
    assert paused["status"] == "paused" and paused["steps"] == 3
    resumed = fit(replace(config, resume=True))
    for field in (
        "sampleScheduleHash",
        "actualNegativeScheduleHash",
        "diagnostics",
        "anchors",
    ):
        assert resumed[field] == full[field]
    saved = [
        torch.load(
            json.loads((Path(r["weights"]).parent / "checkpoint.json").read_text())[
                "path"
            ],
            weights_only=True,
        )
        for r in (full, resumed)
    ]
    for field in ("student",):
        assert all(
            torch.equal(saved[0][field][k], saved[1][field][k]) for k in saved[0][field]
        )
    for key in saved[0]["optimizer"]["state"]:
        for field in saved[0]["optimizer"]["state"][key]:
            assert torch.equal(
                saved[0]["optimizer"]["state"][key][field],
                saved[1]["optimizer"]["state"][key][field],
            )
    pointer = config.out / "checkpoint.json"
    before = pointer.read_bytes()
    weights_before = Path(resumed["weights"]).read_bytes()
    assert fit(replace(config, resume=True)) == resumed
    assert pointer.read_bytes() == before
    assert Path(resumed["weights"]).read_bytes() == weights_before


def test_resume_rejects_changed_contract_corruption_and_missing_initial_hash(config):
    fit(config, stop_after=2)
    for changed in (
        replace(config, negative="hard", resume=True),
        replace(config, namespace="different", resume=True),
        replace(config, seed=42, resume=True),
    ):
        with pytest.raises(ValueError, match="contract/checksum"):
            fit(changed)
    with pytest.raises(ValueError, match="explicit resume"):
        fit(config)
    pointer = json.loads((config.out / "checkpoint.json").read_text())
    with Path(pointer["path"]).open("ab") as stream:
        stream.write(b"corrupt")
    with pytest.raises(ValueError, match="contract/checksum"):
        fit(replace(config, resume=True))
    initial = json.loads(config.initial.read_text())
    with Path(initial["anchors"]).open("ab") as stream:
        stream.write(b"corrupt")
    with pytest.raises(ValueError, match="Initial artifact"):
        fit(replace(config, out=config.out.parent / "new"))


def test_deadline_lock_and_complete_report_are_enforced(config):
    report = fit(replace(config, deadline=time.time() - 1))
    assert report["steps"] == 0 and report["status"] == "deadline_reached"
    initial = json.loads(config.initial.read_text())
    before = torch.load(initial["weights"], weights_only=True)["models"]["student"]
    after = torch.load(report["weights"], weights_only=True)["student"]
    assert all(torch.equal(before[key], after[key]) for key in before)
    (config.out / "fit.lock").write_text("123")
    with pytest.raises(FileExistsError):
        fit(replace(config, resume=True))
    assert (config.out / "fit.lock").read_text() == "123"
    complete = replace(config, out=config.out.parent / "complete")
    fit(complete)
    report_path = complete.out / "report.json"
    report_path.write_text(report_path.read_text() + " ")
    with pytest.raises(ValueError, match="report checksum"):
        fit(replace(complete, resume=True))


def test_config_bounds_rejected_before_output(config):
    for changed in (
        replace(config, negative="unknown"),
        replace(config, batch=257),
        replace(config, seed=True),
    ):
        with pytest.raises(ValueError):
            fit(changed)
    assert not config.out.exists()


def test_mean_is_exact_state_normalized_random_expectation_and_gradient():
    # Ragged counts 2/4/3, different teacher positions and huge padded logits.
    # Unequal state sizes catch accidental global negative-row normalization.
    scores = torch.tensor(
        [
            [0.0, 0.2, float("inf"), -1000.0],
            [0.0, 0.43, 0.5, -0.1],
            [-0.2, 0.1, 0.3, float("inf")],
        ],
        requires_grad=True,
    )
    valid = torch.tensor(
        [[True, True, False, False], [True] * 4, [True, True, True, False]]
    )
    teacher = torch.tensor([1, 2, 0])
    mean, selected = group_ranking_loss(
        scores, valid, teacher, [0.1, 0.2, 0.3], "mean", return_indices=True
    )
    assert selected.tolist() == [-1, -1, -1]
    alternatives = [1, 3, 2]
    random_losses = [
        group_ranking_loss(
            scores,
            valid,
            teacher,
            [(index + 0.5) / count for index, count in zip(indices, alternatives)],
            "random",
        )
        for indices in itertools.product(*(range(n) for n in alternatives))
    ]
    expected = torch.stack(random_losses).mean()
    torch.testing.assert_close(mean, expected)
    torch.testing.assert_close(mean, torch.tensor(0.17))
    gm = torch.autograd.grad(mean, scores, retain_graph=True)[0]
    gr = torch.autograd.grad(expected, scores)[0]
    torch.testing.assert_close(gm, gr)
    assert torch.isfinite(gm).all()
    assert torch.equal(gm[~valid], torch.zeros_like(gm[~valid]))


def test_mean_keeps_common_draws_and_hashes_all_negative_sentinel(config):
    control = fit(config)
    mean_config = replace(config, negative="mean", out=config.out.parent / "mean")
    mean = fit(mean_config)
    assert mean["sampleScheduleHash"] == control["sampleScheduleHash"]
    assert mean["splitIndicesHash"] == control["splitIndicesHash"]
    assert mean["actualNegativeScheduleHash"] != control["actualNegativeScheduleHash"]
    assert "-1 per-group sentinel" in mean["negativeScheduleMeaning"]
    data = load_dataset(config.dataset, config.namespace)
    rng = np.random.default_rng(config.seed)
    expected = "0" * 64
    for _ in range(config.steps):
        ids = data["train"][rng.integers(len(data["train"]), size=config.batch)]
        rng.random(config.batch)
        expected = hashlib.sha256(
            bytes.fromhex(expected)
            + ids.astype("<i8").tobytes()
            + np.full(config.batch, -1, dtype="<i8").tobytes()
        ).hexdigest()
    assert mean["actualNegativeScheduleHash"] == expected
    with pytest.raises(ValueError, match="contract/checksum"):
        fit(replace(mean_config, negative="random", resume=True))
