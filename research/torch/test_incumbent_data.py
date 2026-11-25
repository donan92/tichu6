import asyncio
import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import torch

import incumbent_data as data
from structure_calibrate import calibrate, tensor_state_hash
from test_bomb_calibration import calibrated_config  # noqa: F401
from train import digest


def row(value):
    values = [0.0] * 223
    values[0] = value
    return values


def events(namespace):
    pair = {
        "roundId": namespace + ":outcome:0",
        "scenario": "none",
        "seat": 0,
        "rowA": row(0),
        "rowB": row(1),
        "returnA": 0.2,
        "returnB": -0.1,
    }
    return [
        {
            "type": "round",
            "kind": "pairs",
            "roundId": pair["roundId"],
            "scenario": "none",
            "groups": [
                {
                    "incumbent": pair,
                    "teacher": {**pair, "returnA": -0.2},
                    "sourceHash": "a" * 64,
                    "callRole": "none",
                }
            ],
        },
        {
            "type": "round",
            "kind": "anchors",
            "roundId": namespace + ":anchor-train:0",
            "scenario": "none",
            "groups": [
                {
                    "roundId": namespace + ":anchor-train:0",
                    "scenario": "none",
                    "seat": 0,
                    "chosen": row(0),
                    "other": row(1),
                    "sourceHash": "b" * 64,
                    "callRole": "none",
                }
            ],
        },
        {
            "type": "complete",
            "pairs": {"groups": 1, "rounds": 1},
            "anchors": {"groups": 1, "rounds": 1},
        },
    ]


def zero_model():
    model = torch.nn.Linear(223, 1)
    with torch.no_grad():
        model.weight.zero_()
        model.bias.zero_()
    return model.eval().requires_grad_(False)


@pytest.mark.parametrize(
    "column,value", [(221, 1 + 1e-9), (222, 1 + 1e-9), (222, 1e-12), (0, float("nan"))]
)
def test_malformed_source_values_cannot_hide_behind_float32_rounding(column, value):
    first, second = row(0), row(1)
    second[column] = value
    with pytest.raises(ValueError, match="original full223"):
        data._rows(first, second)


def write_journal(path, records):
    path.write_text("".join(json.dumps(value) + "\n" for value in records))


def test_journal_assembly_aligns_arms_and_full223_training_anchors(tmp_path):
    config = data.Config(
        Path("unused"), tmp_path, "unit-matched", time.time() + 60, pairs=1, anchors=1
    )
    journal = tmp_path / "events.jsonl"
    write_journal(journal, events(config.namespace))
    manifest = {
        "initial": {"weightsHash": "c" * 64},
        "sourceHashes": {"source": "d" * 64},
    }
    result = data.assemble(config, journal, zero_model(), manifest)
    a, b = (
        json.loads((tmp_path / f"{mode}.jsonl").read_text())
        for mode in ("incumbent", "teacher")
    )
    assert {k: v for k, v in a.items() if not k.startswith("return")} == {
        k: v for k, v in b.items() if not k.startswith("return")
    }
    assert a["returnA"] != b["returnA"]
    with np.load(tmp_path / "anchors.npz", allow_pickle=False) as saved:
        assert saved["chosen"].shape == saved["other"].shape == (1, 223)
        assert saved["chosen"].dtype == np.float32
        metadata = json.loads(str(saved["metadata"]))
        assert metadata["partition"] == "train"
        assert metadata["namespace"].endswith(":anchor-train")
        assert saved["roundIds"][0] != a["roundId"]
    assert len(result["pairAlignmentHash"]) == 64
    assert result["callRoles"] == {"pairs/none": 1, "anchors/none": 1}


@pytest.mark.parametrize(
    "change", ["misaligned", "alias", "incomplete", "repeated", "oversized"]
)
def test_invalid_or_partial_journals_cannot_publish(tmp_path, change):
    records = events("unit-invalid")
    if change == "misaligned":
        records[0]["groups"][0]["teacher"]["seat"] = 2
    elif change == "alias":
        records[1]["groups"][0]["other"] = row(0)
    elif change == "incomplete":
        records.pop()
    elif change == "repeated":
        records.insert(1, records[0])
    else:
        records[0]["groups"] *= 5
    journal = tmp_path / "events.jsonl"
    write_journal(journal, records)
    config = data.Config(
        Path("unused"), tmp_path, "unit-invalid", time.time() + 60, pairs=1, anchors=1
    )
    with pytest.raises(ValueError):
        data.assemble(config, journal, zero_model(), {})
    assert not (tmp_path / "anchors.npz").exists()
    assert not (tmp_path / "completion.json").exists()


class FakeProcess:
    def __init__(self, payload=None):
        self.stdout = asyncio.StreamReader()
        self.returncode = None
        self.killed = False
        if payload is not None:
            self.stdout.feed_data(payload)
            self.stdout.feed_eof()
            self.returncode = 0

    async def wait(self):
        return self.returncode

    def kill(self):
        self.killed = True
        self.returncode = -9


@pytest.fixture
def mocked(tmp_path, monkeypatch):
    artifact = tmp_path / "policy.bin"
    artifact.write_bytes(b"immutable")
    network = zero_model()
    initial = {
        "weightsHash": digest(artifact),
        "tensorHash": tensor_state_hash(network.state_dict()),
        "artifacts": {str(artifact): digest(artifact)},
    }
    monkeypatch.setattr(data, "load_completed_incumbent", lambda _: (network, initial))
    config = data.Config(
        artifact,
        tmp_path / "output",
        "unit-coordinator",
        time.time() + 60,
        pairs=1,
        anchors=1,
    )
    return config, artifact


def test_coordinator_journals_before_publication_and_reuses_completed_read_only(
    mocked, monkeypatch
):
    config, artifact = mocked

    async def spawn(*args, **kwargs):
        return FakeProcess(
            "".join(
                json.dumps(value) + "\n" for value in events(config.namespace)
            ).encode()
        )

    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    result = asyncio.run(data.generate(config))
    assert result["complete"] and result["policyUnchanged"]
    assert result["sourcePairs"] == 1
    assert result["sharedSamplingHash"] == result["pairAlignmentHash"]
    before = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in config.out.iterdir()
    }

    async def forbidden(*args, **kwargs):
        raise AssertionError("Completed reuse must not launch an actor")

    monkeypatch.setattr(asyncio, "create_subprocess_exec", forbidden)
    assert asyncio.run(data.generate(config)) == result
    assert before == {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in config.out.iterdir()
    }
    with monkeypatch.context() as clock:
        clock.setattr(data.time, "time", lambda: config.deadline + 10)
        assert asyncio.run(data.generate(config)) == result
    with monkeypatch.context() as runtime:
        runtime.setattr(data.platform, "python_version", lambda: "changed")
        with pytest.raises(ValueError, match="contract"):
            asyncio.run(data.generate(config))
    with pytest.raises(ValueError, match="contract"):
        asyncio.run(data.generate(replace(config, namespace="changed")))
    (config.out / "anchors.npz").write_bytes(b"changed")
    with pytest.raises(ValueError, match="artifacts"):
        asyncio.run(data.generate(config))
    assert artifact.read_bytes() == b"immutable"


def test_deadline_and_cancellation_kill_actor_keep_journal_and_refuse_retry(
    mocked, monkeypatch
):
    config, _ = mocked
    process = None

    async def spawn(*args, **kwargs):
        nonlocal process
        process = FakeProcess()
        return process

    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    with pytest.raises(data.DeadlineReached):
        asyncio.run(data.generate(replace(config, deadline=time.time() + 0.25)))
    assert process.killed
    assert (config.out / "failure.json").exists()
    assert not (config.out / "completion.json").exists()
    with pytest.raises(ValueError, match="Incomplete"):
        asyncio.run(data.generate(config))


def test_explicit_cancellation_retains_failure_and_kills_child(mocked, monkeypatch):
    config, _ = mocked
    process = None

    async def check():
        started = asyncio.Event()

        async def spawn(*args, **kwargs):
            nonlocal process
            process = FakeProcess()
            started.set()
            return process

        monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
        task = asyncio.create_task(data.generate(config))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(check())
    assert process.killed
    assert (config.out / "events.jsonl").exists()
    assert (config.out / "failure.json").exists()
    assert not (config.out / "completion.json").exists()


def test_completed_scorer_binds_both_heads_and_ancestor(calibrated_config):  # noqa: F811
    config, _ = calibrated_config
    report = calibrate(config)
    path = config.out / "report.json"
    network, binding = data.load_completed_incumbent(path)
    assert float(network.reserve_weight) == report["reserveWeight"]
    assert binding["weightsHash"] == digest(report["weights"])
    assert all(not parameter.requires_grad for parameter in network.parameters())
    completion = config.out / "completion.json"
    completion.write_text(completion.read_text() + " ")
    # Completion is itself bound by its report fields; changing its authenticated
    # report hash must fail, while formatting alone has no semantic significance.
    saved = json.loads(completion.read_text())
    saved["reportHash"] = "0" * 64
    completion.write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="intact"):
        data.load_completed_incumbent(path)


def test_atomic_publication_never_replaces_existing_artifact(tmp_path):
    target = tmp_path / "result.json"
    data._publish_json(target, {"first": True})
    original = target.read_bytes()
    with pytest.raises(FileExistsError):
        data._publish_json(target, {"replacement": True})
    assert target.read_bytes() == original
