import sys
import time
from threading import Event

import pytest

from train_local import command
from train_local_pipeline import prefetch


def test_lookahead_overlaps_and_is_bounded():
    second_started, release_second, second_done, cancelled = (Event() for _ in range(4))
    started = []

    def produce(item, stop):
        started.append(item)
        if item == 2:
            second_started.set()
            while not release_second.wait(0.01):
                if stop.is_set():
                    cancelled.set()
                    return item
            second_done.set()
        return item

    with prefetch([1, 2, 3], produce) as roots:
        assert next(roots) == 1
        assert second_started.wait(2)
        # Consumer can fit chunk1 while producer is working on chunk2.
        assert started == [1, 2]
        release_second.set()
        assert second_done.wait(2)
        assert started == [1, 2]  # no unbounded queue or chunk3 yet
        assert list(roots) == [2, 3]
    assert not cancelled.is_set()


def test_consumer_failure_cancels_active_producer():
    started, exited = Event(), Event()

    def produce(item, stop):
        if item == 2:
            started.set()
            assert stop.wait(2)
            exited.set()
        return item

    with (
        pytest.raises(ValueError, match="fit failed"),
        prefetch([1, 2], produce) as roots,
    ):
        assert next(roots) == 1
        assert started.wait(2)
        raise ValueError("fit failed")
    assert exited.is_set()


def test_producer_failure_never_yields_incomplete_chunk():
    def produce(item, stop):
        if item == 2:
            raise ValueError("audit failed")
        return item

    with prefetch([1, 2], produce) as roots:
        assert next(roots) == 1
        with pytest.raises(ValueError, match="audit failed"):
            next(roots)


def test_command_cancellation_reaps_child(tmp_path):
    stop = Event()
    stop.set()
    with pytest.raises(InterruptedError):
        command(
            [sys.executable, "-c", "import time; time.sleep(60)"],
            tmp_path / "cancel.log",
            time.time() + 60,
            tmp_path,
            stop,
        )


def test_command_deadline_stops_child(tmp_path):
    with pytest.raises(TimeoutError):
        command(
            [sys.executable, "-c", "import time; time.sleep(60)"],
            tmp_path / "deadline.log",
            time.time() - 1,
            tmp_path,
        )


def test_command_failure_is_not_success(tmp_path):
    with pytest.raises(RuntimeError, match="Command failed"):
        command(
            [sys.executable, "-c", "raise SystemExit(2)"],
            tmp_path / "error.log",
            time.time() + 10,
            tmp_path,
        )


def test_chunk_partition_and_audit_boundary(tmp_path, monkeypatch):
    import train_local_pipeline as pipeline

    calls = []

    def generate(out, config, runtime, deadline, split, games, cancel):
        calls.append((split, games))
        return out / split

    monkeypatch.setattr(pipeline, "generate_data", generate)
    config = {
        "train": 130,
        "chunk_games": 64,
        "min_free_gib": 0,
        "artifacts": {"parent.json": "sealed-parent"},
    }
    with pipeline.pipelined_roots(
        tmp_path, config, tmp_path, time.time() + 10
    ) as roots:
        assert [p.name for p in roots] == ["train-0000", "train-0001", "train-0002"]
    assert calls == [("train-0000", 64), ("train-0001", 64), ("train-0002", 2)]
