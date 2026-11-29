import hashlib
import json

import pytest

import generate_day_parent as stage


def setup(tmp_path, monkeypatch):
    runtime, root, out = [tmp_path / name for name in ("runtime", "root", "out")]
    runtime.mkdir()
    (runtime / "sources.json").write_text("{}")
    (root / "neural-scale/fit").mkdir(parents=True)
    parent = root / "neural-scale/fit/model-202611296-04.json"
    parent.write_bytes(b"test-parent")
    (root / "neural-scale/reference.json").write_text('{"parameters": [1]}')
    (root / "scale-development").mkdir()
    (root / "scale-development/manifest.json").write_text(
        json.dumps(
            {
                "models": [{}] * 16 + [{"threshold": 10, "parameters": [1]}],
            }
        )
    )
    monkeypatch.setattr(
        stage, "PARENT_SHA256", hashlib.sha256(parent.read_bytes()).hexdigest()
    )
    monkeypatch.setattr(stage.time, "time", lambda: 100)
    monkeypatch.setattr(stage, "TRAINING_END", 1000)
    return runtime, root, out


def test_registered_parent_data_counts_namespaces_and_actual_exit_gates(
    tmp_path, monkeypatch
):
    runtime, root, out = setup(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(stage, "execute", lambda *args: calls.append(args))
    stage.run(runtime, root, out, 16)
    assert len(calls) == 4
    for index, games, namespace in (
        (0, "32768", "day-parent-TRAIN-20261129-v1"),
        (2, "4096", "day-parent-validation-20261129-v1"),
    ):
        command, _, deadline = calls[index]
        assert command[command.index("--games") + 1] == games
        assert command[command.index("--namespace") + 1] == namespace
        assert command[command.index("--parent-threshold") + 1] == "10"
        assert deadline == 1000
        assert "--curriculum" not in command
    state = json.loads((out / "status.json").read_text())
    assert state["status"] == "complete"
    assert len(state["phases"]) == 4
    with pytest.raises(FileExistsError):
        stage.run(runtime, root, out, 16)


@pytest.mark.parametrize("failure", ["child", "artifact", "runtime"])
def test_data_failure_or_mutation_stops_all_following_phases(
    tmp_path, monkeypatch, failure
):
    runtime, root, out = setup(tmp_path, monkeypatch)
    calls = []

    def execute(*args):
        calls.append(args)
        if failure == "child":
            raise RuntimeError("child failed")
        if failure == "artifact":
            (out / "parent.json").write_bytes(b"changed")
        else:
            (runtime / "changed.js").write_bytes(b"changed")
            (runtime / "sources.json").write_text('{"changed.js": "bad"}')

    monkeypatch.setattr(stage, "execute", execute)
    with pytest.raises((RuntimeError, ValueError)):
        stage.run(runtime, root, out, 16)
    assert len(calls) == 1
    assert json.loads((out / "status.json").read_text())["status"] == "failed"


def test_parent_identity_and_time_are_checked_before_any_actor(tmp_path, monkeypatch):
    runtime, root, out = setup(tmp_path, monkeypatch)
    monkeypatch.setattr(stage, "execute", lambda *args: pytest.fail("unexpected actor"))
    monkeypatch.setattr(stage, "TRAINING_END", 100)
    with pytest.raises(TimeoutError):
        stage.run(runtime, root, out, 16)
    assert not out.exists()
    monkeypatch.setattr(stage, "TRAINING_END", 1000)
    monkeypatch.setattr(stage, "PARENT_SHA256", "changed")
    with pytest.raises(ValueError, match="parent changed"):
        stage.run(runtime, root, out, 16)
    assert not out.exists()
