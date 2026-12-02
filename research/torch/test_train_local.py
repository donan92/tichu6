import json
from pathlib import Path

import pytest

import train_local


def test_invalid_budget_and_profile_do_not_start_run(monkeypatch):
    monkeypatch.setattr(train_local, "device_for", lambda _: "cpu")
    for args in (
        ["--actors", "17"],
        ["--adaptive"],
        ["--stall-cycles", "0"],
        ["--hours", "nan"],
        ["--epochs", "0"],
        ["--batch-size", "0"],
    ):
        with pytest.raises(ValueError):
            train_local.main(args)


def test_dry_run_has_new_namespaces_and_no_historical_cutoff(monkeypatch, capsys):
    monkeypatch.setattr(train_local, "device_for", lambda _: "cpu")
    train_local.main(["--profile", "smoke", "--dry-run"])
    first = json.loads(capsys.readouterr().out)
    train_local.main(["--profile", "smoke", "--dry-run"])
    second = json.loads(capsys.readouterr().out)
    assert first["namespace"] != second["namespace"]
    assert first["epochs"] == 1 and first["pairs"] == 4
    assert first["device"] == "cpu"


def test_status_reads_only_saved_progress(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(train_local, "ROOT", tmp_path)
    run = tmp_path / ".research-private/local-example"
    run.mkdir(parents=True)
    (run / "status.json").write_text('{"status":"failed","error":"deadline"}')
    train_local.main(["--status"])
    report = json.loads(capsys.readouterr().out)
    assert Path(report["directory"]) == run
    assert report["status.json"]["error"] == "deadline"


def test_changed_frozen_reference_is_rejected(tmp_path):
    artifact = tmp_path / "parent.json"
    artifact.write_text("original")
    hashes = {"parent.json": train_local.digest(artifact)}
    train_local.verify_artifacts(tmp_path, hashes)
    artifact.write_text("changed")
    with pytest.raises(ValueError, match="Frozen artifact"):
        train_local.verify_artifacts(tmp_path, hashes)


def test_freeze_captures_lock_and_source_bytes(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "worker.js").write_text("original")
    (repo / "uv.lock").write_text("locked")
    out = tmp_path / "run"
    out.mkdir()
    monkeypatch.setattr(train_local, "ROOT", repo)
    monkeypatch.setattr(
        train_local.subprocess, "check_output", lambda *a, **k: b"worker.js\0uv.lock\0"
    )
    runtime = train_local.freeze(out)
    (repo / "worker.js").write_text("later edit")
    assert (runtime / "worker.js").read_text() == "original"
    assert (runtime / "uv.lock").read_text() == "locked"
    assert len(train_local.verify_runtime(runtime)) == 2
