import pytest

import day_residual_pipeline as stage
from test_day_curriculum_pipeline import fixture as parent_fixture
from test_day_curriculum_pipeline import write


def fitted(fit, kind="residual"):
    data = ["train-hash", "validation-hash"]
    write(fit / "status.json", {"status": "complete", "data": data})
    for seed in stage.PROGRAMS[kind]["seeds"]:
        for epoch in stage.PROGRAMS[kind]["snapshots"]:
            stem = f"{seed}-{epoch:02}"
            path = fit / f"model-{stem}.json"
            write(path, {"seed": seed, "epoch": epoch, "data": data})
            write(fit / f"parity-{stem}.json", {"modelSHA256": stage.digest(path)})


def setup(tmp_path, monkeypatch, kind="residual"):
    runtime, root, out = [tmp_path / n for n in ("runtime", "root", "out")]
    parent_fixture(root)
    sources = {}
    for name in stage.PARENT_CORE:
        path = runtime / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("source")
        sources[name] = stage.digest(path)
    write(runtime / "sources.json", sources)
    receipt = root / "data-exit.json"
    evidence = {"exitCode": 0, "outputs": {}}
    for split, purpose in (("train", "training"), ("validation", "validation")):
        directory = root / f"{kind}-data" / split
        directory.mkdir(parents=True, exist_ok=True)
        parent_bytes = (root / "reference-16.json").read_bytes()
        (directory / "parent.json").write_bytes(parent_bytes)
        write(
            directory / "manifest.json",
            {
                "status": "complete",
                "sources": sources,
                "continuation": "neural-parent-v1",
                "parentSHA256": stage.digest(root / "reference-16.json"),
                "parentThreshold": 10,
                "modelSHA256": stage.digest(root / "neural-scale/reference.json"),
                "games": 32768 if split == "train" else 4096,
                "namespace": f"day-parent-{'TRAIN' if split == 'train' else 'validation'}-20261129-v1",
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
    write(root / f"{kind}-data/status.json", {"status": "complete", "sources": sources})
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


@pytest.mark.parametrize("kind", ["residual", "parent"])
def test_all_registered_phases_and_comparisons_complete_and_close(
    tmp_path, monkeypatch, kind
):
    runtime, root, out, receipt = setup(tmp_path, monkeypatch, kind)
    phases, requests = [], []

    def execute(command, log, deadline):
        phases.append(log.stem)
        assert deadline == 1000
        if log.stem == "fit":
            fitted(out / "fit", kind)
            if kind == "parent":
                assert command[command.index("--seeds") + 1] == "202611301,202611302"
                assert command[command.index("--epochs") + 1] == "4"
                assert command[command.index("--snapshots") + 1] == "1,2,4"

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
    stage.run(runtime, root, out, 16, receipt, kind)
    state = stage.read(out / "status.json")
    count = 17 if kind == "residual" else 13
    assert state["status"] == "complete" and len(state["completed"]) == count * 5
    assert len(phases) == (9 if kind == "residual" else 7)
    assert len(requests) == count * 6 and Bridge.closed
    assert sum(r["pairs"] * 2 for r in requests if r["mode"] == "match") == count * 1024
    assert sum(r["pairs"] * 2 for r in requests if r["mode"] == "round") == count * 512
    assert all(
        r["namespace"].startswith(f"day-{kind}-development-20261129-v1:")
        for r in requests
    )
    with pytest.raises(FileExistsError):
        stage.run(runtime, root, out, 16, receipt, kind)


def test_parent_catalog_and_sealed_boundary_cannot_silently_change(
    tmp_path, monkeypatch
):
    runtime, root, out, receipt = setup(tmp_path, monkeypatch, "parent")
    fit = tmp_path / "fit"
    fitted(fit, "parent")
    models, provenance, _ = stage.catalog(root, fit, "parent")
    assert len(models) == len(provenance) == 13
    assert all(m["kind"] == "neural" and "parentPath" not in m for m in models)
    assert [(p["seed"], p["epoch"], p["threshold"]) for p in provenance[:12]] == [
        (s, e, t) for s in (202611301, 202611302) for e in (1, 2, 4) for t in (10, 20)
    ]
    assert provenance[12] == {"kind": "retained-natural", "scaleIndex": 16}
    manifest = root / "parent-data/train/manifest.json"
    value = stage.read(manifest)
    value["parentThreshold"] = 20
    write(manifest, value)
    audit = manifest.parent / "audit.json"
    write(audit, {"passed": True, "manifestSHA256": stage.digest(manifest)})
    evidence = stage.read(receipt)
    evidence["outputs"]["train"] = {p.name: stage.digest(p) for p in (manifest, audit)}
    write(receipt, evidence)
    monkeypatch.setattr(
        stage, "execute", lambda *a: pytest.fail("invalid data started fit")
    )
    with pytest.raises(ValueError, match="parent continuation data boundary"):
        stage.run(runtime, root, out, 16, receipt, "parent")


def test_failed_fit_stops_before_comparison(tmp_path, monkeypatch):
    runtime, root, out, receipt = setup(tmp_path, monkeypatch)

    def fail(*args):
        raise RuntimeError("fit failure")

    monkeypatch.setattr(stage, "execute", fail)
    with pytest.raises(RuntimeError, match="fit failure"):
        stage.run(runtime, root, out, 16, receipt)
    assert stage.read(out / "status.json")["status"] == "failed"
    assert not (out / "manifest.json").exists()
