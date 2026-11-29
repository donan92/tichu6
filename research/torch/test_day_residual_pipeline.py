import pytest

import day_residual_pipeline as stage
from test_day_curriculum_pipeline import fixture as parent_fixture
from test_day_curriculum_pipeline import write


def fitted(fit):
    data = ["train-hash", "validation-hash"]
    write(fit / "status.json", {"status": "complete", "data": data})
    for seed in stage.SEEDS:
        for epoch in stage.SNAPSHOTS:
            stem = f"{seed}-{epoch:02}"
            path = fit / f"model-{stem}.json"
            write(path, {"seed": seed, "epoch": epoch, "data": data})
            write(fit / f"parity-{stem}.json", {"modelSHA256": stage.digest(path)})


def setup(tmp_path, monkeypatch):
    runtime, root, out = [tmp_path / n for n in ("runtime", "root", "out")]
    parent_fixture(root)
    sources = {}
    for name in stage.CORE:
        path = runtime / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("source")
        sources[name] = stage.digest(path)
    write(runtime / "sources.json", sources)
    receipt = root / "data-exit.json"
    evidence = {"exitCode": 0, "outputs": {}}
    for split, purpose in (("train", "training"), ("validation", "validation")):
        directory = root / "residual-data" / split
        write(
            directory / "manifest.json",
            {
                "status": "complete",
                "sources": sources,
                "config": {
                    "purpose": purpose,
                    "variedContext": True,
                    "modelSHA256": stage.digest(root / "reference-16.json"),
                },
            },
        )
        write(
            directory / "audit.json",
            {
                "passed": True,
                "manifestSHA256": stage.digest(directory / "manifest.json"),
            },
        )
        evidence["outputs"][split] = {
            n: stage.digest(directory / n) for n in ("manifest.json", "audit.json")
        }
    write(receipt, evidence)
    monkeypatch.setattr(stage.time, "time", lambda: 100)
    monkeypatch.setattr(stage, "TRAINING_END", 1000)
    return runtime, root, out, receipt


def test_catalog_all_residual_snapshots_and_fixed_parent(tmp_path):
    parent_fixture(tmp_path)
    fit = tmp_path / "fit"
    fitted(fit)
    models, provenance, _ = stage.catalog(tmp_path, fit)
    assert len(models) == len(provenance) == 17
    assert [(p["seed"], p["epoch"], p["threshold"]) for p in provenance[:16]] == [
        (s, e, t) for s in stage.SEEDS for e in stage.SNAPSHOTS for t in (20, 40)
    ]
    assert all(m["parentPath"] == models[16]["path"] for m in models[:16])
    path = fit / f"model-{stage.SEEDS[0]}-01.json"
    value = stage.read(path)
    value["changedWeight"] = True
    write(path, value)
    with pytest.raises(ValueError, match="portability"):
        stage.catalog(tmp_path, fit)


def test_exit_receipt_prevents_early_or_failed_data_use(tmp_path, monkeypatch):
    _, root, _, receipt = setup(tmp_path, monkeypatch)
    assert stage.receipt_ready(root, receipt)
    assert not stage.receipt_ready(root, root / "missing.json")
    value = stage.read(receipt)
    value["exitCode"] = 1
    write(receipt, value)
    with pytest.raises(ValueError, match="exit successfully"):
        stage.receipt_ready(root, receipt)
    value["exitCode"] = 0
    write(receipt, value)
    write(root / "residual-data/train/audit.json", {"changed": True})
    with pytest.raises(ValueError, match="changed"):
        stage.receipt_ready(root, receipt)


def test_all_residual_phases_and_comparisons_complete_and_close(tmp_path, monkeypatch):
    runtime, root, out, receipt = setup(tmp_path, monkeypatch)
    phases, requests = [], []

    def execute(command, log, deadline):
        phases.append(log.stem)
        assert deadline == 1000
        if log.stem == "fit":
            fitted(out / "fit")

    class Bridge:
        child = type("Child", (), {"pid": 42})()
        closed = False

        def __init__(self, *args):
            pass

        def request(self, **kw):
            requests.append(kw)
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
                        for i in range(kw["pairStart"], kw["pairStart"] + kw["pairs"])
                    ]
                ]
            }

        def close(self):
            Bridge.closed = True

    monkeypatch.setattr(stage, "execute", execute)
    monkeypatch.setattr(stage, "Bridge", Bridge)
    stage.run(runtime, root, out, 16, receipt)
    state = stage.read(out / "status.json")
    assert state["status"] == "complete" and len(state["completed"]) == 85
    assert len(phases) == 9 and len(requests) == 102 and Bridge.closed
    assert sum(r["pairs"] * 2 for r in requests if r["mode"] == "match") == 17408
    assert sum(r["pairs"] * 2 for r in requests if r["mode"] == "round") == 8704
    assert all(
        r["namespace"].startswith("day-residual-development-20261129-v1:")
        for r in requests
    )
    with pytest.raises(FileExistsError):
        stage.run(runtime, root, out, 16, receipt)


def test_failed_fit_stops_before_comparison(tmp_path, monkeypatch):
    runtime, root, out, receipt = setup(tmp_path, monkeypatch)

    def fail(*args):
        raise RuntimeError("fit failure")

    monkeypatch.setattr(stage, "execute", fail)
    with pytest.raises(RuntimeError, match="fit failure"):
        stage.run(runtime, root, out, 16, receipt)
    assert stage.read(out / "status.json")["status"] == "failed"
    assert not (out / "manifest.json").exists()
