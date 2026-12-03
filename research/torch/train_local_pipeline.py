"""One-chunk lookahead: CPU generation overlaps GPU fitting of sealed data."""

import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event

import train_local as local


def generate_data(out, config, runtime, deadline, split, games, cancel=None):
    started = time.time()
    root = out / split
    pass_args = (
        ["--action-space", "pass", "--card-base", str(out / "card-base.json")]
        if config.get("action_space") == "pass"
        else []
    )
    for name, args in (
        (
            "generate",
            [
                "node",
                str(runtime / "research/day-program/choice-generator.mjs"),
                "--out",
                str(root),
                "--model",
                str(out / "reference.json"),
                "--parent",
                str(out / "parent.json"),
                "--parent-threshold",
                str(config["threshold"]),
                "--namespace",
                f"{config['namespace']}:{split}",
                "--games",
                str(games),
                "--actors",
                str(config["actors"]),
                "--deadline",
                str(deadline),
                "--fast-history",
                *pass_args,
            ],
        ),
        (
            "audit",
            ["node", str(runtime / "research/day-program/choice-audit.mjs"), str(root)],
        ),
    ):
        if cancel is not None and cancel.is_set():
            raise InterruptedError("Pipeline cancelled")
        local.verify_runtime(runtime)
        local.verify_artifacts(out, config["artifacts"])
        local.command(args, out / f"{name}-{split}.log", deadline, runtime, cancel)
    local.verify_artifacts(out, config["artifacts"])
    local.atomic(
        out / f"{split}-timing.json",
        {"startedAt": started, "sealedAt": time.time(), "games": games},
    )
    return root


@contextmanager
def prefetch(items, produce):
    """At most one future beyond the currently consumed chunk; cancel on exit."""
    stop = Event()
    executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="training-data")

    def ready():
        iterator = iter(items)
        item = next(iterator, None)
        if item is None:
            return
        pending = executor.submit(produce, item, stop)
        while True:
            result = pending.result()
            item = next(iterator, None)
            if item is not None:
                pending = executor.submit(produce, item, stop)
            yield result
            if item is None:
                break

    roots = ready()
    try:
        yield roots
    finally:
        stop.set()
        roots.close()
        executor.shutdown(wait=True, cancel_futures=True)


@contextmanager
def pipelined_roots(out, config, runtime, deadline):
    chunks = [
        (f"train-{index:04}", min(config["chunk_games"], config["train"] - start))
        for index, start in enumerate(range(0, config["train"], config["chunk_games"]))
    ]
    local.atomic(
        out / "pipeline.json",
        {
            "chunks": [{"directory": name, "games": games} for name, games in chunks],
            "prefetch": 1,
            "parentSHA256": config["artifacts"]["parent.json"],
        },
    )

    def produce(item, stop):
        name, games = item
        if shutil.disk_usage(out).free < config["min_free_gib"] * 1024**3:
            raise OSError("Pipeline disk headroom exhausted")
        return generate_data(out, config, runtime, deadline, name, games, stop)

    with prefetch(chunks, produce) as roots:
        yield roots
