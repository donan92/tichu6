import json

import pytest

import explore_local


def test_invalid_budget_does_not_launch():
    for argv in (["--rounds", "3"], ["--actors", "0"], ["--hours", "nan"]):
        with pytest.raises(ValueError):
            explore_local.main(argv)


def test_dry_run_has_fresh_exploration_only_namespace(capsys):
    explore_local.main(["--dry-run"])
    first = json.loads(capsys.readouterr().out)
    explore_local.main(["--dry-run"])
    second = json.loads(capsys.readouterr().out)
    assert first["pairs"] == 1000
    assert first["namespace"] != second["namespace"]
    assert first["scope"] == "exploratory-rollouts-not-policy-validation"
