"""Journaled CPU inference coordinator for two matched continuation datasets.

Only completion.json publishes a usable dataset. Failed directories and their
fsynced synthetic events are retained; generation never overwrites or resumes.
"""

import asyncio
import base64
import hashlib
import json
import os
import platform
import shutil
import subprocess
import time
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch

from bomb_model import decode_bomb_rows, load_bomb_student
from counterfactual_eval import BOMB_SOURCES, SOURCES, STRUCTURE_SOURCES, predict
from structure_calibrate import tensor_state_hash, verify_calibrated_ancestor
from train import digest

ROOT = Path(__file__).resolve().parents[2]
SOURCE_FILES = tuple(
    dict.fromkeys(
        (
            *SOURCES,
            *STRUCTURE_SOURCES,
            *BOMB_SOURCES,
            "research/torch/counterfactual_fit.py",
            "research/torch/imitation_fit.py",
            "research/torch/structure_calibrate.py",
            "research/torch/incumbent-data.mjs",
            "research/torch/incumbent_data.py",
        )
    )
)
MAX_BYTES = 500 * 1024 * 1024


class DeadlineReached(TimeoutError):
    pass


@dataclass(frozen=True)
class Config:
    initial: Path  # Completed bomb-feature report.json, not an unchecked tensor file.
    out: Path
    namespace: str
    deadline: float
    pairs: int = 4096
    anchors: int = 32000
    seed: int = 0
    actors: int = 1
    node: str = "node"


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _read(path):
    return json.loads(Path(path).read_text())


def _check_deadline(deadline):
    if time.time() >= deadline:
        raise DeadlineReached("Generation deadline reached")


def _publish(path, write):
    """Atomic no-replace hard-link publication on the same filesystem."""
    partial = path.with_name(path.name + ".partial")
    with partial.open("xb") as stream:
        os.chmod(partial, 0o600)
        write(stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.link(partial, path)
    partial.unlink()
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _publish_json(path, value):
    _publish(path, lambda stream: stream.write((_json(value) + "\n").encode()))


def validate(config):
    if (
        not isinstance(config.namespace, str)
        or not 1 <= len(config.namespace) <= 160
        or "\n" in config.namespace
        or "\r" in config.namespace
        or type(config.pairs) is not int
        or not 1 <= config.pairs <= 16384
        or type(config.anchors) is not int
        or not 1 <= config.anchors <= 32000
        or type(config.seed) is not int
        or not 0 <= config.seed <= 2**32 - 1
        or config.actors != 1
        or type(config.actors) is not int
        or not np.isfinite(config.deadline)
        or config.deadline <= 0
    ):
        raise ValueError("Invalid incumbent generation configuration; serial actors=1")
    if not shutil.which(config.node):
        raise ValueError("Node executable unavailable")


def load_completed_incumbent(report_path):
    """Bind the complete 223 scorer and both inherited learned coefficients."""
    report_path = Path(report_path).resolve()
    completion_path = report_path.with_name("completion.json")
    report, completion = _read(report_path), _read(completion_path)
    if (
        report.get("complete") is not True
        or report.get("baseUnchanged") is not True
        or report.get("featureMode") != "bomb-feature"
        or completion.get("reportHash") != digest(report_path)
        or completion.get("weightsHash") != report.get("weightsHash")
        or digest(report["weights"]) != report["weightsHash"]
        or digest(report["contract"]["initial"]) != report["initialHash"]
    ):
        raise ValueError("Expected intact completed bomb-feature report")
    initial_path = Path(report["contract"]["initial"])
    initial = _read(initial_path)
    verify_calibrated_ancestor(initial)
    ancestor = _read(initial["calibrationReport"])
    network = load_bomb_student(report["weights"], "bomb-feature", device="cpu")
    if (
        float(network.reserve_weight) != report["reserveWeight"]
        or float(network.base.residual_weight) != ancestor["residualWeight"]
        or tensor_state_hash(network.base.state_dict()) != report["baseWeightsHash"]
        or any(parameter.requires_grad for parameter in network.parameters())
    ):
        raise ValueError("Incumbent scorer or inherited coefficients changed")
    artifacts = [
        report_path,
        completion_path,
        Path(report["weights"]),
        initial_path,
        Path(initial["calibrationReport"]),
        Path(initial["calibrationReport"]).with_name("completion.json"),
        Path(initial["weights"]),
        Path(initial["warmInitial"]),
    ]
    warm = _read(initial["warmInitial"])
    artifacts.extend(Path(warm[key]) for key in ("weights", "anchors"))
    return network, {
        "report": str(report_path),
        "weightsHash": report["weightsHash"],
        "tensorHash": tensor_state_hash(network.state_dict()),
        "residualWeight": float(network.base.residual_weight),
        "reserveWeight": float(network.reserve_weight),
        "artifacts": {str(path): digest(path) for path in artifacts},
    }


def _rows(chosen, other):
    raw = np.asarray([chosen, other], dtype=np.float64)
    if raw.shape != (2, 223):
        raise ValueError("Expected two full223 feature rows")
    if (
        not np.isfinite(raw).all()
        or np.abs(raw[:, :221]).max() > 10000
        or np.any((raw[:, 221] < 0) | (raw[:, 221] > 1))
        or not np.isin(raw[:, 222], (0, 1)).all()
    ):
        raise ValueError("Invalid original full223 feature values")
    array = raw.astype("<f4")
    # Reuse the production research decoder's finite/range/binary contract.
    decode_bomb_rows(base64.b64encode(array.tobytes()).decode())
    if np.array_equal(array[0, :221], array[1, :221]):
        raise ValueError("Indistinguishable physical-copy pair")
    return array


def assemble(config, journal, network, manifest):
    """Reconstruct only from durable events; never replay games for reporting."""
    pairs = {"incumbent": [], "teacher": []}
    anchors, anchor_ids, anchor_scenarios, anchor_seats = [], [], [], []
    alignment = hashlib.sha256()
    source_hashes = {kind: hashlib.sha256() for kind in ("pairs", "anchors")}
    rounds, scenarios, roles = Counter(), Counter(), Counter()
    seen_rounds = set()
    completion = None
    with journal.open() as stream:
        for line in stream:
            _check_deadline(config.deadline)
            event = json.loads(line)
            if completion is not None:
                raise ValueError("Events after completion")
            if event["type"] == "complete":
                completion = event
                continue
            if event["type"] != "round" or event["kind"] not in source_hashes:
                raise ValueError("Invalid persisted generation event")
            kind, groups = event["kind"], event["groups"]
            prefix = config.namespace + (
                ":outcome:" if kind == "pairs" else ":anchor-train:"
            )
            if (
                event["roundId"] in seen_rounds
                or not event["roundId"].startswith(prefix)
                or not 0 <= len(groups) <= 4
            ):
                raise ValueError("Invalid or repeated source round")
            seen_rounds.add(event["roundId"])
            rounds[kind] += 1
            for group in groups:
                record = group["incumbent"] if kind == "pairs" else group
                if (
                    record["roundId"] != event["roundId"]
                    or record["scenario"] != event["scenario"]
                    or type(record["seat"]) is not int
                    or not 0 <= record["seat"] < 6
                ):
                    raise ValueError("Source group metadata mismatch")
                if (
                    not isinstance(group["sourceHash"], str)
                    or len(group["sourceHash"]) != 64
                ):
                    raise ValueError("Missing source-state provenance")
                source_hashes[kind].update((group["sourceHash"] + "\n").encode())
                scenarios[(kind, record["scenario"])] += 1
                roles[(kind, group["callRole"])] += 1
                if kind == "anchors":
                    anchors.append(_rows(group["chosen"], group["other"]))
                    anchor_ids.append(record["roundId"])
                    anchor_scenarios.append(record["scenario"])
                    anchor_seats.append(record["seat"])
                    if len(anchors) > config.anchors:
                        raise ValueError("Anchor size exceeded")
                    continue
                common = {
                    key: record[key]
                    for key in ("roundId", "scenario", "seat", "rowA", "rowB")
                }
                _rows(record["rowA"], record["rowB"])
                alignment.update((_json(common) + "\n").encode())
                for mode, records in pairs.items():
                    item = group[mode]
                    if (
                        set(item) != {*common, "returnA", "returnB"}
                        or any(item[key] != value for key, value in common.items())
                        or not all(
                            isinstance(item[key], (int, float))
                            and not isinstance(item[key], bool)
                            and np.isfinite(item[key])
                            and abs(item[key]) <= 2
                            for key in ("returnA", "returnB")
                        )
                    ):
                        raise ValueError("Continuation arms are not aligned or bounded")
                    records.append(item)
                if len(pairs["incumbent"]) > config.pairs:
                    raise ValueError("Pair size exceeded")
    expected = {
        kind: {"groups": size, "rounds": rounds[kind]}
        for kind, size in (("pairs", config.pairs), ("anchors", config.anchors))
    }
    if (
        completion != {"type": "complete", **expected}
        or len(anchors) != config.anchors
        or len(pairs["incumbent"]) != config.pairs
    ):
        raise ValueError("Incomplete generation journal")
    values = np.stack(anchors)
    with torch.inference_mode():
        for start in range(0, len(values), 256):
            _check_deadline(config.deadline)
            scores = network(
                torch.from_numpy(values[start : start + 256].reshape(-1, 223))
            ).reshape(-1, 2)
            if not torch.isfinite(scores).all() or torch.any(
                scores[:, 0] + 1e-6 < scores[:, 1]
            ):
                raise ValueError("Anchor does not preserve incumbent argmax")
    metadata = {
        "schema": 1,
        "kind": "frozen-incumbent-anchors",
        "featureMode": "bomb-feature",
        "namespace": config.namespace + ":anchor-train",
        "partition": "train",
        "policyWeightsHash": manifest["initial"]["weightsHash"],
        "sourceStatesHash": source_hashes["anchors"].hexdigest(),
        "sourceHashes": manifest["sourceHashes"],
        "pairs": config.anchors,
    }
    for mode, records in pairs.items():
        _publish(
            config.out / f"{mode}.jsonl",
            lambda stream, records=records: stream.write(
                "".join(_json(row) + "\n" for row in records).encode()
            ),
        )
    _publish(
        config.out / "anchors.npz",
        lambda stream: np.savez_compressed(
            stream,
            chosen=values[:, 0],
            other=values[:, 1],
            roundIds=np.asarray(anchor_ids),
            scenarios=np.asarray(anchor_scenarios),
            seats=np.asarray(anchor_seats, dtype=np.int64),
            metadata=np.asarray(_json(metadata)),
        ),
    )
    return {
        "counts": expected,
        "pairAlignmentHash": alignment.hexdigest(),
        "sourceStatesHash": {
            kind: value.hexdigest() for kind, value in source_hashes.items()
        },
        "scenarios": {
            f"{kind}/{name}": count for (kind, name), count in scenarios.items()
        },
        "callRoles": {f"{kind}/{name}": count for (kind, name), count in roles.items()},
        "anchorsMetadata": metadata,
    }


async def _generate(config):
    validate(config)
    runtime = {
        "python": platform.python_version(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "device": "cpu",
        "threads": 2,
        "actors": 1,
        "node": (
            await asyncio.to_thread(
                subprocess.run,
                [config.node, "--version"],
                check=True,
                capture_output=True,
                text=True,
                timeout=5,
            )
        ).stdout.strip(),
    }
    network, initial = load_completed_incumbent(config.initial)
    source_hashes = {name: digest(ROOT / name) for name in SOURCE_FILES}
    contract = {
        key: str(value) if isinstance(value, Path) else value
        for key, value in asdict(config).items()
    }
    if config.out.exists():
        if not (config.out / "completion.json").exists():
            raise ValueError("Incomplete generation exists; preserve its journal")
        completion = _read(config.out / "completion.json")
        previous = _read(config.out / "manifest.json")
        report = _read(config.out / "report.json")
        if (
            previous.get("config") != contract
            or previous.get("runtime") != runtime
            or previous.get("sourceHashes") != source_hashes
            or previous.get("initial") != initial
            or completion.get("reportHash") != digest(config.out / "report.json")
            or completion.get("manifestHash") != digest(config.out / "manifest.json")
            or report.get("manifestHash") != completion["manifestHash"]
            or report.get("complete") is not True
            or report.get("policyUnchanged") is not True
            or previous.get("actorConfigHash")
            != digest(config.out / "actor-config.json")
            or set(report.get("files", {}))
            != {"teacher.jsonl", "incumbent.jsonl", "anchors.npz", "events.jsonl"}
            or any(
                item
                != {"path": str(config.out / name), "hash": digest(config.out / name)}
                for name, item in report["files"].items()
            )
        ):
            raise ValueError("Completed generation contract or artifacts changed")
        return report
    _check_deadline(config.deadline)
    config.out.mkdir(parents=True, mode=0o700)
    actor_config = {
        key: getattr(config, key)
        for key in ("namespace", "deadline", "pairs", "anchors", "seed")
    }
    _publish_json(config.out / "actor-config.json", actor_config)
    manifest = {
        "schema": 1,
        "kind": "matched-full223-continuation-data",
        "config": contract,
        "initial": initial,
        "sourceHashes": source_hashes,
        "actorConfigHash": digest(config.out / "actor-config.json"),
        "runtime": runtime,
    }
    _publish_json(config.out / "manifest.json", manifest)
    started = time.time()
    predictions = rows = event_bytes = 0
    process = None
    journal = config.out / "events.jsonl"
    try:
        with (
            journal.open("x") as events,
            (config.out / "actor-stderr.log").open("xb") as errors,
        ):
            os.chmod(journal, 0o600)
            process = await asyncio.create_subprocess_exec(
                config.node,
                str(ROOT / "research/torch/incumbent-data.mjs"),
                str(config.out / "actor-config.json"),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=errors,
                limit=8 * 1024 * 1024,
            )
            while True:
                _check_deadline(config.deadline)
                line = await asyncio.wait_for(
                    process.stdout.readline(), max(0.01, config.deadline - time.time())
                )
                if not line:
                    break
                message = json.loads(line)
                if message.get("type") == "predict":
                    answer = predict(network, message["rows"], reserve=True)
                    predictions += 1
                    rows += len(decode_bomb_rows(message["rows"]))
                    process.stdin.write((_json(answer) + "\n").encode())
                    await asyncio.wait_for(
                        process.stdin.drain(), max(0.01, config.deadline - time.time())
                    )
                elif message.get("type") in ("round", "complete"):
                    event_bytes += len(line)
                    if event_bytes > MAX_BYTES:
                        raise ValueError("Generation journal exceeded byte bound")
                    events.write(line.decode())
                    events.flush()
                    os.fsync(events.fileno())
                else:
                    raise ValueError("Unknown actor message")
            if (
                await asyncio.wait_for(
                    process.wait(), max(0.01, config.deadline - time.time())
                )
                != 0
            ):
                raise RuntimeError(
                    "Generation actor failed; see retained actor-stderr.log"
                )
        result = assemble(config, journal, network, manifest)
        _check_deadline(config.deadline)
        if (
            any(digest(ROOT / key) != value for key, value in source_hashes.items())
            or any(digest(key) != value for key, value in initial["artifacts"].items())
            or tensor_state_hash(network.state_dict()) != initial["tensorHash"]
            or digest(config.out / "actor-config.json") != manifest["actorConfigHash"]
        ):
            raise ValueError("Source, artifact or in-memory model changed")
        report = {
            "complete": True,
            **result,
            "manifestHash": digest(config.out / "manifest.json"),
            "sourcePairs": config.pairs,
            "sharedSamplingHash": result["pairAlignmentHash"],
            "files": {
                name: {
                    "path": str(config.out / name),
                    "hash": digest(config.out / name),
                }
                for name in (
                    "incumbent.jsonl",
                    "teacher.jsonl",
                    "anchors.npz",
                    "events.jsonl",
                )
            },
            "predictions": predictions,
            "featureRows": rows,
            "elapsedSeconds": time.time() - started,
            "policyUnchanged": True,
        }
        _publish_json(config.out / "report.json", report)
        _check_deadline(config.deadline)
        _publish_json(
            config.out / "completion.json",
            {
                "reportHash": digest(config.out / "report.json"),
                "manifestHash": report["manifestHash"],
            },
        )
        return report
    except BaseException as error:
        _publish_json(
            config.out / "failure.json",
            {
                "error": str(error),
                "predictions": predictions,
                "manifestHash": digest(config.out / "manifest.json"),
            },
        )
        if isinstance(error, TimeoutError) and not isinstance(error, DeadlineReached):
            raise DeadlineReached("Generation deadline reached") from error
        raise
    finally:
        if process is not None and process.returncode is None:
            process.kill()
            await process.wait()


async def generate(config):
    """Awaitable entry point; no training and no model-gradient operations."""
    previous = torch.get_num_threads()
    torch.set_num_threads(2)
    try:
        return await _generate(config)
    finally:
        torch.set_num_threads(previous)
