import json
import os
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import torch

from bomb_model import load_bomb_student
from counterfactual_fit import FitConfig, fit, load_dataset
from incumbent_fit_support import (
    ANCHOR_ORDER_TOLERANCE,
    frozen_heads_hash,
    load_anchors,
    load_incumbent,
    prepare_initial,
    state_hash,
    validate_rows,
    verify_incumbent,
)
from structure_calibrate import calibrate, tensor_state_hash
from test_bomb_calibration import calibrated_config  # noqa: F401
from test_counterfactual_fit import make_dataset
from train import digest


def make_anchors(path, initial, count=32):
    network = load_bomb_student(initial["weights"], "bomb-feature")
    rng = np.random.default_rng(92)
    rows = rng.uniform(-0.5, 0.5, (count, 2, 223)).astype(np.float32)
    rows[:, :, 221] = rng.integers(0, 19, (count, 2)) / 18
    rows[:, :, 222] = rng.integers(0, 2, (count, 2))
    with torch.inference_mode():
        values = network(torch.from_numpy(rows.reshape(-1, 223))).reshape(-1, 2)
    order = values.argmax(dim=1).numpy()
    namespace = "unit-incumbent:anchor-train"
    metadata = {
        "schema": 1,
        "kind": "frozen-incumbent-anchors",
        "featureMode": "bomb-feature",
        "namespace": namespace,
        "policyWeightsHash": initial["weightsHash"],
        "sourceStatesHash": "a" * 64,
        "sourceHashes": {str(Path(__file__).resolve()): digest(__file__)},
        "pairs": count,
        "partition": "train",
    }
    arrays = {
        "chosen": rows[np.arange(count), order],
        "other": rows[np.arange(count), 1 - order],
        "roundIds": np.asarray([f"{namespace}:{i // 4}" for i in range(count)]),
        "scenarios": np.asarray(["none"] * count),
        "seats": np.arange(count, dtype=np.int64) % 6,
        "metadata": np.asarray(json.dumps(metadata)),
    }
    np.savez(path, **arrays)
    return arrays


@pytest.fixture
def incumbent_config(calibrated_config):  # noqa: F811
    previous_config, _ = calibrated_config
    completed = calibrate(previous_config)
    root = previous_config.out.parent / "incumbent"
    initial_path = root / "initial.json"
    prepare_initial(Path(completed["weights"]).with_name("report.json"), initial_path)
    initial = json.loads(initial_path.read_text())
    anchors = root / "anchors.npz"
    make_anchors(anchors, initial)
    dataset = root / "pairs.jsonl"
    rows = make_dataset(dataset)
    for i, row in enumerate(rows):
        row["rowA"].extend([(i % 19) / 18, i % 2])
        row["rowB"].extend([((i + 7) % 19) / 18, (i + 1) % 2])
    dataset.write_text("".join(json.dumps(row) + "\n" for row in rows))
    return FitConfig(
        dataset=dataset,
        initial=initial_path,
        out=root / "fit",
        objective="relative",
        namespace="unit-incumbent:fit",
        deadline=time.time() + 120,
        steps=8,
        batch=16,
        device="cpu",
        feature_mode="bomb-feature",
        anchors_path=anchors,
    )


def test_initializer_preserves_full_scores_and_original_mlp_adam(incumbent_config):
    config = incumbent_config
    initial = json.loads(config.initial.read_text())
    original = config.initial.read_bytes()
    assert prepare_initial(initial["bombReport"], config.initial)["hash"] == digest(
        config.initial
    )
    assert config.initial.read_bytes() == original
    reference = load_bomb_student(initial["weights"], "bomb-feature")
    network, optimizer, info = load_incumbent(initial, "cpu")
    values = torch.from_numpy(
        load_dataset(config.dataset, config.namespace, feature_mode="bomb-feature")[
            "features"
        ][0]
    )
    assert torch.equal(network(values), reference(values))
    assert network.base.residual_weight != 0 and network.reserve_weight != 0
    assert all(p.requires_grad for p in network.base.base.parameters())
    assert not network.reserve_weight.requires_grad
    assert not network.base.residual_weight.requires_grad
    assert info["frozenHeadsHash"] == frozen_heads_hash(reference)
    warm = json.loads(Path(initial["warmInitial"]).read_text())
    saved = torch.load(warm["weights"], weights_only=True)
    assert info["initialMLPHash"] == state_hash(saved["models"]["student"])
    assert info["initialAdamHash"] == state_hash(saved["optimizers"]["student"])
    assert info["initialAdamHash"] == state_hash(optimizer.state_dict())


@pytest.mark.parametrize("objective", ["relative", "relative-hinge"])
@pytest.mark.parametrize("anchor_mode", ["fixed", "initial-capped"])
@pytest.mark.parametrize(
    "device",
    [
        "cpu",
        pytest.param(
            "mps",
            marks=pytest.mark.skipif(
                os.environ.get("TICHU_TEST_MPS") != "1"
                or not torch.backends.mps.is_available(),
                reason="Explicit TICHU_TEST_MPS=1 and available Metal required",
            ),
        ),
    ],
)
def test_full_model_training_resume_and_export_keep_both_heads(
    incumbent_config, device, objective, anchor_mode
):
    config = replace(
        incumbent_config, device=device, objective=objective, anchor_mode=anchor_mode
    )
    initial = json.loads(config.initial.read_text())
    reference = load_bomb_student(initial["weights"], "bomb-feature")
    original_bytes = Path(initial["weights"]).read_bytes()
    full = fit(replace(config, out=config.out.parent / "full"))
    paused = fit(config, stop_after=3)
    assert paused["status"] == "paused"
    resumed = fit(replace(config, resume=True))
    assert full["complete"] and resumed["complete"]
    assert resumed["featureMode"] == "bomb-feature"
    assert resumed["frozenHeadsUnchanged"] is True
    assert resumed["frozenHeadsHash"] == frozen_heads_hash(reference)
    assert resumed["anchorsHash"] == digest(config.anchors_path)
    assert resumed["anchorContract"]["orderCheckTolerance"] == ANCHOR_ORDER_TOLERANCE
    if anchor_mode == "initial-capped":
        assert resumed["anchorReference"] == full["anchorReference"]
        assert resumed["anchorReference"]["fullStateHash"] == state_hash(
            reference.state_dict()
        )
        assert resumed["anchorReference"]["weightsHash"] == initial["weightsHash"]
        assert resumed["anchorReference"]["device"] == device
        assert resumed["anchorMode"] == anchor_mode
    else:
        assert "anchor_mode" not in resumed["contract"]
        assert "anchorReference" not in resumed and "anchorMode" not in resumed
    for field in (
        "sampleScheduleHash",
        "anchorScheduleHash",
        "quantileScheduleHash",
        "diagnostics",
    ):
        assert full[field] == resumed[field]
    a, b = (load_bomb_student(r["weights"], "bomb-feature") for r in (full, resumed))
    assert state_hash(a.state_dict()) == state_hash(b.state_dict())
    assert state_hash(a.base.base.state_dict()) != state_hash(
        reference.base.base.state_dict()
    )
    assert frozen_heads_hash(a) == frozen_heads_hash(reference)
    pointers = [
        json.loads((Path(r["weights"]).parent / "checkpoint.json").read_text())
        for r in (full, resumed)
    ]
    states = [torch.load(p["path"], weights_only=True) for p in pointers]
    assert state_hash(states[0]) == state_hash(states[1])
    assert Path(initial["weights"]).read_bytes() == original_bytes
    before = {p.name: p.read_bytes() for p in config.out.iterdir()}
    assert fit(replace(config, resume=True)) == resumed
    assert before == {p.name: p.read_bytes() for p in config.out.iterdir()}


def test_continuation_arms_share_exact_inputs_and_sampling(incumbent_config):
    config = incumbent_config
    teacher = fit(config)
    rows = [json.loads(line) for line in config.dataset.read_text().splitlines()]
    for row in rows:
        row["returnA"], row["returnB"] = -row["returnB"], -row["returnA"] + 0.2
    other = config.dataset.with_name("other-continuation.jsonl")
    other.write_text("".join(json.dumps(row) + "\n" for row in rows))
    incumbent = fit(replace(config, dataset=other, out=config.out.parent / "other-fit"))
    for key in (
        "sampleScheduleHash",
        "anchorScheduleHash",
        "initialHash",
        "anchorsHash",
        "initialMLPHash",
        "initialAdamHash",
        "frozenHeadsHash",
        "trainingSubset",
    ):
        assert teacher[key] == incumbent[key]
    contracts = [
        {k: v for k, v in r["contract"].items() if k not in ("dataset", "datasetHash")}
        for r in (teacher, incumbent)
    ]
    assert contracts[0] == contracts[1]
    assert teacher["datasetHash"] != incumbent["datasetHash"]
    assert teacher["weightsHash"] != incumbent["weightsHash"]


def test_margin_arms_share_inputs_adam_and_sampling_without_changing_heads(
    incumbent_config,
):
    config = incumbent_config
    squared = fit(config)
    hinge = fit(
        replace(config, objective="relative-hinge", out=config.out.parent / "hinge")
    )
    for key in (
        "datasetHash",
        "sampleScheduleHash",
        "anchorScheduleHash",
        "initialHash",
        "anchorsHash",
        "initialMLPHash",
        "initialAdamHash",
        "frozenHeadsHash",
        "trainingSubset",
    ):
        assert squared[key] == hinge[key]
    contracts = [
        {k: v for k, v in r["contract"].items() if k != "objective"}
        for r in (squared, hinge)
    ]
    assert contracts[0] == contracts[1]
    assert squared["weightsHash"] != hinge["weightsHash"]
    assert squared["frozenHeadsUnchanged"] and hinge["frozenHeadsUnchanged"]
    with pytest.raises(ValueError, match="contract/checksum"):
        fit(replace(config, objective="relative-hinge", resume=True))


def test_input_validation_rejects_missing_heads_and_nonbinary_rounding(
    incumbent_config,
):
    config = incumbent_config
    rows = [json.loads(line) for line in config.dataset.read_text().splitlines()]
    rows[0]["rowA"][-1] = 0.999999999
    config.dataset.write_text("".join(json.dumps(row) + "\n" for row in rows))
    with pytest.raises(ValueError, match="binary"):
        load_dataset(config.dataset, config.namespace, feature_mode="bomb-feature")
    for changed in (
        replace(config, feature_mode="bomb-control"),
        replace(config, anchors_path=None),
        replace(config, feature_mode="base"),
        replace(
            config, feature_mode="base", anchors_path=None, objective="relative-hinge"
        ),
        replace(config, objective="absolute"),
        replace(config, anchor_strength=0.0625),
    ):
        with pytest.raises(ValueError):
            fit(changed)
    assert not config.out.exists()
    for invalid in (np.zeros((2, 221)), np.zeros((2, 222)), np.full((2, 223), np.inf)):
        with pytest.raises(ValueError):
            validate_rows(invalid)


def test_fresh_anchor_provenance_separation_and_incumbent_order(incumbent_config):
    config = incumbent_config
    initial = json.loads(config.initial.read_text())
    network = load_bomb_student(initial["weights"], "bomb-feature")
    arrays = make_anchors(config.anchors_path, initial)
    ids = load_dataset(config.dataset, config.namespace, feature_mode="bomb-feature")[
        "roundIds"
    ]
    loaded = load_anchors(config.anchors_path, initial, network, ids)
    assert loaded.size == 32
    assert loaded.minimum_margin >= -ANCHOR_ORDER_TOLERANCE
    metadata = json.loads(arrays["metadata"].item())
    invalid_metadata = [
        {**metadata, "partition": "heldout"},
        {**metadata, "namespace": "fresh:development:anchors"},
        {**metadata, "policyWeightsHash": "b" * 64},
        {**metadata, "sourceHashes": {str(config.initial): "a" * 64}},
    ]
    for value in invalid_metadata:
        np.savez(
            config.anchors_path, **{**arrays, "metadata": np.asarray(json.dumps(value))}
        )
        with pytest.raises(ValueError):
            load_anchors(config.anchors_path, initial, network, ids)
    np.savez(config.anchors_path, **arrays)
    with pytest.raises(ValueError, match="separation"):
        load_anchors(config.anchors_path, initial, network, [arrays["roundIds"][0]])
    swapped = {**arrays, "chosen": arrays["other"], "other": arrays["chosen"]}
    np.savez(config.anchors_path, **swapped)
    with pytest.raises(ValueError, match="contradicts"):
        load_anchors(config.anchors_path, initial, network, ids)
    duplicate = {**arrays, "other": arrays["chosen"]}
    np.savez(config.anchors_path, **duplicate)
    with pytest.raises(ValueError, match="anchor rows"):
        load_anchors(config.anchors_path, initial, network, ids)


def test_changed_upstream_and_frozen_checkpoint_heads_are_rejected(incumbent_config):
    config = incumbent_config
    fit(config, stop_after=2)
    pointer_path = config.out / "checkpoint.json"
    pointer = json.loads(pointer_path.read_text())
    state = torch.load(pointer["path"], weights_only=True)
    state["student"]["reserve_weight"] += 1
    torch.save(state, pointer["path"])
    pointer["hash"] = digest(pointer["path"])
    pointer_path.write_text(json.dumps(pointer))
    with pytest.raises(ValueError, match="heads changed"):
        fit(replace(config, resume=True))
    initial = json.loads(config.initial.read_text())
    completion = Path(initial["bombReport"]).with_name("completion.json")
    completion.write_text(completion.read_text() + "\n")
    with pytest.raises(ValueError, match="ancestor checksum"):
        verify_incumbent(initial)
    with pytest.raises(ValueError, match="ancestor checksum"):
        fit(replace(config, out=config.out.parent / "changed-upstream"))


def test_mlp_identity_is_required_before_reusing_warm_adam(incumbent_config):
    config = incumbent_config
    initial = json.loads(config.initial.read_text())
    network = load_bomb_student(initial["weights"], "bomb-feature")
    with torch.no_grad():
        next(network.base.base.parameters()).add_(0.1)
    torch.save(
        {"student": network.state_dict(), "featureMode": "bomb-feature"},
        initial["weights"],
    )
    report_path = Path(initial["bombReport"])
    report = json.loads(report_path.read_text())
    report.update(
        weightsHash=digest(initial["weights"]),
        baseWeightsHash=tensor_state_hash(network.base.state_dict()),
    )
    report_path.write_text(json.dumps(report))
    report_path.with_name("completion.json").write_text(
        json.dumps(
            {"reportHash": digest(report_path), "weightsHash": report["weightsHash"]}
        )
    )
    wrapper = config.initial.with_name("modified-mlp.json")
    prepare_initial(report_path, wrapper)
    with pytest.raises(ValueError, match="MLP differs"):
        load_incumbent(json.loads(wrapper.read_text()), "cpu")


def test_deadline_keeps_complete_initial_policy_without_updates(incumbent_config):
    config = replace(incumbent_config, deadline=time.time() - 1)
    report = fit(config)
    initial = json.loads(config.initial.read_text())
    before = load_bomb_student(initial["weights"], "bomb-feature")
    after = load_bomb_student(report["weights"], "bomb-feature")
    assert report["status"] == "deadline_reached" and report["steps"] == 0
    assert state_hash(before.state_dict()) == state_hash(after.state_dict())


def test_upstream_change_during_diagnostics_cannot_publish_completion(
    incumbent_config, monkeypatch
):
    import counterfactual_fit as module

    config = incumbent_config
    initial = json.loads(config.initial.read_text())
    report = Path(initial["bombReport"])
    diagnose = module._diagnostics

    def mutate_after_diagnostics(*args):
        result = diagnose(*args)
        report.write_text(report.read_text() + "\n")
        return result

    monkeypatch.setattr(module, "_diagnostics", mutate_after_diagnostics)
    with pytest.raises(ValueError, match="ancestor checksum"):
        fit(config)
    assert not (config.out / "report.json").exists()
    assert "report" not in json.loads((config.out / "checkpoint.json").read_text())
