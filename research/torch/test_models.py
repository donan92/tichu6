import base64
import json

import numpy as np
import pytest
import torch

from models import FEATURES, Replay, decode_rows, export_student, model
from train import summary


def test_feature_payload_rejects_bad_shapes_and_nonfinite():
    rows = np.zeros((2, FEATURES), dtype="<f4")
    assert decode_rows(base64.b64encode(rows.tobytes())).shape == (2, FEATURES)
    for bad in [
        b"",
        b"abcd",
        base64.b64encode(np.full((1, FEATURES), np.nan, dtype="<f4").tobytes()),
    ]:
        with pytest.raises(ValueError):
            decode_rows(bad)


def test_replay_stays_bounded_and_replaces_old_rows():
    replay = Replay(4)
    replay.add(np.zeros((3, FEATURES)), [0, 0, 0])
    replay.add(np.ones((3, FEATURES)), [1, 1, 1])
    assert replay.size == 4
    assert replay.cursor == 2
    assert replay.targets.sum() == 3
    with pytest.raises(ValueError):
        replay.add(np.zeros((1, FEATURES)), [np.inf])


def test_student_export_preserves_weight_order_and_layout(tmp_path):
    student = model(False)
    specs = []
    expected = []
    for layer in student:
        if isinstance(layer, torch.nn.Linear):
            for array in [layer.weight.detach().numpy().T, layer.bias.detach().numpy()]:
                specs.append({"shape": list(array.shape), "dtype": "float32"})
                expected.extend(array.flatten().tolist())
    template = tmp_path / "template.json"
    template.write_text(json.dumps({"weightSpecs": specs, "weightData": ""}))
    output = tmp_path / "student.json"
    export_student(student, template, output)
    actual = np.frombuffer(
        base64.b64decode(json.loads(output.read_text())["weightData"]), dtype="<f4"
    )
    np.testing.assert_array_equal(actual, expected)


def test_teacher_and_student_receive_real_gradients():
    torch.set_num_threads(2)
    teacher, student = model(True), model(False)
    x = torch.ones(4, FEATURES)
    optimizer = torch.optim.Adam(teacher.parameters(), lr=0.0001)
    before = teacher[0].weight.detach().clone()
    loss = (teacher(x) - 0.1).square().mean()
    loss.backward()
    optimizer.step()
    assert not torch.equal(before, teacher[0].weight)
    with torch.no_grad():
        targets = teacher(x)
    optimizer = torch.optim.Adam(student.parameters(), lr=0.0003)
    before = student[0].weight.detach().clone()
    loss = (student(x) - targets).square().mean()
    loss.backward()
    optimizer.step()
    assert not torch.equal(before, student[0].weight)


def test_statistics_resample_whole_pairs():
    result = summary([[10, -10], [20, -20]])
    assert result["mean"] == 0
    assert result["interval95"] == [0, 0]
