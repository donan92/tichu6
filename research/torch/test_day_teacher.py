"""Teacher initialization, gradient boundaries and public-data separation."""

import copy
import json

import numpy as np
import pytest
import torch

import train_day_teacher as teacher
from train_day_choice import export, objective


def parent_fixture(tmp_path):
    torch.manual_seed(42)
    model = teacher.model()
    path = tmp_path / "parent.json"
    export(model, np.zeros(401, np.float32), np.ones(401, np.float32), path, {})
    return model, path


def test_initialization_roundtrips_all_parameters_and_normalization_exactly(tmp_path):
    expected, path = parent_fixture(tmp_path)
    actual, mean, scale, raw = teacher.load_parent(
        path, teacher.digest(path.read_bytes())
    )
    for first, second in zip(expected.parameters(), actual.parameters(), strict=True):
        assert torch.equal(first, second)
    out = tmp_path / "initial.json"
    export(actual, mean, scale, out, {})
    assert json.loads(out.read_text()) == raw
    with pytest.raises(ValueError, match="changed"):
        teacher.load_parent(path)


@pytest.mark.parametrize(
    "mutation",
    [
        lambda x: x.update(featureVersion="wrong"),
        lambda x: x["scale"].__setitem__(0, 0),
        lambda x: x["mean"].__setitem__(0, float("nan")),
        lambda x: x["layers"][0]["weight"][0].pop(),
        lambda x: x["layers"][0]["weight"][0].__setitem__(0, 0.1),
    ],
)
def test_invalid_or_lossy_teacher_fails_before_training(tmp_path, mutation):
    _, path = parent_fixture(tmp_path)
    data = json.loads(path.read_text())
    mutation(data)
    path.write_text(json.dumps(data))
    with pytest.raises((ValueError, TypeError)):
        teacher.load_parent(path, teacher.digest(path.read_bytes()))


def test_anchor_zero_is_the_original_objective_and_teacher_is_detached():
    predicted = torch.tensor([[0.2, 0.4, 99.0]], requires_grad=True)
    reference = torch.tensor([[0.1, 0.3, -99.0]], requires_grad=True)
    target = torch.tensor([[0.0, 0.5, 300.0]])
    mask = torch.tensor([[True, True, False]])
    base = objective(predicted, target, mask)
    assert torch.equal(
        teacher.preserving_loss(predicted, target, mask, reference, 0), base
    )
    anchored = teacher.preserving_loss(predicted, target, mask, reference, 4)
    assert torch.allclose(anchored, base + 4 * objective(predicted, reference, mask))
    anchored.backward()
    assert reference.grad is None
    assert predicted.grad[0, 2] == 0
    with pytest.raises(ValueError, match="Unregistered"):
        teacher.preserving_loss(predicted, target, mask, reference, 3)


def test_student_update_leaves_teacher_and_initial_model_unchanged(tmp_path):
    initial, _ = parent_fixture(tmp_path)
    original = copy.deepcopy(initial.state_dict())
    frozen = copy.deepcopy(initial).requires_grad_(False)
    student = copy.deepcopy(initial)
    values = torch.randn(4, 4, 401)
    targets = torch.randn(4, 4)
    mask = torch.ones(4, 4, dtype=torch.bool)
    predictions = teacher.frozen_predictions(frozen, values, "cpu")
    assert not predictions.requires_grad
    optimizer = torch.optim.AdamW(student.parameters(), lr=0.00003)
    teacher.preserving_loss(
        student(values).squeeze(-1), targets, mask, predictions, 4
    ).backward()
    optimizer.step()
    assert any(
        not torch.equal(value, student.state_dict()[key])
        for key, value in original.items()
    )
    assert all(
        torch.equal(value, frozen.state_dict()[key]) for key, value in original.items()
    )
    assert all(
        torch.equal(value, initial.state_dict()[key]) for key, value in original.items()
    )
    exact = teacher.drift_report(
        frozen, {"x": values, "teacher": predictions, "mask": mask}, "cpu"
    )
    assert exact == {"rootMeanSquarePoints": 0, "sampledRankingAgreement": 1}


def test_data_requires_same_frozen_teacher_and_disjoint_deal_groups():
    def data(namespace, deal):
        return {
            "manifest": {
                "continuation": "neural-parent-v1",
                "parentSHA256": teacher.PARENT_SHA256,
                "parentThreshold": 10,
                "modelSHA256": "reference",
                "namespace": namespace,
            },
            "deals": {deal},
        }

    train, validation = data("train", "one"), data("validation", "two")
    teacher.validate_teacher_data(train, validation)
    for mutate in [
        lambda x: x.update(deals={"one"}),
        lambda x: x["manifest"].update(namespace="train"),
        lambda x: x["manifest"].update(modelSHA256="other"),
        lambda x: x["manifest"].update(parentSHA256="other"),
        lambda x: x["manifest"].update(parentThreshold=20),
        lambda x: x["manifest"].update(continuation=None),
    ]:
        invalid = copy.deepcopy(validation)
        mutate(invalid)
        with pytest.raises(ValueError):
            teacher.validate_teacher_data(train, invalid)
