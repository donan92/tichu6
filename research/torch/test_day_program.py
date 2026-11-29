import pickle
import time
from pathlib import Path

import numpy as np
import pytest

from day_program import CENTER, Bridge, cma, favorite_parameters, parameters, summary


def test_coordinates_keep_initializer_and_bounded_blend():
    assert parameters(np.zeros(9)) == CENTER.tolist()
    assert parameters([0] * 8 + [2])[8] == 1
    for invalid in ([0] * 8 + [3], [0] * 8 + [-1], [4] + [0] * 8):
        with pytest.raises(ValueError):
            parameters(invalid)
    with pytest.raises(ValueError):
        parameters([float("nan")] * 9)


def test_optimizer_can_checkpoint_without_losing_distribution():
    optimizer = cma.CMAEvolutionStrategy(
        [0] * 8 + [0.1],
        0.6,
        {
            "seed": 202611291,
            "popsize": 24,
            "bounds": [[-3] * 8 + [0], [3] * 8 + [2]],
            "verbose": -9,
            "verb_log": 0,
            "verb_disp": 0,
        },
    )
    population = optimizer.ask()
    optimizer.tell(population, [float(np.square(row).sum()) for row in population])
    restored = pickle.loads(optimizer.pickle_dumps())
    np.testing.assert_array_equal(restored.mean, optimizer.mean)
    assert restored.countiter == 1
    assert restored.sigma == optimizer.sigma
    assert all(len(parameters(row)) == 9 for row in restored.ask())
    restored.mean[0] = 30
    favorite = favorite_parameters(restored)
    assert -2.5 <= favorite[0] <= 3.5
    assert restored.mean[0] == 30, "Export must not mutate the live optimizer"


def test_actual_node_bridge_returns_complete_mirrored_baseline(tmp_path):
    root = Path(__file__).resolve().parents[2]
    bridge = Bridge(root, 2, tmp_path, time.time() + 60)
    try:
        result = bridge.request(
            namespace="unit-python-day-bridge", models=[CENTER.tolist()], pairs=2
        )
        report = summary(result["models"][0])
        assert report["pairs"] == 2
        assert report["meanMargin"] == 0
        assert report["winRate"] == 0.5
        assert report["rounds"] == 4
        assert report["moves"] > 0
    finally:
        bridge.close()
    assert bridge.child.returncode == 0
