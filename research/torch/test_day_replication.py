"""Synthetic scheduling/receipt tests; no real development or final deals."""

from types import SimpleNamespace

import pytest

import replicate_day_development as stage
from test_day_curriculum_pipeline import write
from test_day_expanded_data import receipt


def setup(tmp_path, monkeypatch, selected=2):
    root, runtime, out = [tmp_path / name for name in ("root", "runtime", "out")]
    sources = {}
    for name in stage.CORE:
        path = runtime / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("source")
        sources[name] = stage.digest(path)
    write(runtime / "sources.json", sources)
    models, artifacts = [], {}
    for index in range(20):
        path = root / f"model-{index}.json"
        write(path, {"fixture": index})
        models.append({"kind": "neural", "path": str(path)})
        artifacts[str(path)] = stage.digest(path)
    prior = root / "expanded-learning"
    write(
        prior / "manifest.json",
        {"models": models, "artifacts": artifacts, "sources": sources},
    )
    write(prior / "status.json", {"status": "complete"})
    receipt(prior, 36296)
    monkeypatch.setattr(stage.time, "time", lambda: 100)
    monkeypatch.setattr(stage, "TRAINING_END", 10000)
    indices = [16, 17, 18, 19] + ([] if selected is None else [selected])

    def execute(command, _log, _deadline):
        assert command[2] == "--select"
        write(
            stage.Path(command[-1]),
            {
                "sourceManifestSHA256": stage.digest(prior / "manifest.json"),
                "replicationIndices": indices,
            },
        )

    monkeypatch.setattr(stage, "execute", execute)
    calls, closed = [], []

    class Bridge:
        child = SimpleNamespace(pid=123)

        def __init__(self, *_):
            pass

        def request(self, **request):
            calls.append(request)
            return {
                "models": [
                    [
                        {
                            "pair": pair,
                            "results": [
                                {"margin": 10, "win": 1, "rounds": 1, "moves": 100}
                            ]
                            * 2,
                        }
                        for pair in range(
                            request["pairStart"], request["pairStart"] + 128
                        )
                    ]
                ]
            }

        def close(self):
            closed.append(True)

    monkeypatch.setattr(stage, "Bridge", Bridge)
    return root, runtime, out, prior, calls, closed


@pytest.mark.parametrize("selected,count", [(None, 4), (2, 5)])
def test_complete_fixed_populations_and_shared_namespaces(
    tmp_path, monkeypatch, selected, count
):
    root, runtime, out, _, calls, closed = setup(tmp_path, monkeypatch, selected)
    stage.run(runtime, root, out, 16)
    status = stage.read(out / "status.json")
    manifest = stage.read(out / "manifest.json")
    assert status["status"] == "complete"
    assert len(status["completed"]) == count * 5
    assert len(calls) == count * 20
    assert sum(c["pairs"] * 2 for c in calls if c["mode"] == "match") == count * 4096
    assert sum(c["pairs"] * 2 for c in calls if c["mode"] == "round") == count * 1024
    assert {c["namespace"] for c in calls} == {
        f"{stage.NAMESPACE}:{s}" for s in stage.SCENARIOS
    }
    assert manifest["deadline"] == 5500
    assert manifest["bootstrap"]["confidence"] == 0.9875
    assert closed == [True]


def test_actual_receipt_runtime_and_model_changes_fail_before_pool(
    tmp_path, monkeypatch
):
    root, runtime, out, prior, calls, _ = setup(tmp_path, monkeypatch)
    receipt(prior, 1)
    with pytest.raises(ValueError, match="actual process exit"):
        stage.run(runtime, root, out, 16)
    receipt(prior, 36296)
    model = root / "model-0.json"
    model.write_text("changed")
    with pytest.raises(ValueError, match="artifact changed"):
        stage.run(runtime, root, out, 16)
    write(model, {"fixture": 0})
    (runtime / stage.CORE[0]).write_text("different source")
    with pytest.raises(ValueError, match="source changed"):
        stage.run(runtime, root, out, 16)
    assert not calls and not out.exists()


def test_cutoff_and_malformed_selection_never_open_deals(tmp_path, monkeypatch):
    root, runtime, out, _, calls, _ = setup(tmp_path, monkeypatch, selected=16)
    monkeypatch.setattr(stage, "TRAINING_END", 7299)
    with pytest.raises(ValueError, match="two hours"):
        stage.run(runtime, root, out, 16)
    assert not out.exists()
    monkeypatch.setattr(stage, "TRAINING_END", 10000)
    with pytest.raises(ValueError, match="selection"):
        stage.run(runtime, root, out, 16)
    assert stage.read(out / "status.json")["status"] == "failed"
    assert not calls


def test_incomplete_chunk_is_not_a_completed_study_and_closes_owned_pool(
    tmp_path, monkeypatch
):
    root, runtime, out, _, _, closed = setup(tmp_path, monkeypatch)
    monkeypatch.setattr(stage.Bridge, "request", lambda *_a, **_k: {"models": [[]]})
    with pytest.raises(ValueError, match="Incomplete replication chunk"):
        stage.run(runtime, root, out, 16)
    state = stage.read(out / "status.json")
    assert state["status"] == "failed" and not state["completed"]
    assert closed == [True]
