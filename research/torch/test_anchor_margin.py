import copy
import json
import os
from dataclasses import replace

import pytest
import torch

from counterfactual_fit import fit
from experience import ranking_loss
from incumbent_fit_support import (
    ANCHOR_ORDER_TOLERANCE,
    capped_anchor_loss,
    check_anchor_reference,
    initial_anchor_reference,
    initial_capped_ranking_loss,
    load_anchors,
    load_incumbent,
    state_hash,
)
from test_bomb_calibration import calibrated_config  # noqa: F401
from test_incumbent_fit import incumbent_config  # noqa: F401


def test_initial_cap_has_no_zero_floor_and_detaches_reference():
    reference = torch.tensor(
        [0.3, 0.02, 0.0, -ANCHOR_ORDER_TOLERANCE / 2], requires_grad=True
    )
    current = reference.detach().clone().requires_grad_()
    loss = capped_anchor_loss(current, reference)
    assert loss.item() == 0
    loss.backward()
    assert torch.equal(current.grad, torch.zeros_like(current))
    assert reference.grad is None
    changed = torch.tensor(
        [0.08, 0.01, -0.02, -ANCHOR_ORDER_TOLERANCE / 2], requires_grad=True
    )
    loss = capped_anchor_loss(changed, reference)
    assert loss.item() == pytest.approx((0.02 + 0.01 + 0.02) / 4)
    loss.backward()
    assert torch.equal(changed.grad, torch.tensor([-0.25, -0.25, -0.25, 0.0]))
    for invalid in (float("nan"), float("inf"), -2 * ANCHOR_ORDER_TOLERANCE):
        with pytest.raises(ValueError, match="capped anchor"):
            capped_anchor_loss(torch.zeros(1), torch.tensor([invalid]))


@pytest.mark.parametrize(
    "device",
    [
        "cpu",
        pytest.param(
            "mps",
            marks=pytest.mark.skipif(
                os.environ.get("TICHU_TEST_MPS") != "1"
                or not torch.backends.mps.is_available(),
                reason="Explicit available Metal required",
            ),
        ),
    ],
)
def test_full_reference_initial_zero_gradient_and_independent_tensors(
    incumbent_config,  # noqa: F811
    device,
):
    config = incumbent_config
    initial = json.loads(config.initial.read_text())
    network, optimizer, inherited = load_incumbent(initial, device)
    anchors = load_anchors(config.anchors_path, initial, network, [])
    rng = torch.get_rng_state().clone()
    mps_rng = torch.mps.get_rng_state().clone() if device == "mps" else None
    reference, metadata = initial_anchor_reference(
        network, initial, inherited, anchors, config.batch
    )
    assert torch.equal(torch.get_rng_state(), rng)
    if device == "mps":
        assert torch.equal(torch.mps.get_rng_state(), mps_rng)
    assert metadata["fullStateHash"] == state_hash(network.state_dict())
    assert (
        metadata["negativeGapPairs"]
        + metadata["tiedGapPairs"]
        + metadata["positiveGapPairs"]
        == anchors.size
    )
    assert metadata["rawMinimumGap"] >= -ANCHOR_ORDER_TOLERANCE
    assert not {id(p) for p in reference.parameters()} & {
        id(p) for group in optimizer.param_groups for p in group["params"]
    }
    assert all(
        a.data_ptr() != b.data_ptr()
        for a, b in zip(network.parameters(), reference.parameters(), strict=True)
    )
    # Match the exact chosen/other forward grouping on repeated and ragged batches.
    for ids in ([0], [3, 1, 3, 0, 7], list(range(anchors.size))):
        chosen = torch.from_numpy(anchors.chosen[ids]).to(device)
        other = torch.from_numpy(anchors.other[ids]).to(device)
        network.zero_grad(set_to_none=True)
        loss = initial_capped_ranking_loss(network, reference, chosen, other)
        assert loss.item() == 0
        loss.backward()
        assert all(
            p.grad is None or torch.equal(p.grad, torch.zeros_like(p.grad))
            for p in network.parameters()
        )
        assert all(p.grad is None for p in reference.parameters())
    before = state_hash(reference.state_dict())
    for target, bad_mode in (
        (reference, "bomb-control"),
        (reference.base, "structure-control"),
    ):
        previous = target.feature_mode
        target.feature_mode = bad_mode
        with pytest.raises(ValueError, match="heads changed or were disabled"):
            check_anchor_reference(reference, metadata)
        target.feature_mode = previous
    with torch.no_grad():
        next(network.base.base.parameters()).add_(0.01)
    assert state_hash(reference.state_dict()) == before
    check_anchor_reference(reference, metadata)
    with torch.no_grad():
        next(reference.base.base.parameters()).add_(0.01)
    with pytest.raises(ValueError, match="reference changed"):
        check_anchor_reference(reference, metadata)


def test_cap_opt_in_preserves_fixed_arithmetic_and_matched_sampling(incumbent_config):  # noqa: F811
    config = replace(incumbent_config, objective="relative-hinge")
    fixed = fit(config)
    capped = fit(
        replace(config, anchor_mode="initial-capped", out=config.out.parent / "capped")
    )
    assert "anchor_mode" not in fixed["contract"]
    assert "anchorReference" not in fixed["contract"]
    assert capped["anchorReference"] == capped["contract"]["anchorReference"]
    assert {
        k: v
        for k, v in capped["contract"].items()
        if k not in ["anchor_mode", "anchorReference"]
    } == fixed["contract"]
    for key in [
        "sampleScheduleHash",
        "anchorScheduleHash",
        "initialAdamHash",
        "initialMLPHash",
        "frozenHeadsHash",
        "anchorsHash",
    ]:
        assert fixed[key] == capped[key]
    with pytest.raises(ValueError, match="contract/checksum"):
        fit(replace(config, resume=True, anchor_mode="initial-capped"))
    with pytest.raises(ValueError, match="full223"):
        fit(
            replace(
                config,
                anchor_mode="initial-capped",
                feature_mode="base",
                anchors_path=None,
            )
        )
    with pytest.raises(ValueError, match="full223"):
        fit(replace(config, anchor_mode="unknown"))
    initial = json.loads(config.initial.read_text())
    network, _, _ = load_incumbent(initial, "cpu")
    reference = copy.deepcopy(network)
    anchors = load_anchors(config.anchors_path, initial, network, [])
    a, b = torch.from_numpy(anchors.chosen), torch.from_numpy(anchors.other)
    expected = torch.relu(0.1 - reference(a) + reference(b)).mean()
    actual = ranking_loss(network, a, b)
    assert torch.equal(actual, expected)
    expected.backward()
    actual.backward()
    assert all(
        torch.equal(a.grad, b.grad)
        for a, b in zip(
            network.base.base.parameters(),
            reference.base.base.parameters(),
            strict=True,
        )
    )


def test_reference_cannot_be_rebuilt_from_a_trained_learner(incumbent_config):  # noqa: F811
    initial = json.loads(incumbent_config.initial.read_text())
    network, _, inherited = load_incumbent(initial, "cpu")
    anchors = load_anchors(incumbent_config.anchors_path, initial, network, [])
    with torch.no_grad():
        next(network.base.base.parameters()).add_(0.01)
    with pytest.raises(ValueError, match="original full initializer"):
        initial_anchor_reference(network, initial, inherited, anchors, 16)
