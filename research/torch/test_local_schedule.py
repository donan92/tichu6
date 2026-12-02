import pytest

from local_schedule import AdaptiveSchedule, explain


def test_stagnation_advances_then_stops_without_relaxing_gates():
    schedule = AdaptiveSchedule(3e-6, 1, 2)
    assert schedule.current()["name"] == "baseline"
    assert schedule.observe(False) == "retry-with-fresh-data"
    assert schedule.observe(False) == "try-next-setting"
    assert schedule.current()["name"] == "more-change"
    assert schedule.current()["anchor_weight"] == 0
    schedule.observe(False)
    schedule.observe(False)
    assert schedule.current()["name"] == "more-preservation"
    schedule.observe(False)
    assert schedule.observe(False) == "stop-stagnation"
    with pytest.raises(ValueError):
        schedule.current()


def test_promotion_keeps_setting_and_resets_patience():
    schedule = AdaptiveSchedule(3e-6, 1, 2)
    schedule.observe(False)
    assert schedule.observe(True) == "keep-successful-setting"
    assert schedule.observe(False) == "retry-with-fresh-data"
    assert schedule.current()["name"] == "baseline"


def test_explanation_reports_failed_gates():
    report = {
        "statistics": {
            "team": {
                "candidate": {
                    "gameWinRateInterval": [0.49, 0.52],
                    "meanMarginInterval": [1, 4],
                }
            },
            "mixed": {"winRateChange": 0, "winRateChangeInterval": [-0.01, 0.01]},
            "duo": {"winRateChange": -0.03, "winRateChangeInterval": [-0.06, 0]},
        }
    }
    assert explain(report) == [
        "team-win-improvement-unconfirmed",
        "duo-preservation-not-established",
    ]


def test_every_scheduled_weight_is_supported_by_actual_loss():
    import torch

    from train_day_teacher import preserving_loss

    values = torch.tensor([[0.1, 0.2, 0.3, 0.4]], requires_grad=True)
    mask = torch.ones_like(values, dtype=torch.bool)
    for setting in AdaptiveSchedule(3e-6, 1, 2).settings:
        loss = preserving_loss(
            values, values.detach(), mask, values.detach(), setting["anchor_weight"]
        )
        assert torch.isfinite(loss)
        loss.backward()
