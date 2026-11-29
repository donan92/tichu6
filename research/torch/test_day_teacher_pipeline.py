"""Synthetic teacher pipeline gates and complete fixed counts."""

from types import SimpleNamespace

import pytest

import day_teacher_pipeline as stage
from test_day_curriculum_pipeline import write


def setup(tmp_path, monkeypatch):
    root, runtime, out = [tmp_path / name for name in ("root", "runtime", "out")]
    parent_path = root / "teacher.json"
    write(
        parent_path,
        {"featureVersion": "fixture", "mean": [0], "scale": [1], "layers": []},
    )
    parent_sha = stage.digest(parent_path)
    monkeypatch.setattr(stage, "PARENT_SHA256", parent_sha)
    parent = {
        "kind": "neural",
        "path": str(parent_path),
        "parameters": [0] * 9,
        "threshold": 10,
    }
    monkeypatch.setattr(
        stage, "references", lambda _: (parent, {str(parent_path): parent_sha})
    )
    monkeypatch.setattr(stage.time, "time", lambda: 100)
    monkeypatch.setattr(stage, "TRAINING_END", 1000)
    sources = {}
    for name in stage.PARENT_CORE:
        path = runtime / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("source")
        sources[name] = stage.digest(path)
    write(runtime / "sources.json", sources)
    write(root / "parent-data/status.json", {"status": "complete", "sources": sources})
    data_receipt = {"exitCode": 0, "outputs": {}}
    for split, count in (("train", 32768), ("validation", 4096)):
        directory = root / "parent-data" / split
        write(
            directory / "manifest.json",
            {
                "status": "complete",
                "games": count,
                "completedGames": count,
                "parentSHA256": parent_sha,
                "parentThreshold": 10,
            },
        )
        write(
            directory / "audit.json",
            {
                "passed": True,
                "manifestSHA256": stage.digest(directory / "manifest.json"),
            },
        )
        write(directory / "parent.json", stage.read(parent_path))
        data_receipt["outputs"][split] = {
            name: stage.digest(directory / name)
            for name in ("manifest.json", "audit.json")
        }
    write(root / "parent-data/exit-receipt.json", data_receipt)
    write(root / "declaration-calibration/manifest.json", {})
    write(root / "declaration-calibration/status.json", {"status": "complete"})
    receipt = root / "declaration-calibration/exit-receipt.json"
    write(
        receipt,
        {
            "exitCode": 0,
            "verifiedSession": 53036,
            **{
                name: stage.digest(receipt.parent / name)
                for name in ("manifest.json", "status.json")
            },
        },
    )
    return root, runtime, out, receipt, parent


def fitted(root, out, parent):
    fit = out / "fit"
    data = [
        stage.digest(root / "parent-data" / split / "manifest.json")
        for split in ("train", "validation")
    ]
    initial = stage.read(stage.Path(parent["path"]))
    write(fit / "initial-model.json", initial)
    write(
        fit / "initial-parity.json",
        {"modelSHA256": stage.digest(fit / "initial-model.json")},
    )
    write(
        fit / "status.json",
        {
            "status": "complete",
            "data": data,
            "parentSHA256": stage.PARENT_SHA256,
            "seeds": list(stage.SEEDS),
            "anchors": list(stage.ANCHORS),
            "snapshots": list(stage.SNAPSHOTS),
            "epochs": 4,
        },
    )
    for anchor in stage.ANCHORS:
        for seed in stage.SEEDS:
            for epoch in stage.SNAPSHOTS:
                stem = f"a{anchor}-{seed}-{epoch:02}"
                path = fit / f"model-{stem}.json"
                write(
                    path,
                    {
                        **initial,
                        "anchor": anchor,
                        "seed": seed,
                        "epoch": epoch,
                        "data": data,
                        "parentSHA256": stage.PARENT_SHA256,
                    },
                )
                write(fit / f"parity-{stem}.json", {"modelSHA256": stage.digest(path)})


def test_all_fit_parities_and_95_cells_execute_after_previous_exit(
    tmp_path, monkeypatch
):
    root, runtime, out, receipt, parent = setup(tmp_path, monkeypatch)
    phases, requests, closed, readiness = [], [], [], []
    ready = stage.previous_ready

    def previous_ready(*args):
        readiness.append(True)
        assert len(phases) == 20
        assert not requests
        return ready(*args)

    monkeypatch.setattr(stage, "previous_ready", previous_ready)

    def execute(command, log, deadline):
        phases.append(log.stem)
        assert deadline == 1000
        if log.stem == "fit":
            fitted(root, out, parent)

    class Bridge:
        def __init__(self, *_):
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
    stage.run(runtime, root, out, 16, receipt)
    assert readiness == [True] and closed == [True]
    assert len(phases) == 20 and len(requests) == 114
    assert sum(r["pairs"] * 2 for r in requests if r["mode"] == "match") == 19456
    assert sum(r["pairs"] * 2 for r in requests if r["mode"] == "round") == 9728
    status = stage.read(out / "status.json")
    assert status["status"] == "complete" and len(status["completed"]) == 95
    manifest = stage.read(out / "manifest.json")
    assert len(manifest["models"]) == 19
    assert [p["anchor"] for p in manifest["provenance"][:18]] == [0] * 6 + [1] * 6 + [
        4
    ] * 6


def test_wrong_initialization_or_normalization_cannot_enter_evaluation(
    tmp_path, monkeypatch
):
    root, _, out, _, parent = setup(tmp_path, monkeypatch)
    fitted(root, out, parent)
    stage.catalog(parent, out / "fit")
    path = out / "fit/initial-model.json"
    initial = stage.read(path)
    write(path, {**initial, "mean": [1]})
    with pytest.raises(ValueError, match="Initial teacher"):
        stage.catalog(parent, out / "fit")
    write(path, initial)
    path = out / f"fit/model-a0-{stage.SEEDS[0]}-01.json"
    model = stage.read(path)
    write(path, {**model, "scale": [2]})
    write(
        out / f"fit/parity-a0-{stage.SEEDS[0]}-01.json",
        {"modelSHA256": stage.digest(path)},
    )
    with pytest.raises(ValueError, match="normalization"):
        stage.catalog(parent, out / "fit")


def test_receipt_requires_real_success_and_unchanged_previous_outputs(
    tmp_path, monkeypatch
):
    root, _, _, receipt, _ = setup(tmp_path, monkeypatch)
    assert not stage.previous_ready(root, root / "missing.json")
    assert stage.previous_ready(root, receipt)
    evidence = stage.read(receipt)
    write(receipt, {**evidence, "exitCode": 1})
    with pytest.raises(ValueError, match="exit successfully"):
        stage.previous_ready(root, receipt)
    write(receipt, evidence)
    write(receipt.parent / "status.json", {"status": "running"})
    with pytest.raises(ValueError, match="changed"):
        stage.previous_ready(root, receipt)


def test_failed_fit_stops_before_actor_creation(tmp_path, monkeypatch):
    root, runtime, out, receipt, _ = setup(tmp_path, monkeypatch)

    def execute(*_):
        raise RuntimeError("synthetic fit failure")

    monkeypatch.setattr(stage, "execute", execute)
    monkeypatch.setattr(
        stage, "Bridge", lambda *_: pytest.fail("Pool launched before fit")
    )
    with pytest.raises(RuntimeError, match="fit failure"):
        stage.run(runtime, root, out, 16, receipt)
    assert stage.read(out / "status.json")["status"] == "failed"
