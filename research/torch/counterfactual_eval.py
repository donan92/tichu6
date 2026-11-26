"""Resumable, inference-only synthetic development evaluation of fixed students."""

import asyncio
import fcntl
import hashlib
import json
import math
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
from collections import deque
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import torch

from models import decode_rows, model
from recovery import COUNTERS, behavior_summary
from train import CALL_SCENARIOS, atomic, digest, scenario_reports, summary

SOURCES = (
    "src/game.js",
    "src/messages.js",
    "src/bot-structure.js",
    "src/bot-declaration.js",
    "research/dmc/policy.mjs",
    "research/deep/policy.mjs",
    "research/bots/baseline.js",
    "research/bots/candidate.js",
    "research/day/experiment.mjs",
    "research/torch/actor.mjs",
    "research/torch/call-scenarios.mjs",
    "research/torch/strategy-metrics.mjs",
    "research/torch/models.py",
    "research/torch/experience.py",
    "research/torch/telemetry.py",
    "research/torch/train.py",
    "research/torch/recovery.py",
    "research/torch/counterfactual_eval.py",
    "research/torch/uv.lock",
    "package-lock.json",
)

STRUCTURE_SOURCES = (
    "research/torch/counterfactual-data.mjs",
    "research/torch/structure-feature.mjs",
    "research/torch/structure-actor.mjs",
    "research/torch/structure_model.py",
)


BOMB_SOURCES = (
    "research/torch/bomb-feature.mjs",
    "research/torch/bomb-actor.mjs",
    "research/torch/bomb_model.py",
)


def checksum(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


@contextmanager
def output_lock(out):
    """Kernel ownership avoids stale-PID races and releases on hard process death."""
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (out / "evaluation.lock").open("a+") as stream:
        os.chmod(stream.name, 0o600)
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("Another evaluator owns this output") from error
        try:
            stream.seek(0)
            stream.truncate()
            stream.write(str(os.getpid()))
            stream.flush()
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def load_student(path):
    saved = torch.load(path, map_location="cpu", weights_only=True)
    state = saved.get("models", saved).get("student")
    if not isinstance(state, dict):
        raise TypeError("Expected initial models.student or exported student weights")
    net = model(False).eval().requires_grad_(False)
    net.load_state_dict(state, strict=True)
    if not all(torch.isfinite(p).all() for p in net.parameters()):
        raise ValueError("Nonfinite evaluator weights")
    return net


def build_tasks(names, namespace, pairs):
    tasks = []
    for name in sorted(names):
        for seed in range(pairs):
            for side in (0, 1):
                tasks.append(
                    {
                        "id": len(tasks),
                        "kind": "evaluation",
                        "model": name,
                        "modelTeam": side,
                        "modelSeats": 3,
                        "opponent": ["baseline", "production", "calls"][seed % 3],
                        "namespace": namespace + ":development:mixed:3",
                        "seed": seed,
                        "condition": name,
                        "index": seed * 2 + side,
                        "callScenarios": True,
                        "behaviorMetrics": True,
                    }
                )
    return tasks


def validate_result(message, task):
    if type(message.get("task")) is not int or message["task"] != task["id"]:
        raise ValueError("Wrong evaluation task ownership")
    if message.get("rows") is not None or message.get("targets", []) != []:
        raise ValueError("Evaluation cannot return training examples")
    delta = message.get("delta")
    if (
        not isinstance(delta, list)
        or len(delta) != 2
        or not all(
            type(v) in (int, float) and math.isfinite(v) and abs(v) <= 10000
            for v in delta
        )
    ):
        raise ValueError("Invalid evaluation reward")
    moves = message.get("moves")
    if type(moves) is not int or not 1 <= moves <= 2000:
        raise ValueError("Invalid evaluation move count")
    counters = message.get("behavior")
    if (
        not isinstance(counters, dict)
        or set(counters) != set(COUNTERS)
        or any(type(v) is not int or not 0 <= v <= 18 * 2000 for v in counters.values())
    ):
        raise ValueError("Invalid evaluation behavior counters")
    if (
        counters["decisions"] > moves
        or counters["partnerControl"] > counters["decisions"]
        or counters["overcalledPartner"] > counters["partnerControl"]
        or counters["finishAvailable"] > counters["decisions"]
        or counters["missedFinish"] > counters["finishAvailable"]
        or counters["plays"] > counters["decisions"]
        or counters["playedCards"] > 18 * counters["plays"]
        or any(
            counters[k] > counters["plays"]
            for k in ("bombs", "highKicker", "phoenixBelowAce")
        )
    ):
        raise ValueError("Inconsistent evaluation behavior counters")
    if type(message.get("firstOut")) is not bool:
        raise ValueError("Invalid evaluation first-out result")
    if (
        message.get("callScenario")
        != CALL_SCENARIOS[task["seed"] % len(CALL_SCENARIOS)]
    ):
        raise ValueError("Wrong evaluation declaration scenario")
    return {
        k: message[k]
        for k in ("task", "delta", "moves", "behavior", "firstOut", "callScenario")
    }


class EvaluationState:
    def __init__(self, out, manifest, tasks):
        self.out = out
        self.manifest = manifest
        self.manifest_hash = checksum(manifest)
        self.tasks = tasks
        self.records = [None] * len(tasks)
        path = out / "evaluation-manifest.json"
        if path.exists():
            if json.loads(path.read_text()) != manifest:
                raise ValueError("Evaluation manifest changed; use new output")
        elif (out / "evaluation-snapshot.json").exists():
            raise ValueError("Snapshot is missing its manifest")
        else:
            atomic(path, manifest)
        path = out / "evaluation-snapshot.json"
        if path.exists():
            saved = json.loads(path.read_text())
            value = saved["snapshot"]
            if (
                saved["hash"] != checksum(value)
                or value["manifestHash"] != self.manifest_hash
            ):
                raise ValueError("Evaluation snapshot checksum/manifest mismatch")
            records = value["records"]
            if not isinstance(records, list) or len(records) != len(tasks):
                raise ValueError("Invalid evaluation snapshot size")
            for index, record in enumerate(records):
                if record is not None:
                    self.records[index] = validate_result(record, tasks[index])
        self.todo = deque(task for task in tasks if self.records[task["id"]] is None)
        self.pending = {}

    @property
    def completed(self):
        return sum(record is not None for record in self.records)

    def assign(self, owner):
        if owner in self.pending:
            raise ValueError("Actor requested another task while busy")
        if not self.todo:
            return (
                {"stop": True} if self.completed == len(self.tasks) else {"wait": True}
            )
        task = self.todo.popleft()
        self.pending[owner] = task
        return task

    def accept(self, owner, message):
        if owner not in self.pending:
            raise ValueError("Result has no owned task")
        task = self.pending[owner]
        record = validate_result(message, task)
        if self.records[task["id"]] is not None:
            raise ValueError("Duplicate evaluation result")
        self.records[task["id"]] = record
        self.save()
        del self.pending[owner]

    def save(self):
        value = {"manifestHash": self.manifest_hash, "records": self.records}
        atomic(
            self.out / "evaluation-snapshot.json",
            {"snapshot": value, "hash": checksum(value)},
        )

    def report(self):
        if self.completed != len(self.tasks):
            raise ValueError("Incomplete evaluation cannot produce a report")
        names = sorted(self.manifest["weights"])
        results, games, scenarios = ({name: [] for name in names} for _ in range(3))
        for task, record in zip(self.tasks, self.records, strict=True):
            name, side = task["model"], task["modelTeam"]
            results[name].append(record["delta"][side] - record["delta"][1 - side])
            games[name].append({**record["behavior"], "firstOut": record["firstOut"]})
            scenarios[name].append(record["callScenario"])
        return {
            "complete": True,
            "kind": "development-inference-only",
            "manifestHash": self.manifest_hash,
            "results": results,
            "behaviorGames": games,
            "behavior": {
                name: behavior_summary(value) for name, value in games.items()
            },
            "scenarios": scenarios,
            "reports": {
                name: summary(np.asarray(value).reshape(-1, 2))
                for name, value in results.items()
            },
            "scenarioReports": scenario_reports(results, scenarios),
            "deployed": False,
        }


def predict(net, encoded, *, structure=False, reserve=False):
    if structure and reserve:
        raise ValueError("Feature decoder modes are mutually exclusive")
    if reserve:
        from bomb_model import decode_bomb_rows

        rows = decode_bomb_rows(encoded)
    elif structure:
        from structure_model import decode_structure_rows

        rows = decode_structure_rows(encoded)
    else:
        rows = decode_rows(encoded)
    with torch.inference_mode():
        scores = net(torch.from_numpy(rows)).reshape(-1)
    if not torch.isfinite(scores).all():
        raise ValueError("Nonfinite evaluation prediction")
    return {"index": int(scores.argmax())}


async def wait_for_actors(state, processes, failures, timeout):
    started = time.monotonic()
    while state.completed < len(state.tasks):
        await asyncio.sleep(0.1)
        if failures:
            raise RuntimeError("Evaluation actor failed: " + failures[0])
        # The last result and normal actor exits can arrive during the sleep.
        # Recheck completion before interpreting any exit as premature.
        if state.completed == len(state.tasks):
            return
        if any(p.returncode is not None for p in processes):
            raise RuntimeError("Actor exited before evaluation completed")
        if time.monotonic() - started >= timeout:
            raise TimeoutError(
                "Evaluation exceeded bounded timeout; partial results saved"
            )


async def evaluate(
    out: Path,
    weights: dict[str, Path],
    namespace: str,
    pairs: int,
    node: str,
    actors=4,
    *,
    timeout=1800.0,
    structure_modes=None,
    reserve_modes=None,
    teacher_reference=False,
):
    """Evaluate fixed students on paired development decks; resume identical inputs."""
    if not weights or any(not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", n) for n in weights):
        raise ValueError("Invalid evaluation model names")
    if type(teacher_reference) is not bool:
        raise ValueError("Invalid teacher reference flag")
    if structure_modes is not None and reserve_modes is not None:
        raise ValueError("Evaluation feature modes are mutually exclusive")
    if reserve_modes is not None:
        if (
            not isinstance(reserve_modes, dict)
            or set(reserve_modes) != set(weights)
            or any(
                mode not in ("bomb-control", "bomb-feature")
                for mode in reserve_modes.values()
            )
            or "teacher-reference" in weights
        ):
            raise ValueError("Bomb evaluation requires an explicit mode per model")
    elif structure_modes is not None:
        if (
            not isinstance(structure_modes, dict)
            or set(structure_modes) != set(weights)
            or any(
                mode not in ("structure-control", "structure-feature")
                for mode in structure_modes.values()
            )
            or "teacher-reference" in weights
        ):
            raise ValueError("Structure evaluation requires an explicit mode per model")
    elif teacher_reference:
        raise ValueError("Teacher reference requires the shared structure actor")
    if not namespace or any(
        word in namespace.lower() for word in ("final", "test", "holdout", "sealed")
    ):
        raise ValueError("Use an explicit non-final development namespace")
    if (
        type(pairs) is not int
        or not 2 <= pairs <= 1000
        or type(actors) is not int
        or not 1 <= actors <= 12
    ):
        raise ValueError("Invalid evaluation size/actor count")
    if not math.isfinite(timeout) or not 1 <= timeout <= 86400:
        raise ValueError("Invalid evaluation timeout")
    node = shutil.which(node)
    if node is None:
        raise ValueError("Evaluation Node executable unavailable")
    out = Path(out).resolve()
    with output_lock(out):
        node_version = await asyncio.to_thread(
            subprocess.check_output, [node, "--version"], text=True, timeout=10
        )
        manifest = {
            "schema": 1,
            "namespace": namespace,
            "pairs": pairs,
            "actors": actors,
            "weights": {
                name: {"path": str(Path(path).resolve()), "hash": digest(path)}
                for name, path in sorted(weights.items())
            },
            "sourceHashes": {
                name: digest(name)
                for name in (
                    *SOURCES,
                    *(
                        STRUCTURE_SOURCES
                        if structure_modes is not None or reserve_modes is not None
                        else ()
                    ),
                    *(BOMB_SOURCES if reserve_modes is not None else ()),
                )
            },
            "runtime": {
                "python": platform.python_version(),
                "torch": torch.__version__,
                "numpy": np.__version__,
                "node": node_version.strip(),
                "nodePath": node,
            },
            "training": False,
            "opponents": ["baseline", "production", "calls"],
            "callScenarios": list(CALL_SCENARIOS),
        }
        if reserve_modes is not None:
            manifest["reserveModes"] = reserve_modes
            manifest["teacherReference"] = teacher_reference
        if structure_modes is not None:
            manifest["structureModes"] = structure_modes
            manifest["teacherReference"] = teacher_reference
        if teacher_reference:
            manifest["weights"]["teacher-reference"] = {
                "kind": "frozen-teacher-choice-with-common-learner-action-adapter"
            }
        tasks = build_tasks(manifest["weights"], namespace, pairs)
        if structure_modes is not None or reserve_modes is not None:
            for task in tasks:
                task["teacherReference"] = task["model"] == "teacher-reference"
        state = EvaluationState(out, manifest, tasks)
        if state.completed == len(state.tasks):
            report = state.report()
            atomic(out / "evaluation-report.json", report)
            return report
        torch.set_num_threads(2)
        if reserve_modes is not None:
            from bomb_model import load_bomb_student

            nets = {
                name: load_bomb_student(path, reserve_modes[name])
                for name, path in weights.items()
            }
        elif structure_modes is not None:
            from structure_model import load_structure_student

            nets = {
                name: load_structure_student(path, structure_modes[name])
                for name, path in weights.items()
            }
        else:
            nets = {name: load_student(path) for name, path in weights.items()}
        if any(
            digest(path) != manifest["weights"][name]["hash"]
            for name, path in weights.items()
        ):
            raise ValueError("Weights changed while loading evaluation")
        writers, failures, actor_ids = set(), [], {}

        async def connection(reader, writer):
            writers.add(writer)
            try:
                while data := await reader.readline():
                    message = json.loads(data)
                    if not isinstance(message, dict):
                        raise TypeError("Invalid actor message")
                    kind = message.get("type")
                    if kind == "task":
                        actor = message.get("actor")
                        if type(actor) is not int or not 0 <= actor < actors:
                            raise ValueError("Invalid actor identity")
                        if actor in actor_ids and actor_ids[actor] is not writer:
                            raise ValueError("Duplicate actor identity")
                        if (
                            writer in actor_ids.values()
                            and actor_ids.get(actor) is not writer
                        ):
                            raise ValueError("Actor identity changed")
                        actor_ids[actor] = writer
                        answer = state.assign(writer)
                    elif kind == "predict":
                        task = state.pending.get(writer)
                        if (
                            task is None
                            or message.get("model") != task["model"]
                            or task.get("teacherReference", False)
                        ):
                            raise ValueError("Prediction has no matching owned task")
                        answer = predict(
                            nets[task["model"]],
                            message["rows"],
                            structure=structure_modes is not None,
                            reserve=reserve_modes is not None,
                        )
                    elif kind == "result":
                        state.accept(writer, message)
                        answer = {"ok": True}
                    else:
                        raise ValueError("Unknown evaluation actor message")
                    writer.write((json.dumps(answer) + "\n").encode())
                    await writer.drain()
                if state.completed < len(state.tasks):
                    failures.append("Actor disconnected before evaluation completed")
            except asyncio.CancelledError:
                pass
            except Exception as error:  # noqa: BLE001 - supervisor terminates owned actors
                failures.append(str(error))
            finally:
                writers.discard(writer)
                writer.close()

        with tempfile.TemporaryDirectory(prefix="t6cf-eval-", dir="/tmp") as directory:
            socket = str(Path(directory) / "evaluation.sock")
            server = await asyncio.start_unix_server(
                connection, path=socket, limit=4 * 1024 * 1024
            )
            os.chmod(socket, 0o600)
            processes = []
            try:
                with (out / "evaluation-actors.log").open("ab") as log:
                    for index in range(actors):
                        processes.append(
                            await asyncio.create_subprocess_exec(
                                node,
                                "research/torch/bomb-actor.mjs"
                                if reserve_modes is not None
                                else "research/torch/structure-actor.mjs"
                                if structure_modes is not None
                                else "research/torch/actor.mjs",
                                socket,
                                str(index),
                                stdout=log,
                                stderr=log,
                            )
                        )
                    await wait_for_actors(state, processes, failures, timeout)
                if failures:
                    raise RuntimeError("Evaluation actor failed: " + failures[0])
                report = state.report()
                atomic(out / "evaluation-report.json", report)
                return report
            finally:
                server.close()
                for writer in list(writers):
                    writer.close()
                for process in processes:
                    if process.returncode is None:
                        process.terminate()
                if processes:
                    try:
                        await asyncio.wait_for(
                            asyncio.gather(*(p.wait() for p in processes)), 5
                        )
                    except TimeoutError:
                        for process in processes:
                            if process.returncode is None:
                                process.kill()
                        await asyncio.gather(*(p.wait() for p in processes))
                await server.wait_closed()
