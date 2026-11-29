"""Synthetic runner fixtures only: never open the actual final deal stream."""

import copy
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

import confirm_day_final as final


def rows(start, count):
    return [
        {
            "pair": pair,
            "results": [
                {
                    "margin": 20,
                    "win": 1,
                    "rounds": 9,
                    "moves": 1000,
                    "traceSHA256": "a" * 64,
                },
                {
                    "margin": -10,
                    "win": 0,
                    "rounds": 8,
                    "moves": 950,
                    "traceSHA256": "b" * 64,
                },
            ],
        }
        for pair in range(start, start + count)
    ]


def config_fixture(tmp_path):
    evidence = tmp_path / "synthetic-preflight.txt"
    evidence.write_text("Unit fixture, not actual preflight evidence")
    config = {
        "finalists": [
            {
                "id": "synthetic",
                "model": final.BASELINE,
                "selectionEvidence": str(evidence),
                "preflightEvidence": str(evidence),
            }
        ]
    }
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    (runtime / "sources.json").write_text("{}")
    return runtime, path


def test_registered_counts_shared_legacy_and_direct_orientation():
    second = [*final.BASELINE[:8], 0.5]
    tasks = final.comparisons([final.BASELINE, second])
    assert [t["pairs"] for t in tasks] == [4096, 1024, 512, 512] * 2 + [512, 1024]
    assert tasks[3]["request"]["namespace"] == tasks[-2]["request"]["namespace"]
    assert tasks[-1]["request"]["models"] == [final.BASELINE]
    assert tasks[-1]["request"]["opponent"] == second
    with pytest.raises(ValueError):
        final.comparisons([])
    with pytest.raises(ValueError):
        final.comparisons([final.BASELINE] * 3)


def test_residual_finalist_freezes_both_networks_without_opening_final_deals(tmp_path):
    _, config_path = config_fixture(tmp_path)
    config = json.loads(config_path.read_text())
    parent, residual = tmp_path / "parent.json", tmp_path / "residual.json"
    parent.write_text('{"fixture": "parent"}')
    residual.write_text('{"fixture": "residual"}')
    model = {
        "kind": "residual",
        "path": str(residual),
        "parentPath": str(parent),
        "parameters": final.BASELINE,
        "threshold": 20,
    }
    config["finalists"][0]["model"] = model
    frozen = final.freeze_config(config)
    assert frozen[str(parent)] == final.digest(parent)
    assert frozen[str(residual)] == final.digest(residual)
    parent.write_text('{"changed": true}')
    assert frozen[str(parent)] != final.digest(parent)
    model["parentPath"] = "relative.json"
    with pytest.raises(ValueError, match="absolute"):
        final.freeze_config(config)


def test_calibrated_neural_config_is_frozen_and_invalid_settings_fail(tmp_path):
    _, config_path = config_fixture(tmp_path)
    config = json.loads(config_path.read_text())
    path = tmp_path / "neural.json"
    path.write_text('{"fixture": true}')
    model = {
        "kind": "neural",
        "path": str(path),
        "parameters": final.BASELINE,
        "threshold": 10,
        "declarations": {"large": 3.5, "small": 7},
    }
    config["finalists"][0]["model"] = model
    assert final.freeze_config(config)[str(path)] == final.digest(path)
    for invalid in (
        None,
        {},
        {"large": 3.5},
        {"large": True, "small": 7},
        {"large": float("nan"), "small": 7},
        {"large": 21, "small": 7},
    ):
        model["declarations"] = invalid
        with pytest.raises(ValueError, match="declaration calibration"):
            final.freeze_config(config)


@pytest.mark.parametrize("now", [final.TRAINING_END - 1, final.DEADLINE])
def test_cannot_open_final_before_cutoff_or_after_deadline(tmp_path, monkeypatch, now):
    monkeypatch.setattr(final.time, "time", lambda: now)
    with pytest.raises(ValueError, match="time window"):
        final.run(tmp_path, tmp_path / "missing", tmp_path / "out", 1)
    assert not (tmp_path / "out").exists()


def test_full_match_validation_rejects_missing_tied_nonfinite_and_unpaired():
    final.validate_rows(rows(128, 2), 128, 2)
    for change in [
        lambda x: x.pop(),
        lambda x: x[0].update(pair=0),
        lambda x: x[0]["results"].pop(),
        lambda x: x[0]["results"][0].update(margin=0),
        lambda x: x[0]["results"][0].update(margin=float("nan")),
        lambda x: x[0]["results"][0].update(win=0),
        lambda x: x[0]["results"][0].update(rounds=0),
    ]:
        invalid = rows(128, 2)
        change(invalid)
        with pytest.raises(ValueError):
            final.validate_rows(invalid, 128, 2)


def test_resume_reuses_identical_chunks_and_refuses_changed_inputs(
    tmp_path, monkeypatch
):
    runtime, config = config_fixture(tmp_path)
    out = tmp_path / "out"
    monkeypatch.setattr(final.time, "time", lambda: final.TRAINING_END + 1)
    requests = []
    fail = True

    class FakeBridge:
        def __init__(self, *_):
            self.child = SimpleNamespace(pid=12345)

        def request(self, **request):
            requests.append(request)
            if fail and len(requests) == 2:
                raise RuntimeError("synthetic interruption")
            return {"models": [rows(request["pairStart"], request["pairs"])]}

        def close(self):
            pass

    monkeypatch.setattr(final, "Bridge", FakeBridge)
    with pytest.raises(RuntimeError, match="synthetic interruption"):
        final.run(runtime, config, out, 1)
    original_chunk = (out / "team-0-0000.json").read_bytes()
    assert not (out / "running.lock").exists()
    fail = False
    requests.clear()
    final.run(runtime, config, out, 1, resume=True)
    assert requests[0]["pairStart"] == 128
    assert (out / "team-0-0000.json").read_bytes() == original_chunk
    assert json.loads((out / "status.json").read_text())["status"] == "complete"
    # Exercise actual JS analysis against synthetic paired outcomes, without
    # invoking the simulator or generating a single final evaluation deal.
    analysis = (
        Path(__file__).resolve().parents[1] / "day-program/confirmation-analysis.mjs"
    )
    report_path = tmp_path / "report.json"
    subprocess.run(["node", str(analysis), str(out), str(report_path)], check=True)
    report = json.loads(report_path.read_text())
    assert report["statisticallyPreferred"] == "incumbent"
    assert report["releaseAuthorized"] is False
    assert report["reports"][0]["team"]["games"] == 8192
    aggregate_path = out / "duo-0.json"
    original_aggregate = aggregate_path.read_text()
    aggregate = json.loads(original_aggregate)
    aggregate["pairs"][0]["results"][0]["margin"] += 5
    aggregate_path.write_text(json.dumps(aggregate))
    rejected = subprocess.run(
        ["node", str(analysis), str(out), str(tmp_path / "invalid.json")],
        check=False,
        capture_output=True,
    )
    assert rejected.returncode != 0
    assert not (tmp_path / "invalid.json").exists()
    aggregate_path.write_text(original_aggregate)
    changed = json.loads(config.read_text())
    changed["finalists"][0]["model"][-1] = 0.5
    config.write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="identical frozen"):
        final.run(runtime, config, out, 1, resume=True)


def test_resume_refuses_modified_completed_chunk(tmp_path, monkeypatch):
    runtime, config = config_fixture(tmp_path)
    out = tmp_path / "out"
    monkeypatch.setattr(final.time, "time", lambda: final.TRAINING_END + 1)

    class FakeBridge:
        def __init__(self, *_):
            self.child = SimpleNamespace(pid=12345)

        def request(self, **request):
            if request["pairStart"]:
                raise RuntimeError("synthetic interruption")
            return {"models": [rows(0, request["pairs"])]}

        def close(self):
            pass

    monkeypatch.setattr(final, "Bridge", FakeBridge)
    with pytest.raises(RuntimeError):
        final.run(runtime, config, out, 1)
    path = out / "team-0-0000.json"
    chunk = json.loads(path.read_text())
    chunk["pairs"][0]["results"][0]["margin"] += 5
    path.write_text(json.dumps(chunk))
    with pytest.raises(ValueError, match="changed or not journaled"):
        final.run(runtime, config, out, 1, resume=True)


def test_missing_preflight_and_duplicate_ids_rejected(tmp_path):
    _, path = config_fixture(tmp_path)
    config = json.loads(path.read_text())
    assert final.freeze_config(config)
    duplicate = copy.deepcopy(config)
    duplicate["finalists"].append(duplicate["finalists"][0])
    with pytest.raises(ValueError, match="distinct"):
        final.freeze_config(duplicate)
    config["finalists"][0]["preflightEvidence"] = str(tmp_path / "missing")
    with pytest.raises(ValueError, match="preflightEvidence"):
        final.freeze_config(config)
