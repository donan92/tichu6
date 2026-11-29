import copy
import json

import numpy as np
import pytest
import torch

import incumbent_diagnostics as diagnostic_module
from bomb_model import BombStudent
from counterfactual_fit import round_split
from incumbent_diagnostics import _anchor_losses, _ordering, diagnostics
from structure_model import StructureStudent
from train import digest


def write_pairs(path, records):
    path.write_text("".join(json.dumps(record) + "\n" for record in records))


@pytest.fixture
def inputs(tmp_path):
    base = StructureStudent("structure-feature")
    network = BombStudent(base, "bomb-feature")
    with torch.no_grad():
        for p in network.parameters():
            p.zero_()
        network.base.residual_weight.fill_(-1)
        network.reserve_weight.fill_(0.25)
    initial = tmp_path / "initial.pt"
    candidate = tmp_path / "candidate.pt"
    torch.save(
        {"student": network.state_dict(), "featureMode": "bomb-feature"}, initial
    )
    with torch.no_grad():
        for layer in network.base.base:
            if isinstance(layer, torch.nn.Linear):
                layer.weight[0, 0] = 1
    torch.save(
        {"student": network.state_dict(), "featureMode": "bomb-feature"}, candidate
    )
    weights = {"initial": initial, "candidate": candidate}
    records = []
    cases = [
        (0, 1, 0, 0, 1),
        (1, 0, 1, 0, -1),
        (0.5, 0.5, 0, 0, 0),
        (0.5, 0.5, 1, 0, 0.5),
    ]
    for source in range(40):
        for phi_a, phi_b, bomb_a, bomb_b, target in cases:
            a, b = np.zeros(223), np.zeros(223)
            a[0], b[0] = 0.2, -0.2
            a[221:], b[221:] = (phi_a, bomb_a), (phi_b, bomb_b)
            records.append(
                {
                    "roundId": f"outcome-round-{source}",
                    "scenario": "none",
                    "seat": source % 6,
                    "rowA": a.tolist(),
                    "rowB": b.tolist(),
                    "returnA": target,
                    "returnB": 0,
                }
            )
    teacher, incumbent = tmp_path / "teacher.jsonl", tmp_path / "incumbent.jsonl"
    write_pairs(teacher, records)
    write_pairs(incumbent, [{**r, "returnA": -r["returnA"]} for r in records])
    datasets = {"teacher": teacher, "incumbent": incumbent}
    chosen, other = (
        np.zeros((8, 223), dtype=np.float32),
        np.zeros((8, 223), dtype=np.float32),
    )
    chosen[:, 0], chosen[:, 222] = 0.2, 1
    other[:, 0], other[:, 221] = -0.2, 1
    source = tmp_path / "source.py"
    source.write_text("# frozen generation source\n")
    metadata = {
        "schema": 1,
        "kind": "frozen-incumbent-anchors",
        "featureMode": "bomb-feature",
        "partition": "train",
        "policyWeightsHash": digest(initial),
        "pairs": 8,
        "namespace": "unit-anchor-train",
        "sourceStatesHash": "a" * 64,
        "sourceHashes": {str(source): digest(source)},
    }
    anchors = tmp_path / "anchors.npz"
    np.savez(
        anchors,
        chosen=chosen,
        other=other,
        roundIds=np.asarray([f"unit-anchor-train:{i // 4}" for i in range(8)]),
        scenarios=np.asarray(["none"] * 8),
        seats=np.zeros(8, dtype=np.int64),
        metadata=np.asarray(json.dumps(metadata)),
    )
    return weights, datasets, "unit-common-heldout", anchors


def test_common_heldout_scores_both_labels_with_full_heads_and_no_mutation(inputs):
    weights, datasets, _namespace, anchors = inputs
    paths = [*weights.values(), *datasets.values(), anchors]
    before = {p: p.read_bytes() for p in paths}
    threads = torch.get_num_threads()
    rng = torch.get_rng_state().clone()
    result = diagnostics(*inputs)
    assert torch.get_num_threads() == threads
    assert torch.equal(torch.get_rng_state(), rng)
    assert all(p.read_bytes() == value for p, value in before.items())
    assert result["complete"] and result["device"] == "cpu" and result["threads"] == 2
    assert "full-option claim" in result["scope"]
    n = result["heldout"]["pairs"]
    assert n > 0 and n % 4 == 0
    initial = result["policies"]["initial"]
    assert initial["residualWeight"] == -1 and initial["reserveWeight"] == 0.25
    assert initial["predictedGap"]["mean"] == pytest.approx((1 - 0.75 + 0 + 0.25) / 4)
    assert initial["targets"]["teacher"]["nonTiedSignAccuracy"] == 1
    assert initial["targets"]["incumbent"]["nonTiedSignAccuracy"] == 0
    assert initial["targets"]["teacher"]["targetTies"] == n // 4
    assert initial["targets"]["teacher"]["relativeMSE"] == pytest.approx(0.0078125)
    assert initial["targets"]["incumbent"]["relativeMSE"] == pytest.approx(
        (4 + 1.75**2 + 0.75**2) / 16
    )
    assert initial["anchors"]["agreement"] == 1
    assert initial["anchors"]["margin"]["mean"] == 1.25
    assert "training preservation" in initial["anchors"]["scope"]
    assert all(p["headsMatchInitial"] for p in result["policies"].values())
    assert result["policies"]["candidate"]["predictedGap"] != initial["predictedGap"]
    json.dumps(result, allow_nan=False)


def test_anchor_cap_diagnostics_are_opt_in_and_preserve_existing_metrics(inputs):
    default = diagnostics(*inputs)
    result = diagnostics(*inputs, anchor_margin_diagnostics=True)
    reference = result.pop("anchorReference")
    assert reference["weightsHash"] == digest(inputs[0]["initial"])
    assert reference["rawGap"]["min"] == 1.25
    assert reference["negativeGapPairs"] == reference["tiedGapPairs"] == 0
    assert "MPS fitting telemetry is separate" in reference["scope"]
    for policy in result["policies"].values():
        assert policy["anchors"].pop("fixedHingeMean") == 0
        assert policy["anchors"].pop("initialCappedHingeMean") == 0
    assert result == default
    with pytest.raises(ValueError, match="Require"):
        diagnostics(*inputs, anchor_margin_diagnostics=1)


def test_anchor_cap_diagnostics_keep_small_negative_reference_without_clamping():
    reference = np.array([0.01, 0.3, -1e-7, 0.0])
    initial = _anchor_losses(reference, reference)
    assert initial["initialCappedHingeMean"] == 0
    assert initial["fixedHingeMean"] > 0
    gap = np.array([0.0, 0.2, -2e-7, -0.1])
    result = _anchor_losses(gap, reference)
    assert result["initialCappedHingeMean"] == pytest.approx((0.01 + 1e-7 + 0.1) / 4)
    assert result["fixedHingeMean"] == pytest.approx((0.1 + 0.1000002 + 0.2) / 4)


@pytest.mark.parametrize(
    "gap, reference",
    [([], []), ([0.1], [0.1, 0.2]), ([float("nan")], [0.0]), ([0.0], [-2e-6])],
)
def test_anchor_cap_diagnostics_reject_invalid_reference(gap, reference):
    with pytest.raises(ValueError, match="reference gaps"):
        _anchor_losses(gap, reference)


def test_training_target_changes_do_not_enter_heldout_metrics(inputs):
    before = diagnostics(*inputs)
    _, datasets, namespace, _ = inputs
    for path in datasets.values():
        records = [json.loads(line) for line in path.read_text().splitlines()]
        for r in records:
            if round_split(namespace, r["roundId"]) == "train":
                r["returnA"], r["returnB"] = 5, -5
        write_pairs(path, records)
    after = diagnostics(*inputs)
    assert before["policies"] == after["policies"]
    assert before["labels"] == after["labels"]
    assert before["heldout"] == after["heldout"]
    assert before["inputHashes"] != after["inputHashes"]


@pytest.mark.parametrize("field", ["seat", "rowA", "roundId"])
def test_rejects_nonreturn_mismatches_even_when_float32_would_hide_them(inputs, field):
    _, datasets, _, _ = inputs
    path = datasets["incumbent"]
    records = [json.loads(line) for line in path.read_text().splitlines()]
    if field == "rowA":
        records[0][field][0] += 1e-12
    elif field == "seat":
        records[0][field] = (records[0][field] + 1) % 6
    else:
        records[0][field] = "another-round"
    write_pairs(path, records)
    with pytest.raises(ValueError, match="only in returns"):
        diagnostics(*inputs)


@pytest.mark.parametrize("head", ["reserve_weight", "base.residual_weight"])
def test_rejects_changed_inherited_head(inputs, head):
    weights, _, _, _ = inputs
    artifact = torch.load(weights["candidate"], weights_only=True)
    artifact["student"][head] += 0.1
    torch.save(artifact, weights["candidate"])
    with pytest.raises(ValueError, match="scalar heads"):
        diagnostics(*inputs)


def test_all_target_ties_have_null_accuracy_and_input_contract_is_strict(inputs):
    weights, datasets, namespace, anchors = inputs
    for path in datasets.values():
        records = [json.loads(line) for line in path.read_text().splitlines()]
        for r in records:
            r["returnA"] = r["returnB"] = 0
        write_pairs(path, records)
    result = diagnostics(*inputs)
    for policy in result["policies"].values():
        for metrics in policy["targets"].values():
            assert (
                metrics["nonTiedSignAccuracy"] is None and metrics["nonTiedPairs"] == 0
            )
    with pytest.raises(ValueError, match="Require initial"):
        diagnostics({"candidate": weights["candidate"]}, datasets, namespace, anchors)
    for invalid in (
        {},
        {"a": datasets["teacher"], "b": datasets["teacher"], "c": datasets["teacher"]},
    ):
        with pytest.raises(ValueError, match="one or two named"):
            diagnostics(weights, invalid, namespace, anchors)
    json.dumps(result, allow_nan=False)


def test_rejects_anchor_overlap_and_wrong_provenance(inputs):
    weights, datasets, namespace, anchors = inputs
    with np.load(anchors, allow_pickle=False) as archive:
        original = {k: archive[k].copy() for k in archive.files}
    overlap = copy.deepcopy(original)
    overlap["roundIds"][0] = "outcome-round-0"
    np.savez(anchors, **overlap)
    with pytest.raises(ValueError, match="source separation"):
        diagnostics(weights, datasets, namespace, anchors)
    metadata = json.loads(original["metadata"].item())
    metadata["policyWeightsHash"] = "0" * 64
    original["metadata"] = np.asarray(json.dumps(metadata))
    np.savez(anchors, **original)
    with pytest.raises(ValueError, match="provenance"):
        diagnostics(weights, datasets, namespace, anchors)


@pytest.mark.parametrize("label", ["teacher", "incumbent"])
def test_single_common_label_exactly_reproduces_two_label_metrics(inputs, label):
    weights, datasets, namespace, anchors = inputs
    paths = [*weights.values(), *datasets.values(), anchors]
    before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in paths}
    rng = torch.get_rng_state().clone()
    threads = torch.get_num_threads()
    both = diagnostics(*inputs)
    single = diagnostics(weights, {label: datasets[label]}, namespace, anchors)
    assert single["heldout"] == both["heldout"]
    assert single["labels"] == {label: both["labels"][label]}
    assert single["sourceHashes"] == both["sourceHashes"]
    assert single["inputHashes"] == {
        key: value
        for key, value in both["inputHashes"].items()
        if key
        != str(datasets["incumbent" if label == "teacher" else "teacher"].resolve())
    }
    for name, policy in single["policies"].items():
        expected = {
            **both["policies"][name],
            "targets": {label: both["policies"][name]["targets"][label]},
        }
        assert policy == expected
    assert before == {
        path: (path.read_bytes(), path.stat().st_mtime_ns) for path in paths
    }
    assert torch.equal(torch.get_rng_state(), rng)
    assert torch.get_num_threads() == threads
    json.dumps(single, allow_nan=False)


@pytest.mark.parametrize("invalid", ["nonfinite", "empty-heldout"])
def test_single_dataset_keeps_finite_and_whole_round_split_validation(inputs, invalid):
    weights, datasets, namespace, anchors = inputs
    path = datasets["incumbent"]
    records = [json.loads(line) for line in path.read_text().splitlines()]
    if invalid == "nonfinite":
        records[0]["returnA"] = float("nan")
    else:
        records = [
            record
            for record in records
            if round_split(namespace, record["roundId"]) == "train"
        ]
    write_pairs(path, records)
    with pytest.raises(ValueError):
        diagnostics(weights, {"incumbent": path}, namespace, anchors)


def test_single_dataset_rejects_input_mutation_during_scoring(inputs, monkeypatch):
    weights, datasets, namespace, anchors = inputs
    path = datasets["incumbent"]
    original = diagnostic_module._scores
    mutated = False

    def changed(network, rows):
        nonlocal mutated
        if not mutated:
            with path.open("a") as stream:
                stream.write("\n")
            mutated = True
        return original(network, rows)

    rng = torch.get_rng_state().clone()
    threads = torch.get_num_threads()
    monkeypatch.setattr(diagnostic_module, "_scores", changed)
    with pytest.raises(ValueError, match="changed during scoring"):
        diagnostics(weights, {"incumbent": path}, namespace, anchors)
    assert torch.equal(torch.get_rng_state(), rng)
    assert torch.get_num_threads() == threads


def test_optional_margin_metrics_use_exact_ties_and_all_row_normalization():
    predicted = np.asarray([2.0, 0.2, -0.2, 7.0, -1.0])
    target = np.asarray([1.0, 1.0, -1.0, 0.0, -1.0])
    plain = _ordering(predicted, target)
    metrics = _ordering(predicted, target, margin_diagnostics=True)
    assert metrics["targetTies"] == 1
    assert metrics["activeNonTiedPairs"] == 2
    assert metrics["satisfiedNonTiedPairs"] == 2
    assert metrics["squaredHingeLoss"] == pytest.approx((0.8**2 + 0.8**2) / 5 / 4)
    extra = {"activeNonTiedPairs", "satisfiedNonTiedPairs", "squaredHingeLoss"}
    assert set(metrics) == set(plain) | extra
    assert {key: value for key, value in metrics.items() if key not in extra} == plain
    assert metrics == _ordering(-predicted, -target, margin_diagnostics=True)
    ties = _ordering(predicted, np.zeros_like(target), margin_diagnostics=True)
    assert ties["targetTies"] == 5
    assert ties["activeNonTiedPairs"] == ties["satisfiedNonTiedPairs"] == 0
    assert ties["squaredHingeLoss"] == 0


def test_margin_diagnostics_are_explicit_opt_in_and_preserve_default_schema(inputs):
    weights, datasets, namespace, anchors = inputs
    labels = {"incumbent": datasets["incumbent"]}
    default = diagnostics(weights, labels, namespace, anchors)
    enabled = diagnostics(weights, labels, namespace, anchors, margin_diagnostics=True)
    extra = {"activeNonTiedPairs", "satisfiedNonTiedPairs", "squaredHingeLoss"}
    stripped = copy.deepcopy(enabled)
    for name, policy in stripped["policies"].items():
        metric = policy["targets"]["incumbent"]
        assert (
            metric["activeNonTiedPairs"]
            + metric["satisfiedNonTiedPairs"]
            + metric["targetTies"]
            == metric["pairs"]
        )
        assert not (extra & set(default["policies"][name]["targets"]["incumbent"]))
        for key in extra:
            metric.pop(key)
    assert stripped == default
    with pytest.raises(ValueError):
        diagnostics(weights, labels, namespace, anchors, margin_diagnostics=1)
