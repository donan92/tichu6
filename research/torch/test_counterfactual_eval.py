import asyncio
import base64
import copy
import json
from pathlib import Path
from unittest.mock import AsyncMock

import numpy as np
import pytest
import torch

import counterfactual_eval as ce
from models import FEATURES, model


def manifest():
    return {
        "weights": {"initial": {"hash": "unchanged"}},
        "namespace": "audit-dev",
        "pairs": 2,
    }


def state(path):
    path.mkdir(exist_ok=True)
    return ce.EvaluationState(
        path, manifest(), ce.build_tasks(["initial"], "audit-dev", 2)
    )


def result(task, delta=None):
    return {
        "type": "result",
        "task": task["id"],
        "delta": delta or [100, -100],
        "moves": 2,
        "behavior": {k: 0 for k in ce.COUNTERS},
        "firstOut": True,
        "callScenario": ce.CALL_SCENARIOS[task["seed"] % len(ce.CALL_SCENARIOS)],
        "rows": None,
        "targets": [],
    }


def test_matched_task_indexing_and_no_training():
    tasks = ce.build_tasks(["relative", "initial"], "fresh-dev", 7)
    assert len(tasks) == 28
    assert all(t["kind"] == "evaluation" and t["behaviorMetrics"] for t in tasks)
    for first, second in zip(tasks[:14], tasks[14:], strict=True):
        for key in [
            "namespace",
            "seed",
            "modelTeam",
            "opponent",
            "index",
            "callScenarios",
        ]:
            assert first[key] == second[key]
    assert {t["opponent"] for t in tasks} == {"baseline", "production", "calls"}
    assert {t["seed"] % 7 for t in tasks} == set(range(7))


def test_partial_resume_stable_indexing_and_complete_report(tmp_path):
    s = state(tmp_path)
    a, b = s.assign("a"), s.assign("b")
    s.accept("b", result(b))
    # An interrupted earlier-index task is replayed; completed index is retained.
    resumed = state(tmp_path)
    assert resumed.assign("new")["id"] == a["id"]
    resumed.accept("new", result(a))
    while resumed.completed != len(resumed.tasks):
        task = resumed.assign("new")
        resumed.accept("new", result(task))
    report = resumed.report()
    assert report["results"] == {"initial": [200, -200, 200, -200]}
    assert report["reports"]["initial"]["pairs"] == 2
    assert report["kind"] == "development-inference-only"
    assert resumed.assign("new") == {"stop": True}
    assert not list(tmp_path.glob("*final*"))
    assert state(tmp_path).report() == report


def test_changed_manifest_and_corrupt_snapshot_rejected(tmp_path):
    s = state(tmp_path)
    task = s.assign("actor")
    s.accept("actor", result(task))
    different = manifest()
    different["weights"]["initial"]["hash"] = "modified"
    with pytest.raises(ValueError, match="manifest changed"):
        ce.EvaluationState(tmp_path, different, s.tasks)
    path = tmp_path / "evaluation-snapshot.json"
    saved = json.loads(path.read_text())
    saved["snapshot"]["records"][0]["delta"] = [999, 0]
    path.write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="checksum"):
        state(tmp_path)


def test_snapshot_wrong_index_even_with_valid_checksum_rejected(tmp_path):
    s = state(tmp_path)
    t = s.assign("a")
    s.accept("a", result(t))
    path = tmp_path / "evaluation-snapshot.json"
    saved = json.loads(path.read_text())
    saved["snapshot"]["records"][1] = saved["snapshot"]["records"][0]
    saved["hash"] = ce.checksum(saved["snapshot"])
    path.write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="ownership"):
        state(tmp_path)


def test_ownership_invalid_result_and_duplicate_writer(tmp_path):
    s = state(tmp_path)
    t = s.assign("a")
    with pytest.raises(ValueError, match="busy"):
        s.assign("a")
    with pytest.raises(ValueError, match="no owned task"):
        s.accept("b", result(t))
    bad = result(t)
    bad["delta"] = [float("nan"), 0]
    with pytest.raises(ValueError, match="reward"):
        s.accept("a", bad)
    assert s.completed == 0
    bad = result(t)
    bad["behavior"]["plays"] = 1
    with pytest.raises(ValueError, match="Inconsistent"):
        s.accept("a", bad)
    bad = result(t)
    bad["rows"] = "training-leak"
    with pytest.raises(ValueError, match="training examples"):
        s.accept("a", bad)
    s.accept("a", result(t))
    with pytest.raises(ValueError, match="no owned task"):
        s.accept("a", result(t))
    with (
        ce.output_lock(tmp_path),
        pytest.raises(ValueError, match="Another evaluator"),
        ce.output_lock(tmp_path),
    ):
        pass


def test_inference_only_accepts_both_weight_formats_and_rejects_bad_weights(tmp_path):
    student = model(False)
    before = copy.deepcopy(student.state_dict())
    for envelope in [{"student": before}, {"models": {"student": before}}]:
        path = tmp_path / "weights.pt"
        torch.save(envelope, path)
        net = ce.load_student(path)
        rows = np.zeros((3, FEATURES), dtype="<f4")
        answer = ce.predict(net, base64.b64encode(rows.tobytes()).decode())
        assert 0 <= answer["index"] < 3
        assert not net.training
        assert all(not p.requires_grad and p.grad is None for p in net.parameters())
        assert all(torch.equal(v, before[k]) for k, v in net.state_dict().items())
    bad = copy.deepcopy(before)
    bad["0.weight"][0, 0] = float("nan")
    torch.save({"student": bad}, path)
    with pytest.raises(ValueError, match="Nonfinite"):
        ce.load_student(path)


@pytest.mark.parametrize(
    "namespace", ["sealed-final", "independent-test", "holdout-1", ""]
)
def test_final_namespace_rejected(tmp_path, namespace):
    with pytest.raises(ValueError, match="non-final"):
        asyncio.run(
            ce.evaluate(tmp_path, {"initial": Path("unused")}, namespace, 2, "node")
        )


def fake_server(monkeypatch, closed_check=None):
    class Server:
        async def wait_closed(self):
            if closed_check is not None:
                assert closed_check(), (
                    "Clients must stop before awaiting server closure"
                )

        def close(self):
            pass

    async def start(callback, *, path, limit):
        Path(path).touch()
        return Server()

    monkeypatch.setattr(ce.asyncio, "start_unix_server", start)


def test_zero_exit_actor_before_completion_is_failure(tmp_path, monkeypatch):
    fake_server(monkeypatch)
    path = tmp_path / "model.pt"
    torch.save({"student": model(False).state_dict()}, path)

    class Exited:
        returncode = 0
        wait = AsyncMock(return_value=0)

    monkeypatch.setattr(
        ce.asyncio, "create_subprocess_exec", AsyncMock(return_value=Exited())
    )
    monkeypatch.setattr(
        ce.subprocess, "check_output", lambda *args, **kwargs: "v26.10.0"
    )
    monkeypatch.setattr(ce.shutil, "which", lambda value: "/node")
    with pytest.raises(RuntimeError, match="Actor exited"):
        asyncio.run(
            ce.evaluate(tmp_path / "out", {"initial": path}, "fresh-dev", 2, "/node")
        )
    assert not (tmp_path / "out/evaluation-report.json").exists()


def test_idle_actor_timeout_is_bounded(tmp_path, monkeypatch):
    processes = []
    fake_server(monkeypatch, lambda: all(p.returncode is not None for p in processes))
    path = tmp_path / "model.pt"
    torch.save({"student": model(False).state_dict()}, path)

    class Idle:
        returncode = None
        wait = AsyncMock(return_value=0)

        def terminate(self):
            self.returncode = -15

    def spawn(*args, **kwargs):
        process = Idle()
        processes.append(process)
        return process

    monkeypatch.setattr(
        ce.asyncio, "create_subprocess_exec", AsyncMock(side_effect=spawn)
    )
    monkeypatch.setattr(
        ce.subprocess, "check_output", lambda *args, **kwargs: "v26.10.0"
    )
    monkeypatch.setattr(ce.shutil, "which", lambda value: "/node")
    with pytest.raises(TimeoutError, match="bounded timeout"):
        asyncio.run(
            ce.evaluate(
                tmp_path / "out", {"initial": path}, "fresh-dev", 2, "/node", timeout=1
            )
        )


def test_waits_when_work_is_assigned_but_results_are_pending(tmp_path):
    s = state(tmp_path)
    for index in range(len(s.tasks)):
        s.assign(index)
    assert s.assign("idle-worker") == {"wait": True}
    assert s.completed == 0


def test_normal_exit_when_last_result_arrives_during_poll(monkeypatch):
    class State:
        completed = 0
        tasks = (1,)

    class Process:
        returncode = None

    state, process = State(), Process()

    async def finish_during_sleep(seconds):
        state.completed = 1
        process.returncode = 0

    monkeypatch.setattr(ce.asyncio, "sleep", finish_during_sleep)
    asyncio.run(ce.wait_for_actors(state, [process], [], 10))
