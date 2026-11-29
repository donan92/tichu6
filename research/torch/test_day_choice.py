import json

import numpy as np
import pytest
import torch

from train_day_choice import FEATURES, export, load_data, model, objective, run


def test_paired_loss_masks_padding_and_compares_actual_alternatives():
    predictions = torch.tensor([[1.0, 2.0, 100.0, -100.0]], requires_grad=True)
    targets = torch.tensor([[0.0, 1.0, 0.0, 0.0]])
    mask = torch.tensor([[True, True, False, False]])
    loss = objective(predictions, targets, mask)
    assert loss.item() == pytest.approx(0.25)
    loss.backward()
    assert predictions.grad[0, 2:].tolist() == [0, 0]


def test_export_uses_cpu_double_and_reproduces_model(tmp_path):
    torch.manual_seed(42)
    net = model().double()
    path = tmp_path / "model.json"
    mean, scale = np.zeros(FEATURES), np.ones(FEATURES)
    export(net, mean, scale, path, {"seed": 42})
    saved = json.loads(path.read_text())
    values = np.random.default_rng(12).normal(size=(3, FEATURES))
    expected = net(torch.from_numpy(values)).detach().numpy()
    for index, layer in enumerate(saved["layers"]):
        values = values @ np.asarray(layer["weight"]).T + layer["bias"]
        if index < len(saved["layers"]) - 1:
            values = np.tanh(values)
    np.testing.assert_allclose(values, expected, atol=1e-12)


def test_learner_rejects_unsealed_or_changed_data(tmp_path):
    (tmp_path / "manifest.json").write_text(
        json.dumps({"status": "running", "featureCount": FEATURES})
    )
    (tmp_path / "audit.json").write_text(
        json.dumps({"passed": True, "manifestSHA256": "bad"})
    )
    with pytest.raises(ValueError, match="Unsealed"):
        load_data(tmp_path)


def test_learner_rejects_invalid_schedule_before_gpu_or_file_access(tmp_path):
    for seeds, epochs, snapshots in (
        ((), 16, (1,)),
        ((1, 1), 16, (1,)),
        ((1,), 0, (1,)),
        ((1,), 16, (17,)),
    ):
        with pytest.raises(ValueError, match="schedule"):
            run(tmp_path, tmp_path, tmp_path / "output", 1, seeds, epochs, snapshots)
    assert not (tmp_path / "output").exists()
