"""An isolated bomb-preservation scalar around the frozen calibrated scorer."""

import base64

import numpy as np
import torch

from models import FEATURES
from structure_model import STRUCTURE_FEATURES, StructureStudent

BOMB_FEATURES = STRUCTURE_FEATURES + 1
BOMB_MODES = ("bomb-control", "bomb-feature")


def validate_bomb_mode(feature_mode):
    if feature_mode not in BOMB_MODES:
        raise ValueError("Invalid bomb feature mode")


class BombStudent(torch.nn.Module):
    """The entire inherited scorer is frozen; only reserve_weight is new."""

    def __init__(self, base, feature_mode):
        super().__init__()
        validate_bomb_mode(feature_mode)
        if not isinstance(base, StructureStudent) or base.feature_mode != (
            "structure-feature"
        ):
            raise ValueError(
                "Bomb student requires a calibrated structure feature base"
            )
        self.feature_mode = feature_mode
        self.base = base.eval().requires_grad_(False)
        self.reserve_weight = torch.nn.Parameter(
            torch.zeros((), device=next(base.parameters()).device)
        )

    def forward(self, rows):
        if rows.ndim != 2 or rows.shape[1] != BOMB_FEATURES:
            raise ValueError("Expected complete 223-column bomb student rows")
        values = self.base(rows[:, :STRUCTURE_FEATURES])
        reserve = (
            rows[:, STRUCTURE_FEATURES:]
            if self.feature_mode == "bomb-feature"
            else torch.zeros_like(values)
        )
        return values + self.reserve_weight * reserve


def load_bomb_student(path, feature_mode, *, device="cpu"):
    """Load a calibrated initializer or a strictly mode-bound bomb export."""
    validate_bomb_mode(feature_mode)
    saved = torch.load(path, map_location=device, weights_only=True)
    if not isinstance(saved, dict) or not isinstance(saved.get("student"), dict):
        raise TypeError("Expected exported student weights")
    declared = saved.get("featureMode")
    base = StructureStudent("structure-feature").to(device)
    network = BombStudent(base, feature_mode).to(device)
    if declared == "structure-feature":
        network.base.load_state_dict(saved["student"], strict=True)
    elif declared == feature_mode:
        network.load_state_dict(saved["student"], strict=True)
    else:
        raise ValueError("Bomb artifact feature mode mismatch or missing declaration")
    if not all(torch.isfinite(parameter).all() for parameter in network.parameters()):
        raise ValueError("Nonfinite bomb student weights")
    return network.eval().requires_grad_(False)


def decode_bomb_rows(encoded, maximum=4096):
    """Strict finite 223-column input: unchanged phi and binary bomb presence."""
    if type(maximum) is not int or maximum < 1:
        raise ValueError("Invalid bomb row bound")
    raw = base64.b64decode(encoded, validate=True)
    if (
        not raw
        or len(raw) % (BOMB_FEATURES * 4)
        or len(raw) > maximum * BOMB_FEATURES * 4
    ):
        raise ValueError("Invalid bomb feature payload")
    rows = np.frombuffer(raw, dtype="<f4").reshape(-1, BOMB_FEATURES).copy()
    if (
        not np.isfinite(rows).all()
        or np.abs(rows[:, :FEATURES]).max() > 10_000
        or np.any((rows[:, FEATURES] < 0) | (rows[:, FEATURES] > 1))
        or not np.isin(rows[:, STRUCTURE_FEATURES], (0, 1)).all()
    ):
        raise ValueError("Invalid bomb feature values")
    return rows
