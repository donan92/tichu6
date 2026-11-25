import base64
import copy
import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import torch

from imitation_fit import FitConfig, fit, load_dataset
from models import FEATURES, model
from structure_model import (
    STRUCTURE_FEATURES,
    StructureStudent,
    decode_structure_rows,
    load_structure_student,
    warm_student,
)
from test_counterfactual_fit import make_initial
from test_imitation_fit import make_dataset


@pytest.fixture
def config(tmp_path):
    base = tmp_path / "base.jsonl"
    groups = make_dataset(base)
    for group in groups:
        for index, row in enumerate(group["rows"]):
            row.append(float(index != group["teacher"]))
    dataset = tmp_path / "structure.jsonl"
    dataset.write_text("".join(json.dumps(group) + "\n" for group in groups))
    return FitConfig(
        dataset=dataset,
        initial=make_initial(tmp_path / "initial"),
        out=tmp_path / "fit",
        negative="random",
        feature_mode="structure-feature",
        namespace="unit-structure-groups",
        deadline=time.time() + 120,
        steps=8,
        batch=16,
        device="cpu",
    )


def initial_payload(config):
    initial = json.loads(config.initial.read_text())
    return torch.load(initial["weights"], weights_only=True)


def checkpoint_payload(report):
    pointer = json.loads(
        (Path(report["weights"]).parent / "checkpoint.json").read_text()
    )
    return torch.load(pointer["path"], weights_only=True)


def assert_equal_tree(left, right):
    if torch.is_tensor(left):
        assert torch.equal(left, right)
    elif isinstance(left, dict):
        assert left.keys() == right.keys()
        for key in left:
            assert_equal_tree(left[key], right[key])
    elif isinstance(left, (list, tuple)):
        assert len(left) == len(right)
        for a, b in zip(left, right):
            assert_equal_tree(a, b)
    else:
        assert left == right


def test_zero_head_preserves_predictions_and_original_adam_exactly(config):
    saved = initial_payload(config)
    reference = model(False)
    reference.load_state_dict(saved["models"]["student"])
    rows = torch.randn(17, STRUCTURE_FEATURES)
    rows[:, -1] = torch.linspace(0, 1, len(rows))
    expected = reference(rows[:, :FEATURES])
    for mode in ("structure-control", "structure-feature"):
        network, optimizer = warm_student(saved, mode, "cpu")
        assert torch.equal(network(rows), expected)
        assert torch.equal(network(rows[:, :FEATURES]), expected)
        assert network.residual_weight.item() == 0
        state = optimizer.state_dict()
        original = saved["optimizers"]["student"]
        assert_equal_tree(state["param_groups"][0], original["param_groups"][0])
        for key, value in original["state"].items():
            assert_equal_tree(state["state"][key], value)
        assert len(state["param_groups"]) == 2
        extra_id = state["param_groups"][1]["params"][0]
        assert extra_id not in original["state"]
        assert all(value.item() == 0 for value in state["state"][extra_id].values())
        assert {
            key: value
            for key, value in state["param_groups"][1].items()
            if key != "params"
        } == {
            key: value
            for key, value in state["param_groups"][0].items()
            if key != "params"
        }


def test_structure_control_matches_base_fit_and_candidate_can_learn(config):
    base = fit(
        replace(
            config,
            dataset=config.dataset.parent / "base.jsonl",
            feature_mode="base",
            out=config.out.parent / "base-fit",
        )
    )
    control = fit(
        replace(
            config, feature_mode="structure-control", out=config.out.parent / "control"
        )
    )
    candidate = fit(config)
    assert base["complete"] and control["complete"] and candidate["complete"]
    assert base["sampleScheduleHash"] == control["sampleScheduleHash"]
    assert candidate["sampleScheduleHash"] == control["sampleScheduleHash"]
    assert candidate["datasetHash"] == control["datasetHash"]
    assert candidate["splitIndicesHash"] == control["splitIndicesHash"]
    assert control["residualWeight"] == 0
    assert candidate["residualWeight"] < 0
    base_saved, control_saved = checkpoint_payload(base), checkpoint_payload(control)
    assert_equal_tree(
        base_saved["student"],
        {
            key.removeprefix("base."): value
            for key, value in control_saved["student"].items()
            if key.startswith("base.")
        },
    )
    for key, value in base_saved["optimizer"]["state"].items():
        assert_equal_tree(control_saved["optimizer"]["state"][key], value)
    assert base["diagnostics"] == control["diagnostics"]
    assert "base-only compatibility" in candidate["anchors"]["scope"]
    assert "not full-feature" in candidate["anchors"]["scope"]


@pytest.mark.parametrize("mode", ["structure-control", "structure-feature"])
def test_structure_resume_restores_head_base_adam_rng_and_schedules(config, mode):
    config = replace(config, feature_mode=mode)
    full = fit(replace(config, out=config.out.parent / "full"))
    paused = fit(config, stop_after=3)
    assert paused["steps"] == 3 and paused["status"] == "paused"
    resumed = fit(replace(config, resume=True))
    assert_equal_tree(checkpoint_payload(full), checkpoint_payload(resumed))
    for field in (
        "sampleScheduleHash",
        "actualNegativeScheduleHash",
        "diagnostics",
        "anchors",
        "residualWeight",
    ):
        assert resumed[field] == full[field]
    before = (config.out / "checkpoint.json").read_bytes()
    assert fit(replace(config, resume=True)) == resumed
    assert before == (config.out / "checkpoint.json").read_bytes()
    other = "structure-control" if mode == "structure-feature" else "structure-feature"
    with pytest.raises(ValueError, match="contract/checksum"):
        fit(replace(config, feature_mode=other, resume=True))


def test_structure_data_rejects_wrong_shape_cost_and_base_aliases(config):
    original = [json.loads(line) for line in config.dataset.read_text().splitlines()]
    data = load_dataset(config.dataset, config.namespace, config.feature_mode)
    assert data["rows"][0].shape[1] == STRUCTURE_FEATURES
    with pytest.raises(ValueError, match="options"):
        load_dataset(config.dataset, config.namespace)
    for invalid_phi in (-0.1, 1.1, 1 + 1e-9, float("nan"), float("inf")):
        changed = copy.deepcopy(original)
        changed[0]["rows"][0][-1] = invalid_phi
        config.dataset.write_text("".join(json.dumps(row) + "\n" for row in changed))
        with pytest.raises(ValueError):
            load_dataset(config.dataset, config.namespace, config.feature_mode)
    for inconsistent in (False, True):
        changed = copy.deepcopy(original)
        changed[0]["rows"][1] = changed[0]["rows"][0].copy()
        if inconsistent:
            changed[0]["rows"][1][-1] = 1 - changed[0]["rows"][0][-1]
        config.dataset.write_text("".join(json.dumps(row) + "\n" for row in changed))
        with pytest.raises(
            ValueError, match="Inconsistent" if inconsistent else "Duplicate"
        ):
            load_dataset(config.dataset, config.namespace, config.feature_mode)
    with pytest.raises(ValueError, match="feature mode"):
        load_dataset(config.dataset, config.namespace, "unknown")


def test_export_loader_binds_mode_and_warm_loading_is_zero_head(config):
    initial = json.loads(config.initial.read_text())
    rows = torch.zeros(4, STRUCTURE_FEATURES)
    rows[:, -1] = torch.linspace(0, 1, 4)
    old = load_structure_student(initial["weights"], "base")
    warm = load_structure_student(initial["weights"], "structure-feature")
    assert torch.equal(old(rows[:, :FEATURES]), warm(rows))
    report = fit(config)
    network = load_structure_student(report["weights"], "structure-feature")
    direct = StructureStudent("structure-feature")
    direct.load_state_dict(checkpoint_payload(report)["student"])
    assert torch.equal(network(rows), direct(rows))
    assert all(not p.requires_grad for p in network.parameters())
    for invalid in ("base", "structure-control"):
        with pytest.raises(ValueError, match="feature mode"):
            load_structure_student(report["weights"], invalid)
    artifact = torch.load(report["weights"], weights_only=True)
    del artifact["featureMode"]
    path = config.out.parent / "undeclared.pt"
    torch.save(artifact, path)
    with pytest.raises(ValueError, match="declare"):
        load_structure_student(path, "structure-feature")
    artifact["featureMode"] = "structure-feature"
    artifact["student"]["residual_weight"] = torch.tensor(float("nan"))
    torch.save(artifact, path)
    with pytest.raises(ValueError, match="Nonfinite"):
        load_structure_student(path, "structure-feature")


def test_structure_rpc_decoder_validates_shape_values_and_bounds():
    rows = np.zeros((3, STRUCTURE_FEATURES), dtype="<f4")
    rows[:, -1] = (0, 0.5, 1)
    encoded = base64.b64encode(rows.tobytes()).decode()
    np.testing.assert_array_equal(decode_structure_rows(encoded), rows)
    with pytest.raises(ValueError):
        decode_structure_rows(encoded, maximum=2)
    for invalid in ("", "%%", base64.b64encode(bytes(221 * 4)).decode()):
        with pytest.raises(ValueError):
            decode_structure_rows(invalid)
    for column, value in ((-1, -0.01), (-1, 1.01), (0, 10001), (0, float("nan"))):
        changed = rows.copy()
        changed[0, column] = value
        with pytest.raises(ValueError):
            decode_structure_rows(base64.b64encode(changed.tobytes()).decode())


def test_unknown_feature_mode_stops_before_output(config):
    with pytest.raises(ValueError, match="feature mode"):
        fit(replace(config, feature_mode="unknown"))
    assert not config.out.exists()
