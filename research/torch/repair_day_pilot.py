"""Audit the local pilot and reevaluate bounded phenotype means on DEVELOPMENT."""

import argparse
import hashlib
import json
import pickle
import time
from pathlib import Path

import numpy as np

from day_program import (
    CENTER,
    SCALE,
    SEEDS,
    Bridge,
    atomic,
    favorite_parameters,
    parameters,
    summary,
    verify_runtime,
)


def run(runtime, pilot, out, actors):
    sources = verify_runtime(runtime)
    status = json.loads((pilot / "status.json").read_text())
    if status["status"] != "complete":
        raise ValueError("Original pilot must finish before repair")
    out.mkdir(parents=False, exist_ok=False)
    audit = {"sources": sources, "checkpoints": [], "auditedCandidates": 0}
    candidates = []
    for seed in SEEDS:
        for generation in range(1, 17):
            path = pilot / f"generation-{seed}-{generation:02}.json"
            if not path.exists():
                break
            record = json.loads(path.read_text())
            for model in record["models"]:
                np.testing.assert_allclose(
                    parameters((np.asarray(model) - CENTER) / SCALE), model, atol=1e-10
                )
                audit["auditedCandidates"] += 1
            if generation % 8:
                continue
            checkpoint = pilot / f"optimizer-{seed}-{generation:02}.pkl"
            raw = checkpoint.read_bytes()
            # Only our own trusted, local, hash-frozen run artifacts are accepted here.
            saved = pickle.loads(raw)
            if saved["seed"] != seed or saved["generation"] != generation:
                raise ValueError("Checkpoint metadata mismatch")
            optimizer = pickle.loads(saved["optimizer"])
            if optimizer.countiter != generation:
                raise ValueError("Optimizer iteration mismatch")
            model = favorite_parameters(optimizer)
            audit["checkpoints"].append(
                {"path": checkpoint.name, "sha256": hashlib.sha256(raw).hexdigest()}
            )
            candidates.append(
                {"seed": seed, "generation": generation, "parameters": model}
            )
    atomic(out / "audit.json", {**audit, "candidates": candidates})
    bridge = Bridge(runtime, actors, out, time.time() + 3600)
    try:
        for scenario in ("team", "mixed"):
            evaluation = bridge.request(
                namespace=f"day-cma-development-20261129:{scenario}",
                models=[candidate["parameters"] for candidate in candidates],
                pairs=128,
                mode="match",
                scenario=scenario,
            )
            atomic(
                out / f"development-{scenario}.json",
                {
                    "candidates": candidates,
                    "reports": [summary(rows) for rows in evaluation["models"]],
                    "pairs": evaluation["models"],
                },
            )
    finally:
        bridge.close()
    verify_runtime(runtime)
    atomic(out / "status.json", {"status": "complete", "audited": audit})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=16)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.pilot.resolve(), args.out.resolve(), args.actors)
