"""A zero-initialized public residual-cost head around the frozen-shape student."""

import base64

import numpy as np
import torch

from models import FEATURES, model

STRUCTURE_FEATURES = FEATURES + 1
FEATURE_MODES = ("base", "structure-control", "structure-feature")


def validate_feature_mode(feature_mode):
    if feature_mode not in FEATURE_MODES:
        raise ValueError("Invalid student feature mode")


class StructureStudent(torch.nn.Module):
    """Control and candidate share parameters; only use of the last input differs."""

    def __init__(self, feature_mode):
        super().__init__()
        validate_feature_mode(feature_mode)
        if feature_mode == "base":
            raise ValueError("Structure student requires a structure feature mode")
        self.feature_mode = feature_mode
        self.base = model(False)
        self.residual_weight = torch.nn.Parameter(torch.zeros(()))

    def forward(self, rows):
        if rows.ndim != 2 or rows.shape[1] not in (FEATURES, STRUCTURE_FEATURES):
            raise ValueError("Expected base or structure student rows")
        values = self.base(rows[:, :FEATURES])
        phi = (
            rows[:, FEATURES:]
            if self.feature_mode == "structure-feature"
            and rows.shape[1] == STRUCTURE_FEATURES
            else torch.zeros_like(values)
        )
        return values + self.residual_weight * phi


def warm_student(saved, feature_mode, device):
    """Load the original base Adam state before adding an independent zero head."""
    validate_feature_mode(feature_mode)
    network = (
        model(False) if feature_mode == "base" else StructureStudent(feature_mode)
    ).to(device)
    base = network if feature_mode == "base" else network.base
    base.load_state_dict(saved["models"]["student"], strict=True)
    optimizer = torch.optim.Adam(base.parameters(), lr=0.0003)
    optimizer.load_state_dict(saved["optimizers"]["student"])
    if feature_mode != "base":
        if len(optimizer.param_groups) != 1:
            raise ValueError("Expected one original base optimizer group")
        group = {k: v for k, v in optimizer.param_groups[0].items() if k != "params"}
        optimizer.add_param_group({**group, "params": [network.residual_weight]})
        step_device = device if group.get("capturable") or group.get("fused") else "cpu"
        optimizer.state[network.residual_weight] = {
            "step": torch.zeros((), dtype=torch.float32, device=step_device),
            "exp_avg": torch.zeros_like(network.residual_weight),
            "exp_avg_sq": torch.zeros_like(network.residual_weight),
        }
        if group.get("amsgrad"):
            optimizer.state[network.residual_weight]["max_exp_avg_sq"] = (
                torch.zeros_like(network.residual_weight)
            )
    return network, optimizer


def load_structure_student(path, feature_mode, *, device="cpu"):
    """Load immutable warm or exported weights with explicit mode binding."""
    validate_feature_mode(feature_mode)
    saved = torch.load(path, map_location=device, weights_only=True)
    if not isinstance(saved, dict):
        raise TypeError("Expected student weights")
    declared = saved.get("featureMode")
    if declared is not None and declared != feature_mode:
        raise ValueError("Student artifact feature mode mismatch")
    warm = "models" in saved
    container = saved.get("models", saved)
    if not isinstance(container, dict):
        raise TypeError("Expected a student state dictionary")
    state = container.get("student")
    if not isinstance(state, dict):
        raise TypeError("Expected initial models.student or exported student weights")
    network = (
        model(False) if feature_mode == "base" else StructureStudent(feature_mode)
    ).to(device)
    if feature_mode != "base" and warm:
        network.base.load_state_dict(state, strict=True)
    else:
        if feature_mode != "base" and declared is None:
            raise ValueError("Structure artifact must declare its feature mode")
        network.load_state_dict(state, strict=True)
    if not all(torch.isfinite(parameter).all() for parameter in network.parameters()):
        raise ValueError("Nonfinite student weights")
    return network.eval().requires_grad_(False)


def decode_structure_rows(encoded, maximum=4096):
    """Decode only finite 222-column model rows with bounded public residual cost."""
    if type(maximum) is not int or maximum < 1:
        raise ValueError("Invalid structure row bound")
    raw = base64.b64decode(encoded, validate=True)
    if (
        not raw
        or len(raw) % (STRUCTURE_FEATURES * 4)
        or len(raw) > maximum * STRUCTURE_FEATURES * 4
    ):
        raise ValueError("Invalid structure feature payload")
    rows = np.frombuffer(raw, dtype="<f4").reshape(-1, STRUCTURE_FEATURES).copy()
    if (
        not np.isfinite(rows).all()
        or np.abs(rows[:, :FEATURES]).max() > 10_000
        or np.any((rows[:, FEATURES] < 0) | (rows[:, FEATURES] > 1))
    ):
        raise ValueError("Invalid structure feature values")
    return rows
