import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import torch

from counterfactual_fit import FitConfig, fit, load_dataset, paired_loss, round_split
from experience import Anchors
from models import FEATURES, model
from train import atomic, digest


def make_dataset(path):
    rng = np.random.default_rng(123)
    rows = []
    for round_id in range(40):
        for _ in range(2):
            vectors = rng.uniform(-0.5, 0.5, (2, FEATURES)).astype(np.float32)
            rows.append(
                {
                    "roundId": f"round-{round_id}",
                    "scenario": "none",
                    "seat": round_id % 6,
                    "rowA": vectors[0].tolist(),
                    "rowB": vectors[1].tolist(),
                    "returnA": float(vectors[0, 0]),
                    "returnB": float(vectors[1, 0]),
                }
            )
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return rows


def make_initial(path):
    path.mkdir()
    torch.manual_seed(884)
    network = model(False)
    optimizer = torch.optim.Adam(network.parameters(), lr=0.0003)
    # A nonempty Adam state verifies that resume restores moments, not only Q.
    network(torch.ones(3, FEATURES)).square().mean().backward()
    optimizer.step()
    weights, anchors_path = path / "initial.pt", path / "anchors.npz"
    torch.save(
        {
            "models": {"student": network.state_dict()},
            "optimizers": {"student": optimizer.state_dict()},
            "rng": torch.get_rng_state(),
        },
        weights,
    )
    anchors = Anchors(32)
    anchors.add(
        np.tile(np.stack([np.ones(FEATURES), -np.ones(FEATURES)]), (16, 1)).astype(
            np.float32
        ),
        [0.1, -0.1] * 16,
        np.random.default_rng(9),
    )
    anchors.frozen = True
    np.savez(anchors_path, **anchors.pack())
    atomic(
        path / "initial.json",
        {
            "weights": str(weights),
            "weightsHash": digest(weights),
            "anchors": str(anchors_path),
            "anchorsHash": digest(anchors_path),
        },
    )
    return path / "initial.json"


@pytest.fixture
def config(tmp_path):
    dataset = tmp_path / "pairs.jsonl"
    make_dataset(dataset)
    return FitConfig(
        dataset=dataset,
        initial=make_initial(tmp_path / "initial"),
        out=tmp_path / "fit",
        objective="relative",
        namespace="unit-fixed-pairs",
        deadline=time.time() + 120,
        steps=8,
        batch=16,
        device="cpu",
    )


def test_relative_objective_offset_swap_and_decomposition():
    qa = torch.tensor([1.0, -2.0, 3.0], dtype=torch.float64)
    qb = torch.tensor([0.5, 4.0, -0.5], dtype=torch.float64)
    ga, gb = torch.tensor([0.2, -0.4, 0.3]), torch.tensor([-0.3, 0.5, 0.1])
    relative = paired_loss(qa, qb, ga, gb, "relative")
    torch.testing.assert_close(
        relative, paired_loss(qa + 4, qb + 4, ga, gb, "relative")
    )
    torch.testing.assert_close(relative, paired_loss(qb, qa, gb, ga, "relative"))
    torch.testing.assert_close(relative, paired_loss(-qa, -qb, -ga, -gb, "relative"))
    absolute = paired_loss(qa, qb, ga, gb, "absolute")
    common = ((qa - ga) + (qb - gb)).square().mean() / 4
    torch.testing.assert_close(absolute, relative + common)
    bias = torch.tensor(4.0, dtype=torch.float64, requires_grad=True)
    paired_loss(qa + bias, qb + bias, ga, gb, "relative").backward()
    assert bias.grad.item() == 0
    assert paired_loss(qa, qa, ga, ga, "relative").item() == 0


def test_whole_round_split_isolation_and_invalid_data(tmp_path):
    path = tmp_path / "data.jsonl"
    rows = make_dataset(path)
    data = load_dataset(path, "fixed")
    train = {data["roundIds"][i] for i in data["train"]}
    heldout = {data["roundIds"][i] for i in data["heldout"]}
    assert train and heldout and not train.intersection(heldout)
    assert len(train | heldout) == 40
    assert all(round_split("fixed", r) == "train" for r in train)
    invalid = [
        {**rows[0], "returnA": float("nan")},
        {**rows[0], "returnA": 11},
        {**rows[0], "rowA": [0] * (FEATURES - 1)},
        {**rows[0], "seat": True},
        {**rows[0], "roundId": True},
        {**rows[0], "scenario": "unknown"},
    ]
    for row in invalid:
        path.write_text(json.dumps(row) + "\n")
        with pytest.raises(ValueError):
            load_dataset(path, "fixed")
    path.write_text("".join(json.dumps(rows[0]) + "\n" for _ in range(5)))
    with pytest.raises(ValueError, match="four samples"):
        load_dataset(path, "fixed")


def test_matched_arms_share_batches_but_learn_different_values(config):
    absolute = fit(
        replace(config, objective="absolute", out=config.out.parent / "absolute")
    )
    relative = fit(config)
    assert absolute["complete"] and relative["complete"]
    assert absolute["sampleScheduleHash"] == relative["sampleScheduleHash"]
    assert absolute["datasetHash"] == relative["datasetHash"]
    assert absolute["initialHash"] == relative["initialHash"]
    a = torch.load(absolute["weights"], weights_only=True)["student"]
    b = torch.load(relative["weights"], weights_only=True)["student"]
    assert any(not torch.equal(a[k], b[k]) for k in a)
    assert relative["diagnostics"]["heldout"]["pairs"] > 0
    for split in ("train", "heldout"):
        assert relative["splitScenarios"][split] == {
            "none": relative["diagnostics"][split]["pairs"]
        }


def test_resume_restores_optimizer_rng_and_exact_update_schedule(config):
    full = fit(replace(config, out=config.out.parent / "full"))
    paused = fit(config, stop_after=3)
    assert paused["status"] == "paused" and paused["steps"] == 3
    resumed = fit(replace(config, resume=True))
    assert resumed["complete"] and resumed["steps"] == 8
    assert resumed["sampleScheduleHash"] == full["sampleScheduleHash"]
    for key in ("train", "heldout"):
        assert resumed["diagnostics"][key] == full["diagnostics"][key]
    a, b = [
        torch.load(r["weights"], weights_only=True)["student"] for r in (full, resumed)
    ]
    assert all(torch.equal(a[k], b[k]) for k in a)
    # Check moments and step counters as well as exported network parameters.
    checkpoints = [
        json.loads((Path(r["weights"]).parent / "checkpoint.json").read_text())
        for r in (full, resumed)
    ]
    optimizers = [
        torch.load(c["path"], weights_only=True)["optimizer"]["state"]
        for c in checkpoints
    ]
    for index in optimizers[0]:
        for field in optimizers[0][index]:
            assert torch.equal(optimizers[0][index][field], optimizers[1][index][field])


def test_resume_rejects_changed_inputs_and_corrupt_checkpoint(config):
    fit(config, stop_after=2)
    with pytest.raises(ValueError, match="explicit resume"):
        fit(config)
    with pytest.raises(ValueError, match="contract/checksum"):
        fit(replace(config, resume=True, objective="absolute"))
    config.dataset.write_text(config.dataset.read_text() + "\n")
    with pytest.raises(ValueError):
        fit(replace(config, resume=True))
    # Restore the deterministic dataset, then mutate only the binary payload.
    make_dataset(config.dataset)
    checkpoint = json.loads((config.out / "checkpoint.json").read_text())
    with open(checkpoint["path"], "ab") as stream:
        stream.write(b"corrupt")
    with pytest.raises(ValueError, match="contract/checksum"):
        fit(replace(config, resume=True))


def test_deadline_and_duplicate_writer_do_not_train(config):
    report = fit(replace(config, deadline=time.time() - 1))
    assert report["status"] == "deadline_reached" and report["steps"] == 0
    initial = json.loads(config.initial.read_text())
    before = torch.load(initial["weights"], weights_only=True)["models"]["student"]
    after = torch.load(report["weights"], weights_only=True)["student"]
    assert all(torch.equal(before[k], after[k]) for k in before)
    (config.out / "fit.lock").write_text("123")
    with pytest.raises(FileExistsError):
        fit(replace(config, resume=True))
    assert (config.out / "fit.lock").read_text() == "123"


def test_complete_resume_is_read_only_and_checks_report(config):
    complete = fit(config)
    pointer = config.out / "checkpoint.json"
    before = pointer.read_bytes()
    report = config.out / "report.json"
    weight_bytes = Path(complete["weights"]).read_bytes()
    resumed = fit(replace(config, resume=True))
    assert resumed == complete
    assert pointer.read_bytes() == before
    assert Path(complete["weights"]).read_bytes() == weight_bytes
    report.write_text(report.read_text() + " ")
    with pytest.raises(ValueError, match="report checksum"):
        fit(replace(config, resume=True))
