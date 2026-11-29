"""Bounded CMA pilot against the actual JS engine; not a production promotion."""

import argparse
import gzip
import hashlib
import json
import os
import pickle
import selectors
import shutil
import subprocess
import time
import warnings
from pathlib import Path

import numpy as np

with warnings.catch_warnings():
    warnings.filterwarnings("ignore", message="Could not import matplotlib.pyplot.*")
    import cma

STARTED = 1795934815
TRAINING_END = STARTED + 21 * 3600
SEEDS = (202611291, 202611292)
CENTER = np.array([0.5, 0.5, -1, 100, 20, 35, 0.5, -20, 0])
SCALE = np.array([1, 1, 2, 60, 30, 40, 1, 30, 0.5])


def parameters(coordinates):
    coordinates = np.asarray(coordinates, dtype=np.float64)
    if coordinates.shape != (9,) or not np.isfinite(coordinates).all():
        raise ValueError("Invalid optimizer coordinates")
    lower = np.array([-3] * 8 + [0])
    upper = np.array([3] * 8 + [2])
    if np.any(coordinates < lower - 1e-10) or np.any(coordinates > upper + 1e-10):
        raise ValueError("Optimizer phenotype outside registered bounds")
    coordinates = np.clip(coordinates, lower, upper)
    result = CENTER + SCALE * coordinates
    result[8] = np.clip(result[8], 0, 1)
    return result.tolist()


def favorite_parameters(optimizer):
    # es.mean is an internal genotype, not necessarily bounded coefficients.
    return parameters(optimizer.result.xfavorite)


def atomic(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, allow_nan=False, indent=2) + "\n")
    temporary.replace(path)


def verify_runtime(root):
    sources = json.loads((root / "sources.json").read_text())
    for name, expected in sources.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Runtime source changed: {name}")
    return sources


class Bridge:
    def __init__(self, root, actors, out, deadline):
        self.deadline = deadline
        self.stderr = (out / "actors.stderr.log").open("w")
        self.child = subprocess.Popen(
            ["node", str(root / "research/day-program/bridge.mjs"), str(actors)],
            cwd=root,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.stderr,
            text=True,
            bufsize=1,
        )
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.child.stdout, selectors.EVENT_READ)
        self.counter = 0

    def request(self, **request):
        self.counter += 1
        self.child.stdin.write(json.dumps({"id": self.counter, **request}) + "\n")
        self.child.stdin.flush()
        until = min(self.deadline, time.time() + 600)
        while time.time() < until:
            if self.selector.select(timeout=1):
                line = self.child.stdout.readline()
                if not line:
                    raise RuntimeError(f"Actor bridge stopped: {self.child.poll()}")
                result = json.loads(line)
                if result["id"] != self.counter:
                    raise ValueError("Mismatched actor result")
                return result
            if self.child.poll() is not None:
                raise RuntimeError(f"Actor bridge exited: {self.child.returncode}")
        raise TimeoutError("Actor batch or program deadline reached")

    def close(self):
        if self.child.poll() is None:
            try:
                self.child.stdin.write('{"operation":"close"}\n')
                self.child.stdin.flush()
                self.child.stdin.close()
                self.child.wait(timeout=5)
            except OSError, subprocess.TimeoutExpired:
                self.child.terminate()
                try:
                    self.child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.child.kill()
                    self.child.wait()
        self.selector.close()
        self.child.stdout.close()
        self.stderr.close()


def summary(rows):
    margins = np.array(
        [[result["margin"] for result in row["results"]] for row in rows]
    )
    wins = np.array([[result["win"] for result in row["results"]] for row in rows])
    return {
        "meanMargin": float(margins.mean()),
        "winRate": float(wins.mean()),
        "pairs": len(rows),
        "rounds": sum(result["rounds"] for row in rows for result in row["results"]),
        "moves": sum(result["moves"] for row in rows for result in row["results"]),
    }


def run(root, out, actors):
    source = verify_runtime(root)
    out.mkdir(parents=True, exist_ok=False)
    started = time.time()
    deadline = min(TRAINING_END, started + 3600)
    if started >= TRAINING_END:
        raise ValueError("One-day training window closed")
    manifest = {
        "kind": "cma-development-pilot",
        "source": source,
        "actors": actors,
        "startedAt": started,
        "deadline": deadline,
        "seeds": SEEDS,
        "population": 24,
        "maximumGenerationsPerSeed": 16,
        "trainPairs": 128,
        "developmentPairs": 128,
        "cma": cma.__version__,
        "numpy": np.__version__,
        "pid": os.getpid(),
    }
    atomic(out / "manifest.json", manifest)
    bridge = Bridge(root, actors, out, deadline)
    state = {
        "status": "running",
        "pid": os.getpid(),
        "actorPid": bridge.child.pid,
        "generations": 0,
        "rounds": 0,
        "moves": 0,
        "development": [],
        "peakRss": 0,
    }

    def save():
        state["updatedAt"] = time.time()
        state["elapsedSeconds"] = time.time() - started
        atomic(out / "status.json", state)

    save()
    try:
        for seed in SEEDS:
            initial = np.zeros(9)
            initial[8] = 0.1
            optimizer = cma.CMAEvolutionStrategy(
                initial.tolist(),
                0.6,
                {
                    "seed": seed,
                    "popsize": 24,
                    "bounds": [[-3] * 8 + [0], [3] * 8 + [2]],
                    "verbose": -9,
                    "verb_disp": 0,
                    "verb_log": 0,
                },
            )
            for generation in range(1, 17):
                if (
                    time.time() >= deadline
                    or shutil.disk_usage(out).free < 80 * 1024**3
                ):
                    raise TimeoutError("Pilot time or disk safety bound reached")
                coordinates = optimizer.ask()
                models = [parameters(row) for row in coordinates]
                batch = bridge.request(
                    namespace=f"day-cma-train-20261129:{seed}:{generation}",
                    models=models,
                    pairs=128,
                )
                scores = [summary(rows) for rows in batch["models"]]
                optimizer.tell(coordinates, [-score["meanMargin"] for score in scores])
                state["rounds"] += sum(score["rounds"] for score in scores)
                state["moves"] += sum(score["moves"] for score in scores)
                state["peakRss"] = max(state["peakRss"], batch["peakRss"])
                record = {
                    "seed": seed,
                    "generation": generation,
                    "models": models,
                    "scores": scores,
                    "elapsedMs": batch["elapsedMs"],
                    "actorMs": batch["actorMs"],
                    "peakRss": batch["peakRss"],
                    "meanParameters": favorite_parameters(optimizer),
                }
                atomic(out / f"generation-{seed}-{generation:02}.json", record)
                with gzip.open(
                    out / f"pairs-{seed}-{generation:02}.json.gz", "wt"
                ) as stream:
                    json.dump(batch["models"], stream, separators=(",", ":"))
                checkpoint = pickle.dumps(
                    {
                        "optimizer": optimizer.pickle_dumps(),
                        "rng": np.random.get_state(),
                        "seed": seed,
                        "generation": generation,
                    }
                )
                checkpoint_path = out / f"optimizer-{seed}-{generation:02}.pkl"
                checkpoint_path.write_bytes(checkpoint)
                state["checkpoint"] = {
                    "path": checkpoint_path.name,
                    "sha256": hashlib.sha256(checkpoint).hexdigest(),
                }
                state["seed"], state["generation"] = seed, generation
                state["generations"] += 1
                state["lastTrain"] = {
                    "best": max(score["meanMargin"] for score in scores),
                    "populationMean": float(
                        np.mean([score["meanMargin"] for score in scores])
                    ),
                }
                save()
                print(
                    json.dumps(
                        {
                            "seed": seed,
                            "generation": generation,
                            "rounds": state["rounds"],
                            "train": state["lastTrain"],
                        }
                    ),
                    flush=True,
                )
                stopped = bool(optimizer.stop())
                if generation % 8 == 0 or stopped:
                    best = max(
                        range(len(scores)),
                        key=lambda index: scores[index]["meanMargin"],
                    )
                    probes = [favorite_parameters(optimizer), models[best]]
                    for scenario in ("team", "mixed"):
                        evaluation = bridge.request(
                            namespace=f"day-cma-development-20261129:{scenario}",
                            models=probes,
                            pairs=128,
                            mode="match",
                            scenario=scenario,
                        )
                        reports = [summary(rows) for rows in evaluation["models"]]
                        state["rounds"] += sum(row["rounds"] for row in reports)
                        state["moves"] += sum(row["moves"] for row in reports)
                        detail = {
                            "seed": seed,
                            "generation": generation,
                            "scenario": scenario,
                            "models": probes,
                            "reports": reports,
                        }
                        atomic(
                            out / f"development-{seed}-{generation:02}-{scenario}.json",
                            {**detail, "pairs": evaluation["models"]},
                        )
                        state["development"].append(detail)
                        save()
                if stopped:
                    state.setdefault("convergence", []).append(
                        {
                            "seed": seed,
                            "generation": generation,
                            "reasons": str(optimizer.stop()),
                        }
                    )
                    break
        verify_runtime(root)
        state["status"] = "complete"
    except Exception as error:
        state["status"] = "failed"
        state["error"] = repr(error)
        raise
    finally:
        bridge.close()
        save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), required=True)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.out.resolve(), args.actors)
