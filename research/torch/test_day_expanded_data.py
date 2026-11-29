import json
from pathlib import Path

import pytest

import generate_day_expanded as stage


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def receipt(root, session):
    write(
        root / "exit-receipt.json",
        {
            "exitCode": 0,
            "verifiedSession": session,
            **{
                name: stage.digest(root / name)
                for name in ("manifest.json", "status.json")
            },
        },
    )


def fixture(tmp_path, monkeypatch):
    runtime, root, out = (tmp_path / name for name in ("runtime", "root", "out"))
    write(runtime / "sources.json", {})
    write(root / "teacher-preservation/manifest.json", {})
    write(root / "teacher-preservation/status.json", {"status": "complete"})
    receipt(root / "teacher-preservation", 77413)
    parent = root / "neural-scale/fit/model-202611296-04.json"
    write(parent, {"test": True})
    monkeypatch.setattr(stage, "PARENT_SHA256", stage.digest(parent))
    write(root / "neural-scale/reference.json", {"parameters": [1]})
    write(
        root / "scale-development/manifest.json",
        {
            "models": [{}] * 16 + [{"threshold": 10, "parameters": [1]}],
        },
    )
    monkeypatch.setattr(stage.time, "time", lambda: 100)
    monkeypatch.setattr(stage, "TRAINING_END", 100000)
    return runtime, root, out


def benchmark(root, elapsed=100):
    folder = root / "expanded-engineering"
    write(folder / "manifest.json", {"sources": {}})
    hashes = {}
    for split, games in zip(
        ("train", "validation"), stage.COUNTS["benchmark"], strict=True
    ):
        directory = folder / split
        write(
            directory / "manifest.json",
            {
                "status": "complete",
                "games": games,
                "completedGames": games,
                "actors": 16,
                "parentSHA256": stage.PARENT_SHA256,
                "parentThreshold": 10,
                "elapsedMs": elapsed * 1000,
            },
        )
        write(
            directory / "audit.json",
            {
                "passed": True,
                "manifestSHA256": stage.digest(directory / "manifest.json"),
            },
        )
        hashes.update(
            {
                f"{split}/{name}": stage.digest(directory / name)
                for name in ("manifest.json", "audit.json")
            }
        )
    write(
        folder / "status.json",
        {
            "status": "complete",
            "mode": "benchmark",
            "phases": [0] * 4,
            "completedArtifacts": hashes,
        },
    )
    receipt(folder, 123)
    return folder


@pytest.mark.parametrize("mode", ["benchmark", "collect"])
def test_exact_counts_namespaces_and_exit_guarded_phases(tmp_path, monkeypatch, mode):
    runtime, root, out = fixture(tmp_path, monkeypatch)
    benchmark(root)
    calls = []

    def execute(command, *_args):
        calls.append(command)
        if "--out" in command:
            folder = Path(command[command.index("--out") + 1])
            write(folder / "manifest.json", {"complete": True})
        else:
            write(Path(command[-1]) / "audit.json", {"passed": True})

    monkeypatch.setattr(stage, "execute", execute)
    stage.run(runtime, root, out, mode)
    assert len(calls) == 4
    assert json.loads((out / "status.json").read_text())["status"] == "complete"
    for command, games, split in zip(
        calls[::2], stage.COUNTS[mode], ("TRAIN", "validation"), strict=True
    ):
        assert command[command.index("--games") + 1] == str(games)
        assert command[command.index("--actors") + 1] == "16"
        prefix = "engineering" if mode == "benchmark" else "parent"
        assert command[
            command.index("--namespace") + 1
        ] == f"day-expanded-{prefix}-{split}-20261129-" + (
            "v1" if mode == "benchmark" else "v2"
        )
    with pytest.raises(FileExistsError):
        stage.run(runtime, root, out, mode)


def test_budget_reserves_fit_and_final_time(tmp_path, monkeypatch):
    _, root, _ = fixture(tmp_path, monkeypatch)
    folder = benchmark(root)
    result = stage.budget(folder, 100)
    assert result["deadline"] == stage.TRAINING_END - 7200
    assert result["budgetSeconds"] == pytest.approx(200 * 80 * 1.3 + 1200)
    with pytest.raises(TimeoutError, match="reserve"):
        stage.budget(folder, result["deadline"] - result["budgetSeconds"])


@pytest.mark.parametrize("mutation", ["receipt", "status", "split", "audit", "runtime"])
def test_mutated_prerequisites_rejected_before_actors(tmp_path, monkeypatch, mutation):
    runtime, root, out = fixture(tmp_path, monkeypatch)
    folder = benchmark(root)
    if mutation == "receipt":
        write(folder / "exit-receipt.json", {"exitCode": 1, "verifiedSession": 123})
    elif mutation == "runtime":
        write(folder / "manifest.json", {"sources": {"changed": "source"}})
        receipt(folder, 123)
    else:
        path = {
            "status": folder / "status.json",
            "split": folder / "train/manifest.json",
            "audit": folder / "train/audit.json",
        }[mutation]
        path.write_text(path.read_text() + " ")
    monkeypatch.setattr(
        stage, "execute", lambda *_args: pytest.fail("unexpected actor")
    )
    with pytest.raises(ValueError):
        stage.run(runtime, root, out, "collect")
    assert not out.exists()


def test_child_failure_stops_following_phases(tmp_path, monkeypatch):
    runtime, root, out = fixture(tmp_path, monkeypatch)
    calls = []

    def fail(*args):
        calls.append(args)
        raise RuntimeError("failed child")

    monkeypatch.setattr(stage, "execute", fail)
    with pytest.raises(RuntimeError):
        stage.run(runtime, root, out, "benchmark")
    assert len(calls) == 1
    assert json.loads((out / "status.json").read_text())["status"] == "failed"
