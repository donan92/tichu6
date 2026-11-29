import pytest
import torch

from evaluate_day_distillation import choose_screen, interval, passes
from train_day_choice import model, objective
from train_day_wide_distillation import schedule, student_loss, widen


def test_widening_preserves_function_and_breaks_symmetry():
    torch.manual_seed(123)
    small = model()
    wide = widen(small, 456)
    x = torch.randn(32, 4, 401)
    torch.testing.assert_close(small(x), wide(x), rtol=1e-5, atol=1e-6)
    assert wide[0].out_features == 512
    assert wide[2].out_features == 256
    assert wide[4].out_features == 128
    assert not torch.equal(wide[2].weight[:, ::2], wide[2].weight[:, 1::2])
    assert sum(p.numel() for p in wide.parameters()) > 2 * sum(
        p.numel() for p in small.parameters()
    )
    wide(x).sum().backward()
    assert not torch.equal(wide[0].weight.grad[::2], wide[0].weight.grad[1::2])


def test_matched_loss_uses_detached_teacher_and_exact_control():
    pred = torch.randn(5, 4, requires_grad=True)
    target = torch.randn(5, 4)
    teacher = torch.randn(5, 4, requires_grad=True)
    mask = torch.ones(5, 4, dtype=torch.bool)
    assert torch.equal(
        student_loss(pred, target, mask, teacher, "outcome"),
        objective(pred, target, mask),
    )
    loss = student_loss(pred, target, mask, teacher, "distilled")
    assert torch.equal(
        loss, 0.5 * objective(pred, target, mask) + 0.5 * objective(pred, teacher, mask)
    )
    loss.backward()
    assert teacher.grad is None
    assert torch.isfinite(pred.grad).all()
    with pytest.raises(ValueError):
        student_loss(pred, target, mask, teacher, "unregistered")


def test_fixed_schedule_and_separate_engineering_seeds():
    full, engineering = schedule(), schedule(True)
    assert full["teacherEpochs"] == 8 and full["studentEpochs"] == 2
    assert len(full["studentSeeds"]) * len(full["rates"]) * len(full["arms"]) == 8
    assert not set(full["teacherSeeds"]) & set(engineering["teacherSeeds"])
    assert not set(full["studentSeeds"]) & set(engineering["studentSeeds"])


def test_whole_pair_bootstrap_and_development_gates():
    # Both sides of a mirrored pair stay together, so opposite outcomes cancel.
    assert interval([[1, -1], [2, -2]], 0.99, 123) == {"mean": 0, "interval": [0, 0]}
    with pytest.raises(ValueError):
        interval([[float("nan"), 0]], 0.99, 123)
    row = lambda margin, rate: {"margin": {"mean": margin}, "rate": {"mean": rate}}
    scenarios = {
        "team": [row(100, 0.7), row(120, 0.8), row(130, 0.8)],
        "mixed": [row(10, 0.6), row(15, 0.6), row(20, 0.49)],
        "duo": [row(10, 0.6), row(15, 0.6), row(20, 0.6)],
    }
    assert choose_screen(scenarios) == 1
    for name in scenarios:
        scenarios[name][1]["changes"] = [
            {"margin": {"interval": [1, 5]}, "rate": {"interval": [0.01, 0.05]}}
        ]
    assert passes(scenarios)
    scenarios["team"][1]["changes"][0]["rate"]["interval"][0] = 0
    assert not passes(scenarios)
