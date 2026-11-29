import json
import time
from dataclasses import replace
from pathlib import Path

import pytest
import torch

from bomb_model import load_bomb_student
from counterfactual_study import SOURCE_FILES
from imitation_fit import load_dataset
from structure_calibrate import Config, calibrate, tensor_state_hash
from structure_calibration_study import calibrated_initial, verify_matched_calibrations
from structure_model import load_structure_student
from test_counterfactual_fit import make_initial
from test_imitation_fit import make_dataset
from train import digest


@pytest.fixture
def calibrated_config(tmp_path):
    warm_path = make_initial(tmp_path / "warm")
    warm = json.loads(warm_path.read_text())
    warm.update(
        modelSeed=84211,
        warmRounds=1000,
        sourceHashes={
            p: digest(p) for p in (*SOURCE_FILES[:8], "research/torch/models.py")
        },
    )
    warm_path.write_text(json.dumps(warm))
    original = tmp_path / "structure.jsonl"
    groups = make_dataset(original)
    for group in groups:
        for i, row in enumerate(group["rows"]):
            row.append(float(i != group["teacher"]))
    original.write_text("".join(json.dumps(g) + "\n" for g in groups))
    prior = tmp_path / "prior"
    fit = calibrate(
        Config(
            original,
            warm_path,
            prior / "seed-84211-structure-feature",
            "prior-fit",
            time.time() + 120,
        )
    )
    out = tmp_path / "next"
    out.mkdir()
    initial = calibrated_initial(prior, 84211, out)
    dataset = out / "bombs.jsonl"
    for group in groups:
        group["teacher"] = len(group["rows"]) - 1
        for i, row in enumerate(group["rows"]):
            row.append(float(i == group["teacher"]))
    dataset.write_text("".join(json.dumps(g) + "\n" for g in groups))
    return Config(
        dataset,
        Path(initial["path"]),
        out / "fit",
        "bomb-fit",
        time.time() + 120,
        mode="bomb-feature",
    ), fit


def test_bomb_scalar_preserves_entire_calibrated_base_and_control(calibrated_config):
    config, previous = calibrated_config
    before = load_structure_student(previous["weights"], "structure-feature")
    assert before.residual_weight != 0
    candidate = calibrate(config)
    control = calibrate(
        replace(config, mode="bomb-control", out=config.out.parent / "control")
    )
    verify_matched_calibrations(
        [control, candidate],
        {"bomb-control": "bomb-control", "bomb-feature": "bomb-feature"},
    )
    assert candidate["reserveWeight"] > 0
    assert control["reserveWeight"] == 0
    assert candidate["baseWeightsHash"] == tensor_state_hash(before.state_dict())
    assert candidate["coefficientHash"] == control["coefficientHash"]
    rows = torch.tensor(json.loads(config.dataset.read_text().splitlines()[0])["rows"])
    for report in (candidate, control):
        loaded = load_bomb_student(report["weights"], report["featureMode"])
        assert tensor_state_hash(loaded.base.state_dict()) == tensor_state_hash(
            before.state_dict()
        )
        if report is control:
            assert torch.equal(loaded(rows), before(rows[:, :222]))
    assert calibrate(replace(config, resume=True)) == candidate


def test_bomb_selection_excludes_heldout_and_rejects_invalid_binary(calibrated_config):
    config, _ = calibrated_config
    first = calibrate(config)
    data = load_dataset(config.dataset, config.namespace, config.mode)
    groups = [json.loads(line) for line in config.dataset.read_text().splitlines()]
    for index in data["heldout"]:
        group = groups[index]
        group["teacher"] = (group["teacher"] + 1) % len(group["rows"])
        for row in group["rows"]:
            row[-1] = 1 - row[-1]
            row[0] += 1
    dataset = config.out.parent / "changed-heldout.jsonl"
    dataset.write_text("".join(json.dumps(g) + "\n" for g in groups))
    second = calibrate(
        replace(config, dataset=dataset, out=config.out.parent / "heldout-fit")
    )
    assert first["solver"] == second["solver"]
    assert first["coefficientHash"] == second["coefficientHash"]
    groups[0]["rows"][0][-1] = 0.999999999
    dataset.write_text("".join(json.dumps(g) + "\n" for g in groups))
    with pytest.raises(ValueError, match="binary"):
        load_dataset(dataset, config.namespace, config.mode)


def test_calibrated_initial_binds_completion_and_ancestor(calibrated_config):
    config, fit = calibrated_config
    initial = json.loads(config.initial.read_text())
    root = Path(initial["calibrationReport"]).parent.parent
    original = config.initial.read_bytes()
    assert calibrated_initial(root, 84211, config.initial.parent)["hash"] == digest(
        config.initial
    )
    assert original == config.initial.read_bytes()
    with pytest.raises(ValueError, match="seed"):
        from structure_calibration_study import verify_initial

        verify_initial(Path(initial["warmInitial"]), 52793)
    with Path(fit["weights"]).open("ab") as stream:
        stream.write(b"corrupt")
    with pytest.raises(ValueError, match="intact completed"):
        calibrated_initial(root, 84211, config.initial.parent)


def test_bomb_calibration_rechecks_upstream_after_wrapper_and_on_resume(
    calibrated_config,
):
    config, _ = calibrated_config
    calibrated = calibrate(config)
    initial = json.loads(config.initial.read_text())
    upstream = Path(initial["calibrationReport"])
    upstream.write_text(upstream.read_text() + "\n")
    for attempt in (
        replace(config, resume=True),
        replace(config, out=config.out.parent / "another-fit"),
    ):
        with pytest.raises(ValueError, match="ancestor checksum"):
            calibrate(attempt)
    assert digest(calibrated["weights"]) == calibrated["weightsHash"]


def test_upstream_mutation_before_publication_prevents_bomb_export(
    calibrated_config, monkeypatch
):
    import structure_calibrate as module

    config, _ = calibrated_config
    initial = json.loads(config.initial.read_text())
    marker = Path(initial["calibrationReport"]).with_name("completion.json")
    original = module._save_torch

    def save_and_mutate(path, weights):
        original(path, weights)
        marker.write_text(marker.read_text() + "\n")

    monkeypatch.setattr(module, "_save_torch", save_and_mutate)
    with pytest.raises(ValueError, match="ancestor checksum"):
        calibrate(config)
    assert (config.out / "weights.partial.pt").exists()
    assert not (config.out / "weights.pt").exists()
    assert not (config.out / "completion.json").exists()
