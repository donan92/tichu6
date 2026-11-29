import json
from pathlib import Path

import numpy as np
import pytest
import torch

from train_current_declaration import candidate_value, cpu_reference, encode, new_model


def test_encoder_matches_original_independent_pytorch_fixtures():
    fixtures = json.loads(
        (Path(__file__).parents[1] / "declaration-integration/parity.json").read_text()
    )
    for row in fixtures:
        np.testing.assert_array_equal(encode(row["observation"]), row["features"])
    assert sum(parameter.numel() for parameter in new_model().parameters()) == 6401


def test_selector_uses_all_hands_and_requires_enough_positive_evidence():
    prediction = np.r_[np.ones(40), -np.ones(60)]
    targets = np.full(100, 20.0)
    selected = candidate_value(prediction, targets, 0)
    assert selected["eligible"]
    assert selected["mean"] == 8
    assert selected["calls"] == 40
    assert not candidate_value(prediction, targets, 5)["eligible"]
    assert not candidate_value(prediction, -targets, 0)["eligible"]


def test_features_reject_wrong_seat_duplicates_and_hidden_first_ten():
    fixtures = json.loads(
        (Path(__file__).parents[1] / "declaration-integration/parity.json").read_text()
    )
    observation = fixtures[0]["observation"]
    for changed in (
        {"focalSeat": True},
        {"focalSeat": 6},
        {"ownIds": ["dog"] * 18},
        {"firstTenIds": ["unknown"] * 10},
    ):
        with pytest.raises(ValueError):
            encode({**observation, **changed})


def test_reference_transfer_does_not_mutate_training_model():
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    original = new_model().to(device)
    reference = cpu_reference(original)
    assert next(original.parameters()).dtype == torch.float32
    assert next(original.parameters()).device.type == device
    assert next(reference.parameters()).device.type == "cpu"
    assert next(reference.parameters()).dtype == torch.float64
    assert reference(torch.zeros(182, dtype=torch.float64)).isfinite().all()
