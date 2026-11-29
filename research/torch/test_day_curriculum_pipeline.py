import json

import pytest

import day_curriculum_pipeline as stage


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def fixture(root, fit=None):
    parameters = [0.5, 0.5, -1, 100, 20, 35, 0.5, -20, 0]
    write(root / "neural-scale/reference.json", {"parameters": parameters})
    models, artifacts = [parameters for _ in range(23)], {}
    for index in (16, 22):
        path = root / f"reference-{index}.json"
        write(path, {"fixture": index})
        models[index] = {
            "kind": "neural",
            "path": str(path),
            "parameters": parameters,
            "threshold": 10,
        }
        artifacts[str(path)] = stage.digest(path)
    write(
        root / "scale-development/manifest.json",
        {"models": models, "artifacts": artifacts},
    )
    write(root / "scale-development/status.json", {"status": "complete"})
    if fit is not None:
        fit_fixture(fit)


def fit_fixture(fit):
    data = {
        "natural": "a",
        "stress": "b",
        "naturalValidation": "c",
        "stressValidation": "d",
    }
    write(fit / "status.json", {"status": "complete", "data": data})
    for arm, weight in stage.ARMS.items():
        for seed in stage.SEEDS:
            for epoch in stage.SNAPSHOTS:
                stem = f"{arm}-{seed}-{epoch:02}"
                path = fit / f"model-{stem}.json"
                write(
                    path,
                    {
                        "arm": arm,
                        "stressWeight": weight,
                        "seed": seed,
                        "epoch": epoch,
                        "data": data,
                    },
                )
                for prefix in ("parity", "stress-parity"):
                    write(
                        fit / f"{prefix}-{stem}.json",
                        {"modelSHA256": stage.digest(path)},
                    )


def test_catalog_keeps_all_matched_snapshots_thresholds_and_exact_references(tmp_path):
    fit = tmp_path / "fit"
    fixture(tmp_path, fit)
    models, provenance, artifacts = stage.catalog(tmp_path, fit)
    assert len(models) == len(provenance) == 27
    assert [
        (p["arm"], p["seed"], p["epoch"], p["threshold"]) for p in provenance[:24]
    ] == [
        (a, s, e, t)
        for a in stage.ARMS
        for s in stage.SEEDS
        for e in stage.SNAPSHOTS
        for t in (10, 20)
    ]
    assert [p["scaleIndex"] for p in provenance[24:]] == [16, 22, 1]
    assert len(artifacts) == 40
    path = fit / f"model-control-{stage.SEEDS[0]}-01.json"
    modified = stage.read(path)
    modified["epoch"] = 2
    write(path, modified)
    with pytest.raises(ValueError, match="identity"):
        stage.catalog(tmp_path, fit)
    fit_fixture(fit)
    modified = stage.read(path)
    modified["changedWeight"] = True
    write(path, modified)
    with pytest.raises(ValueError, match="portability"):
        stage.catalog(tmp_path, fit)
    fit_fixture(fit)
    write(tmp_path / "reference-16.json", {"changed": True})
    with pytest.raises(ValueError, match="reference"):
        stage.catalog(tmp_path, fit)


def runner_fixture(tmp_path, monkeypatch):
    runtime, root, out = [tmp_path / x for x in ("runtime", "root", "out")]
    fixture(root)
    sources = {}
    for name in stage.CORE[:-1]:
        path = runtime / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("synthetic source")
        sources[name] = stage.digest(path)
    write(runtime / "sources.json", sources)
    write(
        root / "declaration-data/status.json",
        {"status": "complete", "pid": 123, "sources": sources},
    )
    for split in (
        "neural-scale/train",
        "neural-scale/validation",
        "declaration-data/train",
        "declaration-data/validation",
    ):
        path = root / split
        write(path / "manifest.json", {"status": "complete"})
        write(
            path / "audit.json",
            {"passed": True, "manifestSHA256": stage.digest(path / "manifest.json")},
        )
    monkeypatch.setattr(stage, "dependencies_ready", lambda *args: True)
    monkeypatch.setattr(stage.time, "time", lambda: 100)
    monkeypatch.setattr(stage, "TRAINING_END", 1000)
    return runtime, root, out


def test_full_synthetic_orchestration_runs_every_phase_pair_and_closes_bridge(
    tmp_path, monkeypatch
):
    runtime, root, out = runner_fixture(tmp_path, monkeypatch)
    phases, requests = [], []

    def execute(command, log, deadline):
        phases.append(log.stem)
        assert deadline == 1000
        if log.stem == "fit":
            fit_fixture(out / "fit")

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
    stage.run(runtime, root, out, 16, 123)
    state = stage.read(out / "status.json")
    assert state["status"] == "complete" and len(state["completed"]) == 135
    assert len(phases) == 25 and len(requests) == 162 and Bridge.closed
    for r in requests:
        name = r["namespace"].split(":")[-1]
        spec = stage.SCENARIOS[name]
        assert (r["mode"], r["scenario"], r["declaration"]) == spec[1:]
    assert all(
        r["namespace"].startswith("day-call-replay-development-20261129:")
        for r in requests
    )
    assert sum(r["pairs"] for r in requests) * 2 == 41472
    with pytest.raises(FileExistsError):
        stage.run(runtime, root, out, 16, 123)


def test_failed_fit_is_recorded_without_comparison(tmp_path, monkeypatch):
    runtime, root, out = runner_fixture(tmp_path, monkeypatch)

    def fail(*args):
        raise RuntimeError("fixture fit failed")

    monkeypatch.setattr(stage, "execute", fail)
    with pytest.raises(RuntimeError, match="fit failed"):
        stage.run(runtime, root, out, 16, 123)
    state = stage.read(out / "status.json")
    assert (
        state["status"] == "failed"
        and state["phase"] == "fit"
        and not state["completed"]
    )


def test_changed_reference_while_waiting_is_rejected_before_fit(tmp_path, monkeypatch):
    runtime, root, out = runner_fixture(tmp_path, monkeypatch)

    def ready(*args):
        write(root / "reference-16.json", {"tampered": True})
        return True

    monkeypatch.setattr(stage, "dependencies_ready", ready)
    with pytest.raises(ValueError, match="artifact changed"):
        stage.run(runtime, root, out, 16, 123)
    assert stage.read(out / "status.json")["status"] == "failed"
