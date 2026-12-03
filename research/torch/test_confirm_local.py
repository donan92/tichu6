import json

import pytest

import confirm_local as confirm


@pytest.fixture
def series(tmp_path, monkeypatch):
    monkeypatch.setattr(confirm.local, "ROOT", tmp_path)
    monkeypatch.setattr(confirm.local, "verify_runtime", lambda _: {})
    root = tmp_path / "series"
    root.mkdir()
    (root / "runtime").mkdir()
    first, best = root / "first", root / "best"
    first.mkdir()
    best.mkdir()
    for path, content in (
        (first / "parent.json", "original"),
        (first / "reference.json", "reference"),
        (best / "candidate.json", "candidate"),
        (best / "reference.json", "reference"),
    ):
        path.write_text(content)
    hashes = {
        n: confirm.local.digest(first / n) for n in ("parent.json", "reference.json")
    }
    (first / "manifest.json").write_text(json.dumps({"artifacts": hashes}))
    sha = confirm.local.digest(best / "candidate.json")
    (best / "selection.json").write_text(json.dumps({"candidateSHA256": sha}))
    (root / "series.json").write_text(
        json.dumps(
            {
                "champion": {
                    "path": str(best / "candidate.json"),
                    "sha256": sha,
                    "reference": str(best / "reference.json"),
                },
                "cycles": [
                    {"directory": str(first), "status": "complete", "promoted": False},
                    {"directory": str(best), "status": "complete", "promoted": True},
                ],
            }
        )
    )
    return root


def test_select_uses_original_baseline_and_fixed_candidate(series):
    result = confirm.select(series)
    assert result["parent.json"] == series / "first/parent.json"
    assert result["candidate.json"] == series / "best/candidate.json"


@pytest.mark.parametrize(
    "file", ["best/candidate.json", "first/parent.json", "best/reference.json"]
)
def test_changed_artifacts_rejected(series, file):
    (series / file).write_text("tampered")
    with pytest.raises(ValueError):
        confirm.select(series)


def test_no_learning_or_writes_in_dry_run(series, capsys):
    confirm.main(["--series", str(series), "--dry-run"])
    config = json.loads(capsys.readouterr().out)
    assert config["pairs"] == 8192
    assert config["actors"] == 4
    assert not (series.parent / ".research-private").exists()


def test_full_confirmation_cannot_be_rerolled(series, monkeypatch):
    def evaluate(out, config, runtime, deadline):
        assert (out / "parent.json").read_text() == "original"
        assert (out / "candidate.json").read_text() == "candidate"

    def command(args, log, deadline, cwd):
        (log.parent / "report.json").write_text(
            json.dumps(
                {
                    "eligibleForReview": True,
                    "deploymentAuthorized": False,
                    "statistics": {},
                }
            )
        )

    monkeypatch.setattr(confirm.local, "evaluate_matches", evaluate)
    monkeypatch.setattr(confirm.local, "command", command)
    before = (series / "series.json").read_bytes()
    confirm.main(["--series", str(series)])
    out = next((series.parent / ".research-private").iterdir())
    assert json.loads((out / "confirmation.json").read_text())["confirmedImprovement"]
    assert (series / "series.json").read_bytes() == before
    with pytest.raises(ValueError, match="already exists"):
        confirm.main(["--series", str(series)])


def test_incomplete_evaluation_cannot_create_confirmation(series, monkeypatch):
    def fail(*args):
        raise TimeoutError("deadline")

    monkeypatch.setattr(confirm.local, "evaluate_matches", fail)
    with pytest.raises(TimeoutError):
        confirm.main(["--series", str(series), "--smoke"])
    out = next((series.parent / ".research-private").iterdir())
    assert not (out / "confirmation.json").exists()
    assert json.loads((out / "status.json").read_text())["status"] == "incomplete"


def test_pass_confirmation_keeps_fixed_card_base_and_marks_expanded_policy(
    series, capsys
):
    best = series / "best"
    base = best / "card-base.json"
    base.write_text((series / "first/parent.json").read_text())
    (best / "manifest.json").write_text(
        json.dumps(
            {
                "action_space": "pass",
                "artifacts": {"card-base.json": confirm.local.digest(base)},
            }
        )
    )
    confirm.main(["--series", str(series), "--dry-run"])
    config = json.loads(capsys.readouterr().out)
    assert config["action_space"] == "pass"
    assert config["pass_parent_active"] is False
    assert config["namespace"].endswith("-pass-v1")
    base.write_text("changed")
    with pytest.raises(ValueError, match="card base"):
        confirm.select(series)
