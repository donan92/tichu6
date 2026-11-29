"""The one-sided objective changes only tied or already sufficient action gaps."""

import pytest
import torch

from counterfactual_fit import paired_loss


def derivative(gap, delta, objective):
    qa = torch.tensor(gap, dtype=torch.float64, requires_grad=True)
    qb = torch.zeros_like(qa, requires_grad=True)
    ga = torch.tensor(delta, dtype=torch.float64)
    gb = torch.zeros_like(ga)
    loss = paired_loss(qa, qb, ga, gb, objective)
    gradients = torch.autograd.grad(loss, (qa, qb))
    return loss, gradients


def test_wrong_and_under_margin_gradients_equal_relative_mse_with_full_denominator():
    gap = [-1, 0.5, 1, -1, 4, -7]
    delta = [1, 1, -2, -2, 0, 0]
    mse, before = derivative(gap, delta, "relative")
    hinge, after = derivative(gap, delta, "relative-hinge")
    expected = torch.tensor([-2, -0.5, 3, 1, 0, 0], dtype=torch.float64) / 12
    torch.testing.assert_close(after[0], expected, rtol=0, atol=0)
    torch.testing.assert_close(after[1], -expected, rtol=0, atol=0)
    for old, new in zip(before, after, strict=True):
        torch.testing.assert_close(old[:4], new[:4], rtol=0, atol=0)
        assert torch.equal(new[4:], torch.zeros(2, dtype=torch.float64))
    assert hinge.item() == pytest.approx((4 + 0.25 + 9 + 1) / 24)
    assert hinge < mse
    # Removing inactive examples must NOT renormalize the remaining four.
    active_only, _ = derivative(gap[:4], delta[:4], "relative-hinge")
    assert hinge.item() == pytest.approx(active_only.item() * 4 / 6)


def test_satisfied_boundaries_and_exact_ties_have_zero_gradient():
    hinge, gradients = derivative(
        [2, -3, 3, -4, 100, -100], [1, -2, 3, -4, 0, 0], "relative-hinge"
    )
    assert hinge.item() == 0
    assert all(torch.equal(g, torch.zeros_like(g)) for g in gradients)
    mse, _ = derivative([2, -3, 3, -4, 100, -100], [1, -2, 3, -4, 0, 0], "relative")
    assert mse.item() > 0


def test_all_tied_batch_is_finite_and_zero_even_with_common_nonzero_returns():
    qa = torch.tensor([4.0, -9.0, 2.0], dtype=torch.float64, requires_grad=True)
    qb = torch.tensor([-1.0, 7.0, 3.0], dtype=torch.float64, requires_grad=True)
    common = torch.tensor([0.25, -1.5, 2], dtype=torch.float64)
    loss = paired_loss(qa, qb, common, common, "relative-hinge")
    assert torch.isfinite(loss) and loss.item() == 0
    assert all(
        torch.equal(g, torch.zeros_like(g)) for g in torch.autograd.grad(loss, (qa, qb))
    )


def test_exact_small_nonzero_targets_are_not_thresholded_to_ties():
    small = 2.0**-30
    loss, gradients = derivative([0, 0], [small, -small], "relative-hinge")
    assert loss.item() == small**2 / 4
    assert gradients[0].tolist() == [-small / 4, small / 4]


@pytest.mark.parametrize("scale", [0, 0.25, 2, -3])
def test_symmetry_offsets_and_scaling_preserve_mathematical_objective(scale):
    qa = torch.tensor([1, -2, 3, -1, 8], dtype=torch.float64)
    qb = torch.tensor([0, 2, 2, 0, -1], dtype=torch.float64)
    ga = torch.tensor([0.25, -3, 2, 1, 0.5], dtype=torch.float64)
    gb = torch.tensor([-0.25, 2, 1, 2, 0.5], dtype=torch.float64)
    loss = paired_loss(qa, qb, ga, gb, "relative-hinge")
    assert paired_loss(qb, qa, gb, ga, "relative-hinge").item() == loss.item()
    assert (
        paired_loss(qa + 7, qb + 7, ga - 4, gb - 4, "relative-hinge").item()
        == loss.item()
    )
    assert (
        paired_loss(
            scale * qa, scale * qb, scale * ga, scale * gb, "relative-hinge"
        ).item()
        == scale**2 * loss.item()
    )


def test_squared_hinge_removes_only_ties_and_oversatisfied_losses():
    gap = torch.tensor([-2, 0.5, 3, -0.25, -3, 4], dtype=torch.float64)
    delta = torch.tensor([1, 1, 1, -1, -1, 0], dtype=torch.float64)
    zero = torch.zeros_like(gap)
    active = (delta != 0) & (delta.sign() * gap < delta.abs())
    expected = ((gap - delta).square() * active).mean() / 4
    actual = paired_loss(gap, zero, delta, zero, "relative-hinge")
    torch.testing.assert_close(actual, expected, rtol=0, atol=0)
