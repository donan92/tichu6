import json

import pytest

from day_policy_iteration import digest, forecast, reference, specification
from day_program import TRAINING_END
from train_day_expanded import PARENT_SHA256, validate_inputs
from train_day_teacher import validate_teacher_data


def test_fresh_continuation_requires_explicit_reference_and_disjoint_data(tmp_path):
    spec = specification()
    roots = (tmp_path / "train", tmp_path / "validation")
    for root, count, namespace in zip(
        roots, spec["counts"], spec["namespaces"], strict=True
    ):
        root.mkdir()
        (root / "manifest.json").write_text(
            json.dumps(
                {
                    "status": "complete",
                    "games": count,
                    "completedGames": count,
                    "namespace": namespace,
                    "parentSHA256": "new-reference",
                    "parentThreshold": 5,
                }
            )
        )
    with pytest.raises(ValueError):
        validate_inputs(roots)
    assert (
        validate_inputs(
            roots, specification=spec, parent_sha="new-reference", parent_threshold=5
        )
        == spec
    )
    with pytest.raises(ValueError):
        validate_inputs(
            roots, specification=spec, parent_sha=PARENT_SHA256, parent_threshold=5
        )
    train = {
        "manifest": {
            "continuation": "neural-parent-v1",
            "parentSHA256": "new-reference",
            "parentThreshold": 5,
            "modelSHA256": "same-parameters",
            "namespace": "train",
        },
        "deals": {"a"},
    }
    validation = {
        "manifest": {**train["manifest"], "namespace": "validation"},
        "deals": {"b"},
    }
    with pytest.raises(ValueError):
        validate_teacher_data(train, validation)
    validate_teacher_data(train, validation, "new-reference", 5)
    validation["deals"].add("a")
    with pytest.raises(ValueError, match="overlap"):
        validate_teacher_data(train, validation, "new-reference", 5)


def test_throughput_forecast_keeps_fixed_fit_evaluation_and_final_reserves(
    monkeypatch, tmp_path
):
    monkeypatch.setattr("day_policy_iteration.check_receipt", lambda root: None)
    for split, count in zip(
        ("train", "validation"), specification(True)["counts"], strict=True
    ):
        directory = tmp_path / split
        directory.mkdir()
        (directory / "manifest.json").write_text(
            json.dumps(
                {
                    "status": "complete",
                    "completedGames": count,
                    "actors": 16,
                    "elapsedMs": 60000,
                }
            )
        )
        (directory / "audit.json").write_text("{}")
    (tmp_path / "fit").mkdir()
    (tmp_path / "fit/status.json").write_text("{}")
    (tmp_path / "verification.json").write_text("{}")
    names = [
        f"{split}/{name}"
        for split in ("train", "validation")
        for name in ("manifest.json", "audit.json")
    ] + ["fit/status.json", "verification.json"]
    (tmp_path / "status.json").write_text(
        json.dumps(
            {"completedArtifacts": {name: digest(tmp_path / name) for name in names}}
        )
    )
    budget = forecast(tmp_path, TRAINING_END - 20000)
    assert budget["collectionBudgetSeconds"] == 120 * 32 * 1.3
    assert budget["evaluationReserveSeconds"] == 5400
    with pytest.raises(TimeoutError, match="reserve"):
        forecast(tmp_path, TRAINING_END - 12000)
    assert set(specification()["namespaces"]).isdisjoint(
        specification(True)["namespaces"]
    )
    assert set(specification()["seeds"]).isdisjoint(specification(True)["seeds"])
    (tmp_path / "train/audit.json").write_text('{"changed":true}')
    with pytest.raises(ValueError, match="changed"):
        forecast(tmp_path, TRAINING_END - 20000)


def test_incomplete_exit_evidence_cannot_start_another_iteration(tmp_path):
    prior = tmp_path / "wide-distillation"
    prior.mkdir()
    (prior / "exit-receipt.json").write_text(
        json.dumps({"verifiedSession": 12390, "exitCode": 0, "artifacts": {}})
    )
    (prior / "result.json").write_text(
        json.dumps({"status": "complete", "stage": "screen"})
    )
    with pytest.raises(ValueError, match="receipt"):
        reference(tmp_path)
