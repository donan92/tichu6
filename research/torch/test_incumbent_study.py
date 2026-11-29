import copy
import json

import pytest

from incumbent_study import verify_fits, verify_lineage, verify_pairs
from train import CALL_SCENARIOS, digest


def datasets(tmp_path):
    paths = [tmp_path / "teacher.jsonl", tmp_path / "incumbent.jsonl"]
    rows = []
    for index in range(56):
        a, b = [0.0] * 223, [0.0] * 223
        b[220] = 1.0
        rows.append(
            {
                "roundId": f"fresh-outcome:{index}",
                "scenario": CALL_SCENARIOS[index % 7],
                "seat": index % 6,
                "rowA": a,
                "rowB": b,
                "returnA": 0.1,
                "returnB": -0.2,
            }
        )
    paths[0].write_text("".join(json.dumps(r) + "\n" for r in rows))
    changed = copy.deepcopy(rows)
    for r in changed:
        r["returnA"] = -0.3
        r["returnB"] = 0.4
    paths[1].write_text("".join(json.dumps(r) + "\n" for r in changed))
    return paths, changed


def test_return_only_comparison_rejects_feature_and_seat_drift(tmp_path):
    paths, rows = datasets(tmp_path)
    assert verify_pairs(paths, "shared-fit", 56)["aligned"]
    rows[0]["seat"] = (rows[0]["seat"] + 1) % 6
    paths[1].write_text("".join(json.dumps(r) + "\n" for r in rows))
    with pytest.raises(ValueError, match="Only continuation"):
        verify_pairs(paths, "shared-fit", 56)
    paths, rows = datasets(tmp_path)
    rows[0]["rowA"][222] = 1
    paths[1].write_text("".join(json.dumps(r) + "\n" for r in rows))
    with pytest.raises(ValueError, match="inputs and splits"):
        verify_pairs(paths, "shared-fit", 56)


def continuation_reports():
    base = {
        "complete": True,
        "featureMode": "bomb-feature",
        "frozenHeadsUnchanged": True,
        "objective": "relative",
        "datasetHash": "labels-a",
        "initialHash": "same",
        "steps": 128,
        "sampleScheduleHash": "samples",
        "anchorScheduleHash": "anchors",
        "trainingSubset": {"heldoutIndicesHash": "split"},
        "anchorPairs": 32000,
        "contract": {
            "dataset": "teacher",
            "datasetHash": "labels-a",
            "feature_mode": "bomb-feature",
            "anchor_strength": 0.25,
            "objective": "relative",
        },
    }
    for key in ("initialMLPHash", "initialAdamHash", "frozenHeadsHash", "anchorsHash"):
        base[key] = base["contract"][key] = "a" * 64
    candidate = copy.deepcopy(base)
    candidate["datasetHash"] = "labels-b"
    candidate["contract"].update(dataset="incumbent", datasetHash="labels-b")
    return base, candidate


def test_trained_control_shares_exact_optimization_draws_and_both_heads():
    base, candidate = continuation_reports()
    assert verify_fits([base, candidate], 32000)["aligned"]
    for key, value in (
        ("sampleScheduleHash", "different"),
        ("steps", 127),
        ("anchorPairs", 31999),
        ("complete", False),
        ("frozenHeadsUnchanged", False),
        ("featureMode", "bomb-control"),
        ("initialAdamHash", "b" * 64),
    ):
        changed = copy.deepcopy(candidate)
        changed[key] = value
        with pytest.raises(ValueError):
            verify_fits([base, changed], 32000)
    candidate["contract"]["feature_mode"] = "bomb-control"
    with pytest.raises(ValueError, match="settings"):
        verify_fits([base, candidate], 32000)


def test_margin_comparison_changes_only_objective_and_keeps_identical_targets():
    base, _ = continuation_reports()
    candidate = copy.deepcopy(base)
    candidate["objective"] = candidate["contract"]["objective"] = "relative-hinge"
    assert verify_fits([base, candidate], 32000, "margin-preservation")["aligned"]
    with pytest.raises(ValueError):
        verify_fits([base, candidate], 32000)
    for key in ("dataset", "datasetHash", "anchor_strength"):
        changed = copy.deepcopy(candidate)
        changed["contract"][key] = "changed"
        with pytest.raises(ValueError):
            verify_fits([base, changed], 32000, "margin-preservation")
    changed = copy.deepcopy(candidate)
    changed["datasetHash"] = "different"
    with pytest.raises(ValueError, match="identical outcome"):
        verify_fits([base, changed], 32000, "margin-preservation")
    candidate["objective"] = "relative"
    with pytest.raises(ValueError, match="objectives"):
        verify_fits([base, candidate], 32000, "margin-preservation")


def anchor_reports():
    base, _ = continuation_reports()
    base["objective"] = "relative-hinge"
    base["contract"].update(
        dataset="incumbent",
        objective="relative-hinge",
        device="cpu",
        anchorContract={"policyWeightsHash": "b" * 64},
    )
    candidate = copy.deepcopy(base)
    reference = {
        "weightsHash": "b" * 64,
        "fullStateHash": "c" * 64,
        "initialMLPHash": base["initialMLPHash"],
        "frozenHeadsHash": base["frozenHeadsHash"],
        "device": "cpu",
        "pairs": 32000,
        "anchorsHash": base["anchorsHash"],
        "rawMinimumGap": 0.001,
        "rawMaximumGap": 0.4,
        "negativeGapPairs": 0,
        "tiedGapPairs": 0,
        "positiveGapPairs": 32000,
        "cap": 0.1,
        "orderTolerance": 1e-6,
    }
    candidate["anchorMode"] = "initial-capped"
    candidate["anchorReference"] = reference
    candidate["contract"].update(
        anchor_mode="initial-capped", anchorReference=copy.deepcopy(reference)
    )
    return base, candidate


def test_anchor_cap_changes_only_registered_anchor_contract():
    base, candidate = anchor_reports()
    assert verify_fits([base, candidate], 32000, "anchor-margin-cap")["aligned"]
    # The absent control field is the original fixed contract, not an unknown mode.
    assert "anchor_mode" not in base["contract"]
    for comparison in ("continuation", "margin-preservation"):
        with pytest.raises(ValueError):
            verify_fits([base, candidate], 32000, comparison)
    for key, value in (
        ("dataset", "different"),
        ("datasetHash", "different"),
        ("objective", "relative"),
        ("anchor_mode", "fixed"),
        ("anchor_strength", 0.0625),
        ("device", "mps"),
    ):
        changed = copy.deepcopy(candidate)
        changed["contract"][key] = value
        with pytest.raises(ValueError):
            verify_fits([base, changed], 32000, "anchor-margin-cap")
    changed = copy.deepcopy(candidate)
    changed["datasetHash"] = "different"
    with pytest.raises(ValueError, match="identical outcome"):
        verify_fits([base, changed], 32000, "anchor-margin-cap")
    for report in (base, candidate):
        report["contract"]["anchor_strength"] = 0.5
    with pytest.raises(ValueError, match="coefficient"):
        verify_fits([base, candidate], 32000, "anchor-margin-cap")


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("weightsHash", "d" * 64),
        ("fullStateHash", "not-a-hash"),
        ("initialMLPHash", "d" * 64),
        ("frozenHeadsHash", "d" * 64),
        ("anchorsHash", "d" * 64),
        ("device", "mps"),
        ("pairs", 31999),
        ("pairs", True),
        ("cap", 0.2),
        ("orderTolerance", 0.001),
        ("rawMinimumGap", -0.001),
        ("rawMinimumGap", float("nan")),
        ("rawMaximumGap", float("inf")),
        ("rawMaximumGap", -0.1),
        ("negativeGapPairs", -1),
        ("tiedGapPairs", True),
        ("positiveGapPairs", 31999),
    ],
)
def test_anchor_reference_is_bound_to_shared_initial_inputs(key, value):
    base, candidate = anchor_reports()
    # Keep report and contract mutually consistent, so provenance is tested too.
    candidate["anchorReference"][key] = value
    candidate["contract"]["anchorReference"][key] = value
    with pytest.raises(ValueError, match="reference"):
        verify_fits([base, candidate], 32000, "anchor-margin-cap")


def test_anchor_reference_requires_complete_matching_metadata():
    base, candidate = anchor_reports()
    candidate["anchorMode"] = "fixed"
    with pytest.raises(ValueError, match="reference"):
        verify_fits([base, candidate], 32000, "anchor-margin-cap")
    base, candidate = anchor_reports()
    candidate["anchorReference"]["fullStateHash"] = "e" * 64
    with pytest.raises(ValueError, match="reference"):
        verify_fits([base, candidate], 32000, "anchor-margin-cap")
    base, candidate = anchor_reports()
    for location in (candidate, candidate["contract"]):
        del location["anchorReference"]["fullStateHash"]
    with pytest.raises(ValueError, match="reference"):
        verify_fits([base, candidate], 32000, "anchor-margin-cap")


def test_valid_but_mislabeled_ancestor_cannot_count_as_second_seed(tmp_path):
    path = tmp_path / "initial.json"
    path.write_text(json.dumps({"modelSeed": 52793}))
    record = {"path": str(path), "hash": digest(path)}
    verify_lineage(record, 52793)
    with pytest.raises(ValueError, match="lineage"):
        verify_lineage(record, 84211)
