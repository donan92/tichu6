import json
from types import SimpleNamespace

import pytest

import train_local
import train_local_series as series


def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(train_local, "ROOT", tmp_path)
    monkeypatch.setattr(train_local, "freeze", lambda out: out)
    monkeypatch.setattr(train_local, "verify_runtime", lambda _: None)
    monkeypatch.setattr(
        series.shutil, "disk_usage", lambda _: SimpleNamespace(free=100 * 1024**3)
    )
    return {
        "namespace": "local-series",
        "hours": 1,
        "max_cycles": 3,
        "min_free_gib": 20,
        "profile": "full",
    }


def test_new_data_and_only_accepted_parent_is_carried_forward(monkeypatch, tmp_path):
    config = setup(monkeypatch, tmp_path)
    calls = []

    def run(config, deadline, parent, frozen):
        calls.append((config.copy(), parent))
        out = tmp_path / ".research-private" / config["namespace"]
        out.mkdir()
        for name in ("parent.json", "candidate.json", "reference.json"):
            (out / name).write_text(f"{name}-{len(calls)}")
        (out / "report.json").write_text(
            json.dumps({"eligibleForReview": len(calls) == 1, "statistics": {}})
        )
        return out

    monkeypatch.setattr(train_local, "run_once", run)
    out = series.run_series(config)
    state = json.loads((out / "series.json").read_text())
    assert state["status"] == "cycle-limit"
    assert calls[0][1] is None
    assert calls[1][1] == calls[2][1]
    assert calls[1][1]["parent.json"].name == "candidate.json"
    assert len({c[0]["namespace"] for c in calls}) == 3
    assert [c["promoted"] for c in state["cycles"]] == [True, False, False]
    assert not state["deploymentAuthorized"]


def test_smoke_never_promotes_and_disk_stop_preserves_state(monkeypatch, tmp_path):
    config = setup(monkeypatch, tmp_path)
    config["profile"] = "smoke"

    def run(config, deadline, parent, frozen):
        out = tmp_path / ".research-private" / config["namespace"]
        out.mkdir()
        for name in ("parent.json", "reference.json"):
            (out / name).write_text("{}")
        (out / "report.json").write_text('{"eligibleForReview":true,"statistics":{}}')
        monkeypatch.setattr(
            series.shutil, "disk_usage", lambda _: SimpleNamespace(free=0)
        )
        return out

    monkeypatch.setattr(train_local, "run_once", run)
    out = series.run_series(config)
    state = json.loads((out / "series.json").read_text())
    assert state["status"] == "disk-limit"
    assert len(state["cycles"]) == 1
    assert not state["cycles"][0]["promoted"]
    assert state["champion"]["path"].endswith("/parent.json")


def test_failure_does_not_loop_or_promote(monkeypatch, tmp_path):
    config = setup(monkeypatch, tmp_path)

    def fail(*a, **k):
        raise ValueError("broken data")

    monkeypatch.setattr(train_local, "run_once", fail)
    with pytest.raises(ValueError, match="broken data"):
        series.run_series(config)
    state = json.loads(
        (tmp_path / ".research-private/local-series/series.json").read_text()
    )
    assert state["status"] == "failed"
    assert state["champion"] is None
    assert len(state["cycles"]) == 1
    assert state["cycles"][0]["status"] == "incomplete"


def test_deadline_retains_partial_cycle(monkeypatch, tmp_path):
    config = setup(monkeypatch, tmp_path)
    clock = [0]
    monkeypatch.setattr(series.time, "time", lambda: clock[0])

    def expire(*a, **k):
        clock[0] = 3601
        raise TimeoutError("limit")

    monkeypatch.setattr(train_local, "run_once", expire)
    out = series.run_series(config)
    state = json.loads((out / "series.json").read_text())
    assert state["status"] == "time-limit"
    assert state["champion"] is None
    assert state["cycles"][0]["status"] == "incomplete"


def test_interrupt_is_recorded_without_retry(monkeypatch, tmp_path):
    config = setup(monkeypatch, tmp_path)

    def interrupt(*a, **k):
        raise KeyboardInterrupt()

    monkeypatch.setattr(train_local, "run_once", interrupt)
    with pytest.raises(KeyboardInterrupt):
        series.run_series(config)
    state = json.loads(
        (tmp_path / ".research-private/local-series/series.json").read_text()
    )
    assert state["status"] == "interrupted"
    assert state["cycles"][0]["status"] == "interrupted"
    assert state["champion"] is None


def test_pass_promotion_carries_fixed_card_base_and_expanded_parent(
    monkeypatch, tmp_path
):
    config = setup(monkeypatch, tmp_path)
    config["action_space"] = "pass"
    calls = []

    def run(config, deadline, parent, frozen):
        calls.append((config.copy(), parent))
        out = tmp_path / ".research-private" / config["namespace"]
        out.mkdir()
        for name in (
            "parent.json",
            "candidate.json",
            "reference.json",
            "card-base.json",
        ):
            (out / name).write_text(name)
        (out / "report.json").write_text(
            json.dumps({"eligibleForReview": len(calls) == 1, "statistics": {}})
        )
        return out

    monkeypatch.setattr(train_local, "run_once", run)
    series.run_series(config)
    assert [c[0]["pass_parent_active"] for c in calls] == [False, True, True]
    assert calls[1][1]["parent.json"].name == "candidate.json"
    assert calls[1][1]["card-base.json"] == calls[2][1]["card-base.json"]
