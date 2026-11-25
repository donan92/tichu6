import base64

import numpy as np
import pytest
import torch

from bomb_model import BOMB_FEATURES, BombStudent, decode_bomb_rows, load_bomb_student
from structure_model import STRUCTURE_FEATURES, StructureStudent


@pytest.fixture
def initial(tmp_path):
    torch.manual_seed(84211)
    base = StructureStudent("structure-feature")
    with torch.no_grad():
        base.residual_weight.fill_(-1.0640221834)
    path = tmp_path / "calibrated.pt"
    torch.save({"student": base.state_dict(), "featureMode": "structure-feature"}, path)
    return path, base.eval()


def rows():
    values = torch.randn(17, BOMB_FEATURES)
    values[:, 221] = torch.linspace(0, 1, len(values))
    values[:, 222] = torch.arange(len(values)) % 2
    return values


@pytest.mark.parametrize("mode", ["bomb-control", "bomb-feature"])
def test_zero_head_is_exact_and_complete_calibrated_base_is_frozen(initial, mode):
    path, reference = initial
    original = path.read_bytes()
    network = load_bomb_student(path, mode)
    values = rows()
    assert network.reserve_weight.item() == 0
    assert torch.equal(network(values), reference(values[:, :STRUCTURE_FEATURES]))
    assert network.base.residual_weight.item() == reference.residual_weight.item()
    for key, value in reference.state_dict().items():
        assert torch.equal(network.base.state_dict()[key], value)
    assert all(not p.requires_grad for p in network.parameters())
    assert path.read_bytes() == original


def test_new_scalar_changes_only_reserve_scores_and_cannot_update_base(initial):
    _, base = initial
    frozen = {key: value.clone() for key, value in base.state_dict().items()}
    network = BombStudent(base, "bomb-feature")
    values = rows()
    expected = base(values[:, :STRUCTURE_FEATURES]).detach()
    with torch.no_grad():
        network.reserve_weight.fill_(0.25)
    assert torch.equal(network(values), expected + 0.25 * values[:, 222:])
    network(values).sum().backward()
    assert network.reserve_weight.grad.item() == values[:, 222].sum().item()
    assert all(
        p.grad is None and not p.requires_grad for p in network.base.parameters()
    )
    for key, value in frozen.items():
        assert torch.equal(network.base.state_dict()[key], value)
    control = BombStudent(base, "bomb-control")
    with torch.no_grad():
        control.reserve_weight.fill_(0.25)
    assert torch.equal(control(values), expected)
    for malformed in (values[:, :221], values[:, :222], values[:, None, :], values[0]):
        with pytest.raises(ValueError, match="223-column"):
            network(malformed)


@pytest.mark.parametrize("mode", ["bomb-control", "bomb-feature"])
def test_artifact_roundtrip_strict_mode_and_finite_parameters(initial, tmp_path, mode):
    path, _ = initial
    network = load_bomb_student(path, mode)
    with torch.no_grad():
        network.reserve_weight.fill_(-0.125)
    artifact = {"student": network.state_dict(), "featureMode": mode}
    export = tmp_path / "bomb.pt"
    torch.save(artifact, export)
    loaded = load_bomb_student(export, mode)
    values = rows()
    assert torch.equal(loaded(values), network(values))
    assert all(not p.requires_grad for p in loaded.parameters())
    other = "bomb-feature" if mode == "bomb-control" else "bomb-control"
    with pytest.raises(ValueError, match="feature mode"):
        load_bomb_student(export, other)
    del artifact["featureMode"]
    torch.save(artifact, export)
    with pytest.raises(ValueError, match="declaration"):
        load_bomb_student(export, mode)
    artifact["featureMode"] = mode
    artifact["student"]["reserve_weight"] = torch.tensor(float("nan"))
    torch.save(artifact, export)
    with pytest.raises(ValueError, match="Nonfinite"):
        load_bomb_student(export, mode)


def test_loader_rejects_uncalibrated_or_mislabelled_weights(initial, tmp_path):
    path, base = initial
    for wrong in ("base", "structure-control", None):
        export = tmp_path / "wrong.pt"
        torch.save({"student": base.state_dict(), "featureMode": wrong}, export)
        with pytest.raises(ValueError, match="feature mode"):
            load_bomb_student(export, "bomb-feature")
    with pytest.raises(ValueError, match="feature mode"):
        load_bomb_student(path, "structure-feature")
    with pytest.raises(ValueError, match="calibrated"):
        BombStudent(StructureStudent("structure-control"), "bomb-feature")
    torch.save({"models": {"student": base.state_dict()}}, export)
    with pytest.raises(TypeError, match="exported"):
        load_bomb_student(export, "bomb-feature")
    torch.save({"student": base.state_dict(), "featureMode": "bomb-feature"}, export)
    with pytest.raises(RuntimeError):
        load_bomb_student(export, "bomb-feature")


def test_rpc_decoder_requires_all_columns_and_binary_reserve():
    values = np.zeros((3, BOMB_FEATURES), dtype="<f4")
    values[:, 221] = (0, 0.5, 1)
    values[:, 222] = (0, 1, 1)

    def encode(data):
        return base64.b64encode(data.tobytes()).decode()

    np.testing.assert_array_equal(decode_bomb_rows(encode(values)), values)
    for maximum in (0, -1, True, 1.5, 2):
        with pytest.raises(ValueError):
            decode_bomb_rows(encode(values), maximum)
    for malformed in ("", "%%", encode(values[:, :221]), encode(values[:, :222])):
        with pytest.raises(ValueError):
            decode_bomb_rows(malformed)
    for column, value in (
        (0, float("nan")),
        (1, float("inf")),
        (0, 10001),
        (221, -0.01),
        (221, 1.01),
        (222, 0.5),
        (222, -1),
        (222, 2),
        (222, np.nextafter(np.float32(1), np.float32(2))),
    ):
        invalid = values.copy()
        invalid[0, column] = value
        with pytest.raises(ValueError):
            decode_bomb_rows(encode(invalid))
