"""Opt-in evaluator routing and zero-reserve inference compatibility."""

import asyncio
import base64
import json
from pathlib import Path
from unittest.mock import AsyncMock

import numpy as np
import pytest
import torch

import counterfactual_eval as ce
from bomb_model import load_bomb_student
from structure_model import StructureStudent, load_structure_student
from test_counterfactual_eval import fake_server, result


@pytest.fixture
def calibrated(tmp_path):
    base = StructureStudent("structure-feature")
    with torch.no_grad():
        for value in base.parameters():
            value.zero_()
        base.residual_weight.fill_(-0.75)
    path = tmp_path / "calibrated.pt"
    torch.save({"student": base.state_dict(), "featureMode": "structure-feature"}, path)
    return path


def encode(rows):
    return base64.b64encode(np.asarray(rows, dtype="<f4").tobytes()).decode()


def test_reserve_predict_is_opt_in_and_preserves_calibrated_scorer(
    calibrated, tmp_path
):
    previous = load_structure_student(calibrated, "structure-feature")
    control = load_bomb_student(calibrated, "bomb-control")
    rows = np.zeros((3, 223), dtype="<f4")
    rows[:, 221] = (0.5, 0, 0.25)
    rows[:, 222] = (1, 0, 1)
    assert (
        ce.predict(previous, encode(rows[:, :222]), structure=True)
        == ce.predict(control, encode(rows), reserve=True)
        == {"index": 1}
    )
    candidate = load_bomb_student(calibrated, "bomb-feature")
    with torch.no_grad():
        candidate.reserve_weight.fill_(0.5)
    artifact = tmp_path / "candidate.pt"
    torch.save(
        {"student": candidate.state_dict(), "featureMode": "bomb-feature"}, artifact
    )
    loaded = load_bomb_student(artifact, "bomb-feature")
    assert ce.predict(loaded, encode(rows), reserve=True) == {"index": 2}
    assert all(not parameter.requires_grad for parameter in loaded.parameters())
    with pytest.raises(ValueError, match="mutually exclusive"):
        ce.predict(loaded, encode(rows), structure=True, reserve=True)
    with pytest.raises(ValueError, match="payload"):
        ce.predict(loaded, encode(rows[:, :222]), reserve=True)
    rows[0, -1] = 0.5
    with pytest.raises(ValueError, match="values"):
        ce.predict(loaded, encode(rows), reserve=True)
    with pytest.raises(ValueError, match="mode"):
        load_bomb_student(artifact, "bomb-control")


@pytest.mark.parametrize(
    "modes", [{}, {"initial": "structure-feature"}, [], {"other": "bomb-control"}]
)
def test_invalid_reserve_modes_rejected_before_output(tmp_path, modes):
    with pytest.raises(ValueError, match="explicit mode"):
        asyncio.run(
            ce.evaluate(
                tmp_path / "out",
                {"initial": Path("unused")},
                "fresh-reserve",
                2,
                "node",
                reserve_modes=modes,
            )
        )
    assert not (tmp_path / "out").exists()


def test_mutually_exclusive_modes_rejected_before_output(tmp_path):
    with pytest.raises(ValueError, match="mutually exclusive"):
        asyncio.run(
            ce.evaluate(
                tmp_path / "out",
                {"initial": Path("unused")},
                "fresh-reserve",
                2,
                "node",
                structure_modes={"initial": "structure-feature"},
                reserve_modes={"initial": "bomb-control"},
            )
        )
    assert not (tmp_path / "out").exists()


def test_reserve_evaluation_binds_actor_sources_modes_and_completed_resume(
    calibrated, tmp_path, monkeypatch
):
    fake_server(monkeypatch)
    commands = []

    class Process:
        returncode = None

        async def wait(self):
            return self.returncode

        def terminate(self):
            self.returncode = 0

    async def launch(*command, **kwargs):
        commands.append(command)
        return Process()

    async def finish(state, processes, failures, timeout):
        while state.completed < len(state.tasks):
            task = state.assign("actor")
            assert task["teacherReference"] == (task["model"] == "teacher-reference")
            state.accept("actor", result(task))

    monkeypatch.setattr(ce.asyncio, "create_subprocess_exec", launch)
    monkeypatch.setattr(ce, "wait_for_actors", finish)
    monkeypatch.setattr(ce.subprocess, "check_output", lambda *a, **kw: "v26.10.0")
    monkeypatch.setattr(ce.shutil, "which", lambda value: "/node")
    out = tmp_path / "evaluation"
    weights = {"initial": calibrated, "control": calibrated}
    modes = {"initial": "bomb-control", "control": "bomb-control"}
    report = asyncio.run(
        ce.evaluate(
            out,
            weights,
            "fresh-reserve",
            7,
            "node",
            actors=1,
            reserve_modes=modes,
            teacher_reference=True,
        )
    )
    assert report["complete"]
    assert commands[0][1] == "research/torch/bomb-actor.mjs"
    manifest = json.loads((out / "evaluation-manifest.json").read_text())
    assert manifest["reserveModes"] == modes and "structureModes" not in manifest
    assert manifest["teacherReference"] and not manifest["training"]
    assert set(ce.BOMB_SOURCES) <= set(manifest["sourceHashes"])
    assert set(ce.STRUCTURE_SOURCES) <= set(manifest["sourceHashes"])
    assert report["results"]["initial"] == report["results"]["control"]
    again = asyncio.run(
        ce.evaluate(
            out,
            weights,
            "fresh-reserve",
            7,
            "node",
            actors=1,
            reserve_modes=modes,
            teacher_reference=True,
        )
    )
    assert again == report and len(commands) == 1
    with pytest.raises(ValueError, match="manifest changed"):
        asyncio.run(
            ce.evaluate(
                out,
                weights,
                "fresh-reserve",
                7,
                "node",
                actors=1,
                reserve_modes={**modes, "control": "bomb-feature"},
                teacher_reference=True,
            )
        )


def test_undeclared_artifact_is_rejected_before_actor_spawn(
    calibrated, tmp_path, monkeypatch
):
    bad = tmp_path / "bad.pt"
    saved = torch.load(calibrated, weights_only=True)
    saved.pop("featureMode")
    torch.save(saved, bad)
    spawn = AsyncMock()
    monkeypatch.setattr(ce.asyncio, "create_subprocess_exec", spawn)
    monkeypatch.setattr(ce.subprocess, "check_output", lambda *a, **kw: "v26.10.0")
    monkeypatch.setattr(ce.shutil, "which", lambda value: "/node")
    with pytest.raises(ValueError, match="declaration"):
        asyncio.run(
            ce.evaluate(
                tmp_path / "bad-eval",
                {"initial": bad},
                "fresh-reserve",
                2,
                "node",
                reserve_modes={"initial": "bomb-control"},
            )
        )
    spawn.assert_not_called()
