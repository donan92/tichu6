import hashlib
import json

import numpy as np
import pytest

import day_tensor_memory as memory
import train_day_expanded as learner


def manifests(tmp_path, engineering=False, samples=100):
    spec = learner.schedule(engineering)
    roots = (tmp_path / "train", tmp_path / "validation")
    for root, games, namespace in zip(
        roots, spec["counts"], spec["namespaces"], strict=True
    ):
        root.mkdir()
        raw = json.dumps(
            {
                "status": "complete",
                "games": games,
                "completedGames": games,
                "namespace": namespace,
                "samples": samples,
                "featureCount": 401,
                "featureVersion": "day-choice-public-v1",
                "parentSHA256": learner.PARENT_SHA256,
                "parentThreshold": 10,
            }
        ).encode()
        (root / "manifest.json").write_bytes(raw)
        (root / "audit.json").write_text(
            json.dumps(
                {"passed": True, "manifestSHA256": hashlib.sha256(raw).hexdigest()}
            )
        )
    return roots


def test_memory_budget_is_checked_without_loading_any_shards(tmp_path):
    roots = manifests(tmp_path, samples=1000000)
    snapshot = {"availableBytes": 56 * memory.GIB, "swapBytes": 0}
    result = memory.tensor_budget(roots, snapshot)
    assert result["tensorBytes"] == 2000000 * (4 * (401 * 4 + 4 + 1 + 4) + 8)
    assert result["estimatedPeakBytes"] == 2 * result["tensorBytes"] + 4 * memory.GIB
    with pytest.raises(MemoryError, match="headroom"):
        memory.tensor_budget(
            roots,
            {
                **snapshot,
                "availableBytes": result["estimatedPeakBytes"] + 8 * memory.GIB - 1,
            },
        )
    # No data shard exists: acceptance/rejection only reads sealed manifests.
    for root in roots:
        assert len(list(root.iterdir())) == 2


def test_oversized_or_unsealed_inputs_fail_before_allocation(tmp_path):
    roots = manifests(tmp_path, samples=9000000)
    with pytest.raises(MemoryError):
        memory.tensor_budget(roots, {"availableBytes": 1024 * memory.GIB})
    (roots[0] / "manifest.json").write_text(
        (roots[0] / "manifest.json").read_text() + " "
    )
    with pytest.raises(ValueError, match="Unsealed"):
        memory.tensor_budget(roots, {"availableBytes": 1024 * memory.GIB})


def test_chunked_normalization_preserves_exact_values_and_original_buffer():
    rng = np.random.default_rng(17)
    values = rng.normal(size=(15, 4, 401)).astype(np.float32)
    mean = rng.normal(size=401).astype(np.float32)
    scale = np.maximum(rng.uniform(size=401), 0.05).astype(np.float32)
    expected = (values.copy() - mean) / scale
    pointer = values.ctypes.data
    actual = memory.normalize_in_place(values, mean, scale, chunk=4)
    assert actual is values and actual.ctypes.data == pointer
    np.testing.assert_array_equal(actual, expected)
    for invalid in (values.astype(np.float64), values[:, :, ::-1]):
        with pytest.raises(ValueError):
            memory.normalize_in_place(invalid, mean, scale)
    values[0, 0, 0] = np.nan
    with pytest.raises(ValueError, match="Nonfinite"):
        memory.normalize_in_place(values, mean, scale)


def test_live_memory_guard_detects_swap_growth_and_lost_headroom():
    initial = {"swapBytes": 100}
    current = {"swapBytes": 100, "availableBytes": 8 * memory.GIB}
    memory.check_live_memory(initial, current)
    for invalid in (
        {**current, "swapBytes": 101},
        {**current, "availableBytes": 8 * memory.GIB - 1},
    ):
        with pytest.raises(MemoryError):
            memory.check_live_memory(initial, invalid)


def test_macos_memory_parser_is_conservative_and_rejects_unknown_output(monkeypatch):
    def output(command, **kwargs):
        assert kwargs["timeout"] == 10
        return {
            "hw.memsize": "68719476736",
            "-Q": "System-wide memory free percentage: 89%",
            "vm.swapusage": "total = 0.00M used = 0.00M free = 0.00M",
        }[command[-1]]

    monkeypatch.setattr(memory.subprocess, "check_output", output)
    measured = memory.system_memory()
    assert measured["availableBytes"] == 64 * memory.GIB * 89 // 100
    assert measured["swapBytes"] == 0
    monkeypatch.setattr(memory.subprocess, "check_output", lambda *args, **kwargs: "64")
    with pytest.raises(ValueError):
        memory.system_memory()


@pytest.mark.parametrize("engineering", [False, True])
def test_registered_populations_seeds_and_snapshots_never_mix(tmp_path, engineering):
    roots = manifests(tmp_path, engineering)
    spec = learner.validate_inputs(roots, engineering)
    assert len(learner.RATES) * len(learner.ANCHORS) * len(spec["seeds"]) * len(
        spec["snapshots"]
    ) == (8 if engineering else 16)
    assert set(learner.schedule(True)["seeds"]).isdisjoint(learner.SEEDS)
    with pytest.raises(ValueError, match="population"):
        learner.validate_inputs(roots, not engineering)
    data = json.loads((roots[0] / "manifest.json").read_text())
    data["completedGames"] -= 1
    (roots[0] / "manifest.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="population"):
        learner.validate_inputs(roots, engineering)
