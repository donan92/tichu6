"""Synthetic complete-schedule and fail-closed gates; no actual game populations."""

from types import SimpleNamespace

import pytest

import day_expanded_pipeline as stage
import train_day_expanded as learner
from test_day_curriculum_pipeline import write
from test_day_expanded_data import receipt
from test_day_expanded_learning import manifests


def setup(tmp_path, monkeypatch):
    root, runtime, out = [tmp_path / name for name in ("root", "runtime", "out")]
    parent_path = root / "parent.json"
    write(
        parent_path,
        {"featureVersion": "fixture", "mean": [0], "scale": [1], "layers": []},
    )
    checksum = stage.digest(parent_path)
    monkeypatch.setattr(stage, "PARENT_SHA256", checksum)
    monkeypatch.setattr(learner, "PARENT_SHA256", checksum)
    parent = {
        "kind": "neural",
        "path": str(parent_path),
        "parameters": [0] * 9,
        "threshold": 10,
    }
    retained = [parent]
    for index in (4, 10):
        path = root / f"warm-{index}.json"
        write(path, stage.read(parent_path))
        retained.append({**parent, "path": str(path)})
    retained.append({**parent, "declarations": {"large": 3.5, "small": 7}})
    provenance = [
        {"kind": "retained-natural", "scaleIndex": 16},
        {"kind": "retained-warm", "teacherIndex": 4},
        {"kind": "retained-warm", "teacherIndex": 10},
        {"kind": "retained-calibration", "calibrationIndex": 1},
    ]
    artifacts = {m["path"]: stage.digest(stage.Path(m["path"])) for m in retained}
    monkeypatch.setattr(
        stage, "fixed_references", lambda _: (retained, provenance, artifacts.copy())
    )
    monkeypatch.setattr(stage, "engineering_ready", lambda *_: {})
    sources = {}
    for name in (*stage.PARENT_CORE, "research/day-program/declaration-policy.js"):
        path = runtime / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("source")
        sources[name] = stage.digest(path)
    write(runtime / "sources.json", sources)
    data = root / "expanded-parent-v2"
    data.mkdir()
    manifests(data)
    write(data / "manifest.json", {"counts": [327680, 40960], "sources": sources})
    write(
        data / "status.json",
        {
            "status": "complete",
            "mode": "collect",
            "phases": [
                {"phase": p, "returncode": 0}
                for p in (
                    "generate-train",
                    "audit-train",
                    "generate-validation",
                    "audit-validation",
                )
            ],
            "completedArtifacts": {
                f"{split}/{name}": stage.digest(data / split / name)
                for split in ("train", "validation")
                for name in ("manifest.json", "audit.json")
            },
        },
    )
    receipt(data, 32634)
    monkeypatch.setattr(stage.time, "time", lambda: 100)
    monkeypatch.setattr(stage, "TRAINING_END", 1000)
    return root, runtime, out, parent, sources


def fitted(root, out, parent):
    fit = out / "fit"
    original = stage.read(stage.Path(parent["path"]))
    data = [
        stage.digest(root / "expanded-parent-v2" / split / "manifest.json")
        for split in ("train", "validation")
    ]
    write(fit / "initial-model.json", original)
    write(
        fit / "initial-parity.json",
        {"modelSHA256": stage.digest(fit / "initial-model.json")},
    )
    write(
        fit / "status.json",
        {
            "status": "complete",
            "engineering": False,
            "schedule": learner.schedule(),
            "rates": stage.RATES,
            "anchors": stage.ANCHORS,
            "parentSHA256": stage.PARENT_SHA256,
            "history": [{}] * 16,
            "initialParameterEquality": True,
            "data": data,
        },
    )
    for rate_index, rate in enumerate(stage.RATES):
        for anchor in stage.ANCHORS:
            for seed in stage.schedule()["seeds"]:
                for epoch in stage.schedule()["snapshots"]:
                    name = stage.stem(rate_index, anchor, seed, epoch)
                    path = fit / f"model-{name}.json"
                    write(
                        path,
                        {
                            **original,
                            "rateIndex": rate_index,
                            "rate": rate,
                            "anchor": anchor,
                            "seed": seed,
                            "epoch": epoch,
                            "engineering": False,
                            "parentSHA256": stage.PARENT_SHA256,
                            "data": data,
                        },
                    )
                    write(
                        fit / f"parity-{name}.json", {"modelSHA256": stage.digest(path)}
                    )


def test_data_receipt_is_mandatory_and_all_sealed_outputs_are_checked(
    tmp_path, monkeypatch
):
    root, _, _, _, sources = setup(tmp_path, monkeypatch)
    data = root / "expanded-parent-v2"
    path = data / "exit-receipt.json"
    raw = path.read_bytes()
    path.unlink()
    assert stage.data_ready(root, sources) is None
    path.write_bytes(raw)
    assert len(stage.data_ready(root, sources)) == 7
    manifest = data / "train/manifest.json"
    manifest.write_text(manifest.read_text() + " ")
    with pytest.raises(ValueError):
        stage.data_ready(root, sources)


@pytest.mark.parametrize("mutation", ["failed", "count", "source", "phase"])
def test_wrong_data_never_opens_learner_or_actor(tmp_path, monkeypatch, mutation):
    root, runtime, out, _, _sources = setup(tmp_path, monkeypatch)
    data = root / "expanded-parent-v2"
    if mutation in ("failed", "phase"):
        state = stage.read(data / "status.json")
        if mutation == "failed":
            state["status"] = "failed"
        else:
            state["phases"].pop()
        write(data / "status.json", state)
    else:
        manifest = stage.read(data / "manifest.json")
        if mutation == "count":
            manifest["counts"][0] -= 1
        else:
            manifest["sources"][stage.PARENT_CORE[0]] = "different"
        write(data / "manifest.json", manifest)
    receipt(data, 32634)
    monkeypatch.setattr(stage, "execute", lambda *_: pytest.fail("started learner"))
    monkeypatch.setattr(stage, "Bridge", lambda *_: pytest.fail("started actor"))
    with pytest.raises(ValueError):
        stage.run(runtime, root, out, 16)
    assert stage.read(out / "status.json")["status"] == "failed"


def test_actual_exit_gate_precedes_all_18_phases_and_100_cells(tmp_path, monkeypatch):
    root, runtime, out, parent, _ = setup(tmp_path, monkeypatch)
    path = root / "expanded-parent-v2/exit-receipt.json"
    raw = path.read_bytes()
    path.unlink()
    phases, requests, closed, waits = [], [], [], []

    def sleep(seconds):
        assert seconds == 10 and not phases and not requests
        waits.append(True)
        path.write_bytes(raw)

    monkeypatch.setattr(stage.time, "sleep", sleep)

    def execute(_command, log, deadline):
        assert deadline == 1000
        phases.append(log.stem)
        if log.stem == "fit":
            fitted(root, out, parent)

    class Bridge:
        def __init__(self, *_):
            assert len(phases) == 18
            self.child = SimpleNamespace(pid=42)

        def request(self, **request):
            requests.append(request)
            return {
                "models": [
                    [
                        {
                            "pair": i,
                            "results": [
                                {"margin": 10, "win": 1, "rounds": 1, "moves": 5},
                                {"margin": -10, "win": 0, "rounds": 1, "moves": 5},
                            ],
                        }
                        for i in range(
                            request["pairStart"],
                            request["pairStart"] + request["pairs"],
                        )
                    ]
                ]
            }

        def close(self):
            closed.append(True)

    monkeypatch.setattr(stage, "execute", execute)
    monkeypatch.setattr(stage, "Bridge", Bridge)
    stage.run(runtime, root, out, 16)
    assert waits == [True] and closed == [True]
    assert len(requests) == 120
    assert sum(r["pairs"] * 2 for r in requests if r["mode"] == "match") == 20480
    assert sum(r["pairs"] * 2 for r in requests if r["mode"] == "round") == 10240
    state = stage.read(out / "status.json")
    assert state["status"] == "complete" and len(state["completed"]) == 100
    assert all(
        r["namespace"].startswith("day-expanded-learning-20261129-v1:")
        for r in requests
    )
    assert len(stage.read(out / "manifest.json")["models"]) == 20


def test_wrong_snapshot_and_failed_parity_cannot_start_evaluation(
    tmp_path, monkeypatch
):
    root, runtime, out, parent, _ = setup(tmp_path, monkeypatch)
    fitted(root, out, parent)
    stage.catalog(root, out / "fit")
    path = out / f"fit/model-{stage.stem(0, 0, 202611305, 1)}.json"
    model = stage.read(path)
    write(path, {**model, "rate": 0.001})
    with pytest.raises(ValueError, match="snapshot"):
        stage.catalog(root, out / "fit")
    calls = []
    runout = out.parent / "another"

    def execute(_command, log, _deadline):
        calls.append(log.stem)
        if log.stem == "fit":
            fitted(root, runout, parent)
        else:
            raise RuntimeError("parity failed")

    monkeypatch.setattr(stage, "execute", execute)
    monkeypatch.setattr(stage, "Bridge", lambda *_: pytest.fail("started actor"))
    with pytest.raises(RuntimeError, match="parity failed"):
        stage.run(runtime, root, runout, 16)
    assert calls == ["fit", "parity-initial"]


def test_engineering_gate_rejects_stale_source_missing_rows_and_failed_process(
    tmp_path,
):
    runtime = tmp_path / "runtime-expanded-learner-engineering"
    sources = {}
    for name in (
        *stage.PARENT_CORE,
        "research/torch/train_day_expanded.py",
        "research/torch/day_tensor_memory.py",
        "research/torch/train_day_teacher.py",
        "research/torch/train_day_choice.py",
    ):
        path = runtime / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("source")
        sources[name] = stage.digest(path)
    write(runtime / "sources.json", sources)
    directory = tmp_path / "expanded-engineering-fit"
    write(
        directory / "status.json",
        {"status": "complete", "engineering": True, "history": [{}] * 8},
    )
    names = ["initial"] + [
        stage.stem(i, a, seed, 1)
        for i in range(2)
        for a in (0, 1)
        for seed in stage.schedule(True)["seeds"]
    ]
    checks = []
    for name in names:
        path = directory / (
            "initial-model.json" if name == "initial" else f"model-{name}.json"
        )
        write(path, {"fixture": name})
        checks.append(
            {
                "name": name,
                "result": {
                    "passed": True,
                    "rows": 128,
                    "modelSHA256": stage.digest(path),
                },
            }
        )
    report = {
        "runtimeSourcesSHA256": stage.digest(runtime / "sources.json"),
        "parities": checks,
    }

    def seal():
        write(directory / "verification.json", report)
        write(
            directory / "exit-receipt.json",
            {
                "verifiedFitSession": 42200,
                "verifiedParitySession": 86553,
                "exitCode": 0,
                **{
                    n: stage.digest(directory / n)
                    for n in ("status.json", "verification.json")
                },
            },
        )

    seal()
    assert len(stage.engineering_ready(tmp_path, sources)) == 12
    with pytest.raises(ValueError, match="Learner differs"):
        stage.engineering_ready(
            tmp_path, {**sources, "research/torch/train_day_expanded.py": "changed"}
        )
    report["parities"][0]["result"]["rows"] = 127
    seal()
    with pytest.raises(ValueError, match="Invalid expanded engineering parity"):
        stage.engineering_ready(tmp_path, sources)
    receipt_file = directory / "exit-receipt.json"
    write(receipt_file, {**stage.read(receipt_file), "exitCode": 1})
    with pytest.raises(ValueError, match="actual success"):
        stage.engineering_ready(tmp_path, sources)
