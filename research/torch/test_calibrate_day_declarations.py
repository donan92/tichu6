"""Synthetic orchestration only; no development/final games generated here."""

import json
from types import SimpleNamespace

import pytest

import calibrate_day_declarations as calibration
from test_day_confirmation import rows


def fixture(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    (runtime / "sources.json").write_text("{}")
    parent_dir = tmp_path / "parent"
    parent_dir.mkdir()
    (parent_dir / "manifest.json").write_text("{}")
    (parent_dir / "status.json").write_text('{"status":"complete"}')
    receipt = tmp_path / "receipt.json"
    receipt.write_text(
        json.dumps(
            {
                "exitCode": 0,
                "verifiedSession": 3902,
                **{
                    name: calibration.digest(parent_dir / name)
                    for name in ("manifest.json", "status.json")
                },
            }
        )
    )
    model = tmp_path / "model.json"
    model.write_text("{}")
    digest = calibration.digest(model)
    parent = {
        "kind": "neural",
        "path": str(model),
        "parameters": [0] * 9,
        "threshold": 10,
    }
    monkeypatch.setattr(calibration, "PARENT_SHA256", digest)
    monkeypatch.setattr(
        calibration, "references", lambda _: (parent, {str(model): digest})
    )
    monkeypatch.setattr(
        calibration.time, "time", lambda: calibration.TRAINING_END - 3600
    )
    return runtime, receipt


def test_fixed_grid_and_all_chunks_execute_with_call_observation(tmp_path, monkeypatch):
    runtime, receipt = fixture(tmp_path, monkeypatch)
    requests, closed = [], []

    class FakeBridge:
        def __init__(self, *_):
            self.child = SimpleNamespace(pid=42)

        def request(self, **request):
            requests.append(request)
            result = rows(request["pairStart"], request["pairs"])
            for pair in result:
                for game in pair["results"]:
                    game["calls"] = {}
            return {"models": [result]}

        def close(self):
            closed.append(True)

    monkeypatch.setattr(calibration, "Bridge", FakeBridge)
    out = tmp_path / "out"
    calibration.run(runtime, tmp_path, out, receipt, 16)
    status = json.loads((out / "status.json").read_text())
    manifest = json.loads((out / "manifest.json").read_text())
    assert status["status"] == "complete"
    assert len(status["completed"]) == 27 and len(requests) == 72
    assert sum(r["pairs"] * 2 for r in requests) == 18432
    assert all(r["trackCalls"] and r["mode"] == "match" for r in requests)
    assert manifest["models"][4]["declarations"] == {"large": 5.5, "small": 7}
    assert closed == [True]


def test_missing_process_receipt_and_changed_previous_output_prevent_launch(
    tmp_path, monkeypatch
):
    runtime, receipt = fixture(tmp_path, monkeypatch)
    evidence = json.loads(receipt.read_text())
    evidence["exitCode"] = 1
    receipt.write_text(json.dumps(evidence))
    with pytest.raises(ValueError, match="process receipt"):
        calibration.run(runtime, tmp_path, tmp_path / "out", receipt, 16)
    assert not (tmp_path / "out").exists()
    evidence["exitCode"] = 0
    receipt.write_text(json.dumps(evidence))
    (tmp_path / "parent/status.json").write_text('{"status":"running"}')
    with pytest.raises(ValueError, match="changed after exit"):
        calibration.run(runtime, tmp_path, tmp_path / "out", receipt, 16)


def test_missing_call_data_fails_and_closes_owned_pool(tmp_path, monkeypatch):
    runtime, receipt = fixture(tmp_path, monkeypatch)
    closed = []

    class FakeBridge:
        def __init__(self, *_):
            self.child = SimpleNamespace(pid=42)

        def request(self, **request):
            return {"models": [rows(0, 128)]}

        def close(self):
            closed.append(True)

    monkeypatch.setattr(calibration, "Bridge", FakeBridge)
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="declaration accounting"):
        calibration.run(runtime, tmp_path, out, receipt, 16)
    assert closed == [True]
    assert json.loads((out / "status.json").read_text())["status"] == "failed"
