import hashlib
import json

import pytest

from validate_day_scale import EPOCHS, SEEDS, catalog, dependencies_ready


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def test_wait_requires_both_successful_status_and_actual_process_exit(tmp_path):
    dependencies = {"neural-scale": 100, "neural-wide": 200}
    for name, pid in dependencies.items():
        write(tmp_path / name / "status.json", {"status": "complete", "pid": pid})
    assert not dependencies_ready(tmp_path, dependencies, lambda _pid: True)
    assert not dependencies_ready(tmp_path, dependencies, lambda pid: pid == 200)
    assert dependencies_ready(tmp_path, dependencies, lambda _pid: False)
    path = tmp_path / "neural-wide/status.json"
    write(path, {"status": "running", "pid": 200})
    assert not dependencies_ready(tmp_path, dependencies, lambda pid: pid == 200)
    with pytest.raises(RuntimeError, match="without completing"):
        dependencies_ready(tmp_path, dependencies, lambda _pid: False)
    write(path, {"status": "failed", "pid": 200})
    with pytest.raises(RuntimeError, match="failed"):
        dependencies_ready(tmp_path, dependencies, lambda _pid: True)
    write(path, {"status": "complete", "pid": 201})
    with pytest.raises(ValueError, match="identity changed"):
        dependencies_ready(tmp_path, dependencies, lambda _pid: False)


def fixture(root):
    parameters = [0.5, 0.5, -1, 100, 20, 35, 0.5, -20, 0]
    for name in ("neural-scale", "neural-wide"):
        write(root / name / "status.json", {"status": "complete"})
    write(root / "neural-scale/reference.json", {"parameters": parameters})
    for seed in SEEDS:
        for epoch in EPOCHS:
            path = root / f"neural-scale/fit/model-{seed}-{epoch:02}.json"
            write(path, {"seed": seed, "epoch": epoch})
            write(
                root / f"neural-scale/fit/parity-{seed}-{epoch:02}.json",
                {"modelSHA256": hashlib.sha256(path.read_bytes()).hexdigest()},
            )
    prior, hashes = [parameters], {}
    for index in range(4):
        path = root / f"early-{index}.json"
        write(path, {"synthetic": index})
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        prior.append(
            {
                "kind": "neural",
                "path": str(path),
                "parameters": parameters,
                "threshold": 10 if index % 2 == 0 else 20,
            }
        )
        write(
            root / f"neural-wide/team-{index + 1}.json",
            {"report": {"meanMargin": [50, 100, 200, -10][index]}},
        )
        write(
            root / f"neural-wide/mixed-{index + 1}.json",
            {"report": {"winRate": [0.51, 0.52, 0.49, 0.60][index]}},
        )
    prior.append([*parameters[:8], 0.5])
    write(root / "neural-wide/manifest.json", {"models": prior, "hashes": hashes})


def test_all_twenty_snapshots_and_thresholds_are_preserved(tmp_path):
    fixture(tmp_path)
    models, provenance = catalog(tmp_path)
    assert len(models) == 23
    assert [(p["seed"], p["epoch"], p["threshold"]) for p in provenance[2:22]] == [
        (seed, epoch, threshold)
        for seed in SEEDS
        for epoch in EPOCHS
        for threshold in (10, 20)
    ]
    assert provenance[-1] == {"kind": "retained-early-neural", "wideIndex": 2}
    for index in range(1, 5):
        write(
            tmp_path / f"neural-wide/mixed-{index}.json", {"report": {"winRate": 0.49}}
        )
    models, provenance = catalog(tmp_path)
    assert len(models) == len(provenance) == 22


def test_catalog_rejects_incomplete_or_changed_artifacts(tmp_path):
    fixture(tmp_path)
    write(tmp_path / "neural-scale/status.json", {"status": "running"})
    with pytest.raises(ValueError, match="complete"):
        catalog(tmp_path)
    write(tmp_path / "neural-scale/status.json", {"status": "complete"})
    path = tmp_path / f"neural-scale/fit/model-{SEEDS[0]}-01.json"
    write(path, {"seed": SEEDS[0], "epoch": 1, "tampered": True})
    with pytest.raises(ValueError, match="parity"):
        catalog(tmp_path)
