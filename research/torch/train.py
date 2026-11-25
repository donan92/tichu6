"""Local GPU teacher, online student distillation, and isolated game actors."""

import argparse
import asyncio
import hashlib
import json
import os
import platform
import signal
import tempfile
import time
import uuid
from collections import deque
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import torch

from models import Replay, decode_rows, export_student, model


def atomic(path, data):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, indent=2))
    os.chmod(temp, 0o600)
    temp.replace(path)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def summary(pairs):
    values = np.asarray(pairs).mean(axis=1)
    rng = np.random.default_rng(917)
    boot = values[rng.integers(len(values), size=(2000, len(values)))].mean(axis=1)
    return {
        "pairs": len(values),
        "mean": float(values.mean()),
        "interval95": np.quantile(boot, [0.025, 0.975]).tolist(),
    }


class Learner:
    def __init__(self, args):
        self.args = args
        self.out = Path(args.out).resolve()
        self.out.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.device = args.device
        if self.device == "mps" and not torch.backends.mps.is_available():
            raise RuntimeError("Metal GPU unavailable; refusing silent CPU fallback")
        torch.set_num_threads(2)
        torch.manual_seed(84211)
        self.rng = np.random.default_rng(84211)
        self.models = {
            "teacher": model(True).to(self.device),
            "student": model(False).to(self.device),
        }
        self.optimizers = {
            key: torch.optim.Adam(
                m.parameters(), lr=0.0001 if key == "teacher" else 0.0003
            )
            for key, m in self.models.items()
        }
        self.replay = Replay(65536)
        self.pending = {}
        self.todo = deque()
        self.predictions = asyncio.Queue(maxsize=64)
        self.stopping = False
        self.failure = None
        self.processes = []
        self.writers = set()
        self.state = {
            "schema": 1,
            "status": "running",
            "stage": "warm",
            "pid": os.getpid(),
            "startedAt": datetime.now(UTC).isoformat(),
            "deadline": args.deadline,
            "namespace": "six-t-gpu-" + str(uuid.uuid4()),
            "nextTask": 0,
            "warmRounds": 0,
            "trainingRounds": 0,
            "teacherUpdates": 0,
            "studentUpdates": 0,
            "moves": 0,
            "errors": 0,
            "generation": 0,
            "validations": [],
            "best": {},
            "warmTarget": 4 if args.smoke else 1000,
            "validationPairs": 2 if args.smoke else 256,
            "finalPairs": 2 if args.smoke else 1000,
            "nextValidation": time.time() + 7200,
            "actors": args.actors,
            "device": args.device,
            "smoke": args.smoke,
            "runtime": {
                "python": platform.python_version(),
                "torch": torch.__version__,
                "numpy": np.__version__,
            },
            "parameters": {
                key: sum(p.numel() for p in m.parameters())
                for key, m in self.models.items()
            },
            "sourceHashes": {
                p: digest(p)
                for p in [
                    "src/game.js",
                    "src/messages.js",
                    "src/bot-structure.js",
                    "research/dmc/policy.mjs",
                    "research/deep/policy.mjs",
                    "research/bots/baseline.js",
                    "research/bots/candidate.js",
                    "research/day/experiment.mjs",
                    "research/torch/models.py",
                    "research/torch/train.py",
                    "research/torch/actor.mjs",
                    "research/torch/uv.lock",
                    "package-lock.json",
                ]
            },
            "protocol": "Separate exploratory teacher, 65536-row replay, batch2048, four teacher/student updates per training round; no human gradients; no deployment",
        }
        if (self.out / "checkpoint.json").exists():
            if not args.resume:
                raise ValueError("Existing experiment; explicit --resume required")
            checkpoint = json.loads((self.out / "checkpoint.json").read_text())
            if checkpoint["state"]["sourceHashes"] != self.state["sourceHashes"]:
                raise ValueError("Source changed; use frozen source for resume")
            if (self.out / "final-manifest.json").exists():
                raise ValueError("Final test already opened; do not rerun it")
            for name in ["weights", "replay"]:
                if digest(checkpoint[name]) != checkpoint[name + "Hash"]:
                    raise ValueError("Checkpoint checksum failed")
            if checkpoint["state"]["runtime"] != self.state["runtime"]:
                raise ValueError(
                    "Runtime version changed; restore the locked environment"
                )
            self.state = checkpoint["state"]
            self.state.update(pid=os.getpid(), status="running")
            self.args.deadline = self.state["deadline"]
            saved = torch.load(
                checkpoint["weights"], map_location=self.device, weights_only=True
            )
            for key in self.models:
                self.models[key].load_state_dict(saved["models"][key])
                self.optimizers[key].load_state_dict(saved["optimizers"][key])
            torch.set_rng_state(saved["rng"].cpu())
            self.rng.bit_generator.state = checkpoint["rng"]
            data = np.load(checkpoint["replay"], allow_pickle=False)
            self.replay.size = int(data["size"])
            self.replay.cursor = int(data["cursor"])
            self.replay.rows[: self.replay.size] = data["rows"]
            self.replay.targets[: self.replay.size] = data["targets"]
            self.todo = deque(checkpoint["todo"] + checkpoint["pending"])
        elif args.resume:
            raise ValueError("No checkpoint available")
        self.last_checkpoint = time.monotonic()
        self.last_progress = time.monotonic()
        self.lock = self.out / "lock.json"
        if self.lock.exists():
            old = json.loads(self.lock.read_text())["pid"]
            try:
                os.kill(old, 0)
            except ProcessLookupError:
                self.lock.unlink()
            else:
                raise ValueError("Another learner holds this output lock")
        with self.lock.open("x") as stream:
            json.dump({"pid": os.getpid()}, stream)
        atomic(
            self.out / "manifest.json",
            {
                k: self.state[k]
                for k in [
                    "namespace",
                    "deadline",
                    "sourceHashes",
                    "protocol",
                    "parameters",
                    "actors",
                    "device",
                ]
            },
        )

    def progress(self):
        self.state["updatedAt"] = datetime.now(UTC).isoformat()
        self.state["replayRows"] = self.replay.size
        self.state["activeGames"] = len(self.pending)
        if self.device == "mps":
            self.state["gpuAllocatedBytes"] = torch.mps.current_allocated_memory()
            self.state["gpuDriverBytes"] = torch.mps.driver_allocated_memory()
        atomic(self.out / "status.json", self.state)
        self.last_progress = time.monotonic()

    def save(self):
        self.state["generation"] += 1
        slot = self.state["generation"] % 2
        weights = self.out / f"weights-{slot}.pt"
        temporary = weights.with_suffix(".tmp")
        torch.save(
            {
                "models": {k: m.state_dict() for k, m in self.models.items()},
                "optimizers": {k: o.state_dict() for k, o in self.optimizers.items()},
                "rng": torch.get_rng_state(),
            },
            temporary,
        )
        temporary.replace(weights)
        replay = self.out / f"replay-{slot}.npz"
        with replay.with_suffix(".tmp").open("wb") as stream:
            np.savez(
                stream,
                rows=self.replay.rows[: self.replay.size],
                targets=self.replay.targets[: self.replay.size],
                size=self.replay.size,
                cursor=self.replay.cursor,
            )
        replay.with_suffix(".tmp").replace(replay)
        atomic(
            self.out / "checkpoint.json",
            {
                "state": self.state,
                "rng": self.rng.bit_generator.state,
                "weights": str(weights),
                "weightsHash": digest(weights),
                "replay": str(replay),
                "replayHash": digest(replay),
                "todo": list(self.todo),
                "pending": list(self.pending.values()),
            },
        )
        self.last_checkpoint = time.monotonic()
        self.progress()

    def update(self):
        if self.replay.size < 32:
            return
        for _ in range(4):
            rows, targets = self.replay.sample(self.rng, 2048)
            x = torch.from_numpy(rows).to(self.device)
            y = torch.from_numpy(targets).to(self.device)
            self.optimizers["teacher"].zero_grad(set_to_none=True)
            prediction = self.models["teacher"](x)
            loss = (prediction - y).square().mean()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.models["teacher"].parameters(), 5.0)
            self.optimizers["teacher"].step()
            self.optimizers["student"].zero_grad(set_to_none=True)
            with torch.no_grad():
                target = self.models["teacher"](x)
            student_loss = (self.models["student"](x) - target).square().mean()
            student_loss.backward()
            torch.nn.utils.clip_grad_norm_(self.models["student"].parameters(), 5.0)
            self.optimizers["student"].step()
            losses = [float(loss.detach().cpu()), float(student_loss.detach().cpu())]
            if not all(np.isfinite(losses)):
                raise RuntimeError("Non-finite GPU loss")
            self.state["teacherUpdates"] += 1
            self.state["studentUpdates"] += 1
            self.state["loss"], self.state["distillationLoss"] = losses

    def make_task(self, **fields):
        ident = self.state["nextTask"]
        self.state["nextTask"] += 1
        return {"id": ident, **fields}

    def begin_evaluation(self, final=False):
        stage = "final" if final else "validation"
        configs = (
            [
                ("production", 3),
                ("baseline", 3),
                ("calls", 3),
                ("production", 1),
                ("production", 2),
            ]
            if final
            else [(None, 3)]
        )
        pairs = self.state["finalPairs"] if final else self.state["validationPairs"]
        if final:
            if not self.state["best"]:
                raise RuntimeError("No validation-selected models")
            for key in self.models:
                best = self.state["best"][key]
                if digest(best["path"]) != best["hash"]:
                    raise RuntimeError("Best-model hash mismatch")
                self.models[key].load_state_dict(
                    torch.load(
                        best["path"], map_location=self.device, weights_only=True
                    )
                )
            path = self.out / "final-manifest.json"
            with path.open("x") as stream:
                json.dump(
                    {
                        "selected": self.state["best"],
                        "namespace": self.state["namespace"] + ":sealed-final",
                        "pairs": pairs,
                        "configurations": configs,
                    },
                    stream,
                    indent=2,
                )
        self.state["stage"] = stage
        self.state["evaluation"] = {
            "final": final,
            "results": {},
            "completed": 0,
            "total": len(configs) * pairs * 4,
        }
        for key in self.models:
            for opponent, seats in configs:
                condition = f"{key}-{opponent or 'mixed'}-{seats}"
                self.state["evaluation"]["results"][condition] = [None] * (pairs * 2)
                for seed in range(pairs):
                    for model_team in [0, 1]:
                        self.todo.append(
                            self.make_task(
                                kind="evaluation",
                                model=key,
                                modelTeam=model_team,
                                modelSeats=seats,
                                opponent=opponent
                                or ["baseline", "production", "calls"][seed % 3],
                                namespace=self.state["namespace"]
                                + f":{stage}:{opponent}:{seats}",
                                seed=seed,
                                condition=condition,
                                index=seed * 2 + model_team,
                            )
                        )
        self.progress()

    def finish_evaluation(self):
        evaluation = self.state["evaluation"]
        reports = {
            k: summary(np.asarray(values).reshape(-1, 2))
            for k, values in evaluation["results"].items()
        }
        if evaluation["final"]:
            atomic(
                self.out / "final-report.json",
                {
                    "complete": True,
                    "reports": reports,
                    "deployed": False,
                    "teacherPassesPrimaryGate": reports["teacher-production-3"]["mean"]
                    >= 10
                    and reports["teacher-production-3"]["interval95"][0] > 0,
                    "studentPassesPrimaryGate": reports["student-production-3"]["mean"]
                    >= 10
                    and reports["student-production-3"]["interval95"][0] > 0,
                    "unit": "score-margin-per-round; not match win rate",
                    "warning": "Exploratory single teacher seed; student imitation loss is not playing strength",
                },
            )
            export_student(
                self.models["student"],
                self.args.template,
                self.out / "student-tfjs.json",
            )
            self.state["status"] = "complete"
            self.stopping = True
            self.progress()
            return
        self.state["validations"].append(
            {"rounds": self.state["trainingRounds"], "reports": reports}
        )
        for key in self.models:
            result = reports[f"{key}-mixed-3"]
            if (
                key not in self.state["best"]
                or result["mean"] > self.state["best"][key]["mean"]
            ):
                path = self.out / f"{key}-best-{len(self.state['validations'])}.pt"
                torch.save(self.models[key].state_dict(), path)
                self.state["best"][key] = {
                    "path": str(path),
                    "hash": digest(path),
                    **result,
                }
        if time.time() >= self.args.deadline or (
            self.args.smoke and self.state["trainingRounds"] >= 4
        ):
            self.begin_evaluation(final=True)
        else:
            self.state["stage"] = "train"
            self.state["nextValidation"] = time.time() + 7200
            self.save()

    def task(self):
        if self.stopping:
            return {"stop": True}
        stage = self.state["stage"]
        if self.todo:
            task = self.todo.popleft()
        elif stage in ["validation", "final"]:
            return {"wait": True}
        elif stage == "warm":
            if self.state["warmRounds"] + len(self.pending) >= self.state["warmTarget"]:
                return {"wait": True}
            seed = self.state["warmRounds"] + len(self.pending)
            task = self.make_task(
                kind="warm",
                seed=seed,
                namespace=self.state["namespace"] + ":imitation",
                model="teacher",
                modelTeam=None,
                modelSeats=3,
                opponent="production",
            )
        else:
            due = (
                time.time() >= self.args.deadline
                or time.time() >= self.state["nextValidation"]
                or (self.args.smoke and self.state["trainingRounds"] >= 4)
            )
            if due:
                if not self.pending:
                    self.begin_evaluation()
                    return self.task()
                return {"wait": True}
            seed = self.state["trainingRounds"] + len(self.pending)
            task = self.make_task(
                kind="train",
                seed=seed,
                namespace=self.state["namespace"] + ":training",
                model="teacher",
                modelTeam=None if seed % 4 == 0 else seed % 2,
                modelSeats=3,
                opponent=["production", "baseline", "calls"][seed % 3],
            )
        self.pending[task["id"]] = task
        return task

    def result(self, message):
        task = self.pending.pop(message["task"])
        delta = message["delta"]
        if len(delta) != 2 or not all(np.isfinite(delta)):
            raise ValueError("Invalid reward")
        if task["kind"] == "evaluation":
            margin = delta[task["modelTeam"]] - delta[1 - task["modelTeam"]]
            evaluation = self.state["evaluation"]
            values = evaluation["results"][task["condition"]]
            if values[task["index"]] is not None:
                raise ValueError("Duplicate evaluation")
            values[task["index"]] = margin
            evaluation["completed"] += 1
            if evaluation["final"]:
                with (self.out / "final-pairs.jsonl").open("a") as stream:
                    stream.write(
                        json.dumps(
                            {
                                "condition": task["condition"],
                                "index": task["index"],
                                "margin": margin,
                            }
                        )
                        + "\n"
                    )
            if evaluation["completed"] == evaluation["total"]:
                self.finish_evaluation()
        else:
            if message["rows"]:
                rows = decode_rows(message["rows"], 64)
                self.replay.add(rows, message["targets"])
                self.update()
            self.state["moves"] += message["moves"]
            counter = "warmRounds" if task["kind"] == "warm" else "trainingRounds"
            self.state[counter] += 1
            if (
                self.state["stage"] == "warm"
                and self.state["warmRounds"] == self.state["warmTarget"]
            ):
                self.replay = Replay(
                    65536
                )  # never mix imitation labels with MC rewards
                self.begin_evaluation()
        if time.monotonic() - self.last_checkpoint > 300 and self.state[
            "stage"
        ] not in ["final"]:
            self.save()
        elif time.monotonic() - self.last_progress > 5:
            self.progress()
        return {"ok": True}

    async def batcher(self):
        try:
            while not self.stopping:
                first = await self.predictions.get()
                batch = [first]
                await asyncio.sleep(0.001)
                while not self.predictions.empty() and len(batch) < self.args.actors:
                    batch.append(self.predictions.get_nowait())
                for key in self.models:
                    group = [item for item in batch if item[0] == key]
                    if not group:
                        continue
                    x = torch.from_numpy(
                        np.concatenate([item[1] for item in group])
                    ).to(self.device)
                    with torch.no_grad():
                        scores = self.models[key](x).reshape(-1).cpu().numpy()
                    if not np.isfinite(scores).all():
                        raise RuntimeError("Non-finite model prediction")
                    offset = 0
                    for _, rows, future in group:
                        future.set_result(
                            {
                                "index": int(
                                    np.argmax(scores[offset : offset + len(rows)])
                                )
                            }
                        )
                        offset += len(rows)
        except asyncio.CancelledError:
            pass
        except Exception as error:  # noqa: BLE001 - persist failure and stop all owned actors
            self.failure = error
            self.stopping = True

    async def connection(self, reader, writer):
        self.writers.add(writer)
        try:
            while data := await reader.readline():
                message = json.loads(data)
                kind = message["type"]
                if kind == "task":
                    response = self.task()
                elif kind == "result":
                    response = self.result(message)
                elif kind == "predict":
                    if message["model"] not in self.models:
                        raise ValueError("Unknown model")
                    future = asyncio.get_running_loop().create_future()
                    await self.predictions.put(
                        (message["model"], decode_rows(message["rows"]), future)
                    )
                    response = await future
                else:
                    raise ValueError("Invalid actor message")
                writer.write((json.dumps(response) + "\n").encode())
                await writer.drain()
        except ConnectionError, asyncio.CancelledError:
            pass
        except Exception as error:  # noqa: BLE001 - persist failure and stop all owned actors
            self.failure = error
            self.stopping = True
        finally:
            self.writers.discard(writer)
            writer.close()

    async def run(self):
        loop = asyncio.get_running_loop()
        for sig in [signal.SIGTERM, signal.SIGINT]:
            loop.add_signal_handler(sig, lambda: setattr(self, "stopping", True))
        socket_dir = tempfile.TemporaryDirectory(prefix="t6gpu-", dir="/tmp")
        socket = Path(socket_dir.name) / "compute.sock"
        server = await asyncio.start_unix_server(
            self.connection, path=str(socket), limit=4 * 1024 * 1024
        )
        os.chmod(socket, 0o600)
        batcher = asyncio.create_task(self.batcher())
        try:
            self.save()
            with (self.out / "actors.log").open("ab") as log:
                for index in range(self.args.actors):
                    p = await asyncio.create_subprocess_exec(
                        self.args.node,
                        "research/torch/actor.mjs",
                        str(socket),
                        str(index),
                        stdout=log,
                        stderr=log,
                    )
                    self.processes.append(p)
                self.state["actorPids"] = [p.pid for p in self.processes]
                self.progress()
                while not self.stopping:
                    await asyncio.sleep(1)
                    if not self.stopping and any(
                        p.returncode is not None for p in self.processes
                    ):
                        raise RuntimeError("Actor exited unexpectedly")
                    if time.monotonic() - self.last_progress > 10:
                        self.progress()
                if self.failure:
                    raise self.failure
        except Exception as error:  # noqa: BLE001 - persist failure and stop all owned actors
            self.state["status"] = "failed"
            self.state["errors"] += 1
            self.state["error"] = str(error)
        finally:
            self.stopping = True
            batcher.cancel()
            server.close()
            for writer in list(self.writers):
                writer.close()
            for p in self.processes:
                if p.returncode is None:
                    p.terminate()
            await asyncio.gather(*(p.wait() for p in self.processes))
            await server.wait_closed()
            if self.state["status"] == "running":
                self.state["status"] = "stopped"
            self.state["finishedAt"] = datetime.now(UTC).isoformat()
            if self.state["stage"] != "final":
                self.save()
            self.progress()
            socket_dir.cleanup()
            self.lock.unlink()
        if self.state["status"] == "failed":
            raise RuntimeError(self.state["error"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--template", required=True)
    parser.add_argument("--node", default="node")
    parser.add_argument("--actors", type=int, default=8)
    parser.add_argument("--device", choices=["cpu", "mps"], default="mps")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.actors <= 12:
        parser.error("actors must be between 1 and 12")
    asyncio.run(Learner(args).run())
