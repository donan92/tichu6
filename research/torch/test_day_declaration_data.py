import json
from pathlib import Path

import pytest

import generate_day_declarations as stage


def test_fixed_data_plan_keeps_namespaces_and_audits_separate():
    plan = stage.commands(Path("/runtime"), Path("/ref"), Path("/out"), 16, 100)
    assert [name for name, _ in plan] == [
        "generate-train",
        "audit-train",
        "coverage-train",
        "generate-validation",
        "audit-validation",
        "coverage-validation",
    ]
    for index, games in ((0, "32768"), (3, "4096")):
        command = plan[index][1]
        assert command[command.index("--games") + 1] == games
        assert command[command.index("--actors") + 1] == "16"
        assert command[command.index("--curriculum") + 1] == "declaration-v1"
        assert "fit" not in command
    assert (
        plan[0][1][plan[0][1].index("--namespace") + 1]
        != plan[3][1][plan[3][1].index("--namespace") + 1]
    )


def setup(tmp_path, monkeypatch):
    runtime, root, out = [tmp_path / name for name in ("runtime", "root", "out")]
    runtime.mkdir()
    (runtime / "sources.json").write_text("{}")
    (root / "neural-scale").mkdir(parents=True)
    (root / "neural-scale/reference.json").write_text('{"parameters": []}')
    monkeypatch.setattr(stage.time, "time", lambda: 100)
    monkeypatch.setattr(stage, "TRAINING_END", 1000)
    return runtime, root, out


def test_wait_then_generate_only_and_record_every_phase(tmp_path, monkeypatch):
    runtime, root, out = setup(tmp_path, monkeypatch)
    readiness = iter((False, True))
    monkeypatch.setattr(stage, "dependencies_ready", lambda *a: next(readiness))
    sleeps, calls = [], []
    monkeypatch.setattr(stage.time, "sleep", sleeps.append)

    class Process:
        pid = 42

        def __init__(self, command, **kwargs):
            calls.append(command)

        def wait(self, timeout):
            assert 0 < timeout <= 900
            return 0

    monkeypatch.setattr(stage.subprocess, "Popen", Process)
    stage.run(runtime, root, out, 16, 123)
    state = json.loads((out / "status.json").read_text())
    assert sleeps == [10]
    assert state["status"] == "complete" and len(calls) == len(state["phases"]) == 6
    assert state["deadline"] == 1000
    assert state["dependency"] == {"scale-development": 123}
    with pytest.raises(FileExistsError):
        stage.run(runtime, root, out, 16, 123)


def test_failure_is_recorded_and_no_later_phase_runs(tmp_path, monkeypatch):
    runtime, root, out = setup(tmp_path, monkeypatch)
    monkeypatch.setattr(stage, "dependencies_ready", lambda *a: True)

    class Process:
        pid = 42

        def __init__(self, *args, **kwargs):
            pass

        def wait(self, timeout):
            return 7

    monkeypatch.setattr(stage.subprocess, "Popen", Process)
    with pytest.raises(RuntimeError, match="generate-train exited 7"):
        stage.run(runtime, root, out, 16, 123)
    state = json.loads((out / "status.json").read_text())
    assert state["status"] == "failed" and len(state["phases"]) == 1


def test_expired_wait_does_not_launch_actors(tmp_path, monkeypatch):
    runtime, root, out = setup(tmp_path, monkeypatch)
    monkeypatch.setattr(stage, "TRAINING_END", 100)
    monkeypatch.setattr(stage, "dependencies_ready", lambda *a: False)
    with pytest.raises(TimeoutError, match="cutoff"):
        stage.run(runtime, root, out, 16, 123)
    assert json.loads((out / "status.json").read_text())["status"] == "failed"
