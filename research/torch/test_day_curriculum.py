import copy

import numpy as np
import pytest

from train_day_curriculum import batches, validate_splits, weighted_normalization


def test_control_and_replay_have_identical_natural_order_and_optimizer_steps():
    control = list(batches(2001, 17, 42, 2, False))
    replay = list(batches(2001, 17, 42, 2, True))
    assert len(control) == len(replay) == 3
    for (natural, absent), (matched, stress) in zip(control, replay, strict=True):
        np.testing.assert_array_equal(natural, matched)
        assert len(absent) == 0
        assert len(stress) == (len(natural) + 2) // 3
        assert stress.min() >= 0 and stress.max() < 17
    np.testing.assert_array_equal(
        np.sort(np.concatenate([x[0] for x in replay])), np.arange(2001)
    )
    again = list(batches(2001, 17, 42, 2, True))
    for first, second in zip(replay, again, strict=True):
        for a, b in zip(first, second, strict=True):
            np.testing.assert_array_equal(a, b)
    assert not np.array_equal(replay[0][0], next(batches(2001, 17, 42, 3, True))[0])


def test_replay_stream_does_not_repeat_before_exhaustion():
    result = list(batches(1536, 600, 1, 1, True))
    stress = np.concatenate([x[1] for x in result])
    assert len(stress) == len(np.unique(stress)) == 512
    for values in ((0, 1, 1), (1, 0, 1), (1, 1, 0)):
        with pytest.raises(ValueError):
            list(batches(values[0], values[1], 1, values[2], True))


def test_weighted_training_moments_ignore_padding_and_use_exact_mixture():
    def data(values):
        return {
            "x": np.array([[values, [10000.0, 10000.0]]], dtype=np.float32),
            "mask": np.array([[True, False]]),
        }

    natural, stress = data([0.0, 2.0]), data([4.0, 2.0])
    mean, scale = weighted_normalization(natural, stress, 0.25)
    np.testing.assert_allclose(mean, [1.0, 2.0])
    np.testing.assert_allclose(scale, [np.sqrt(3), 0.05])
    control_mean, control_scale = weighted_normalization(natural, None, 0)
    np.testing.assert_allclose(control_mean, [0.0, 2.0])
    np.testing.assert_allclose(control_scale, [0.05, 0.05])
    with pytest.raises(ValueError):
        weighted_normalization(natural, stress, 1)


def splits():
    result = {}
    for name in ("natural", "stress", "naturalValidation", "stressValidation"):
        stress = name.startswith("stress")
        result[name] = {
            "deals": {name},
            "x": np.zeros((1, 4, 401)),
            "manifest": {
                "namespace": name,
                "modelSHA256": "same",
                **({"curriculum": "declaration-v1"} if stress else {}),
            },
            "categories": {
                f"{kind}-{role}": 500
                for kind in ("small", "large")
                for role in ("own", "teammate", "opponent")
            },
        }
    return result


def test_all_split_intersections_and_coverage_are_checked():
    data = splits()
    validate_splits(data)
    for left in data:
        for right in data:
            if left == right:
                continue
            bad = copy.deepcopy(data)
            bad[right]["deals"] = bad[left]["deals"]
            with pytest.raises(ValueError, match="overlap"):
                validate_splits(bad)
    for mutation, message in (
        (lambda d: d["stress"]["manifest"].update(namespace="natural"), "overlap"),
        (lambda d: d["stress"]["manifest"].update(modelSHA256="other"), "policies"),
        (
            lambda d: d["natural"]["manifest"].update(curriculum="declaration-v1"),
            "mislabeled",
        ),
        (lambda d: d["stress"]["categories"].update({"large-own": 499}), "coverage"),
        (
            lambda d: d["stressValidation"]["categories"].update({"large-own": 49}),
            "coverage",
        ),
    ):
        bad = copy.deepcopy(data)
        mutation(bad)
        with pytest.raises(ValueError, match=message):
            validate_splits(bad)
