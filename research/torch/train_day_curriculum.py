"""Matched natural-only / declaration-replay learners; development only."""

import argparse
import itertools
import json
import resource
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from day_program import TRAINING_END, atomic
from train_day_choice import (
    benchmark,
    evaluate,
    export,
    load_data,
    model,
    objective,
    parity_fixtures,
)

SEEDS = (202611297, 202611298)
SNAPSHOTS = (1, 2, 4)
ARMS = {"control": 0.0, "replay": 0.25}


def validate_splits(data):
    if set(data) != {"natural", "stress", "naturalValidation", "stressValidation"}:
        raise ValueError("Four distinct sealed splits required")
    for left, right in itertools.combinations(data.values(), 2):
        if (
            left["deals"] & right["deals"]
            or left["manifest"]["namespace"] == right["manifest"]["namespace"]
        ):
            raise ValueError("Game groups overlap across curriculum splits")
        if left["manifest"]["modelSHA256"] != right["manifest"]["modelSHA256"]:
            raise ValueError("Reference policies differ across splits")
    for name, split in data.items():
        expected = "declaration-v1" if name.startswith("stress") else None
        if split["manifest"].get("curriculum") != expected:
            raise ValueError("Natural/stress split mislabeled")
        if len(split["x"]) == 0:
            raise ValueError("Empty split")
        if expected:
            minimum = 50 if name.endswith("Validation") else 500
            for kind in ("small", "large"):
                for role in ("own", "teammate", "opponent"):
                    if split["categories"].get(f"{kind}-{role}", 0) < minimum:
                        raise ValueError("Insufficient declaration role coverage")


def weighted_normalization(natural, stress, stress_weight):
    """Train-only row moments, without materializing all valid rows in float64."""
    if not 0 <= stress_weight < 1:
        raise ValueError("Invalid replay weight")
    mean = np.zeros(natural["x"].shape[-1], dtype=np.float64)
    second = np.zeros_like(mean)
    for data, weight in ((natural, 1 - stress_weight), (stress, stress_weight)):
        if not weight:
            continue
        total, squares = np.zeros_like(mean), np.zeros_like(mean)
        count = 0
        for start in range(0, len(data["x"]), 8192):
            values = data["x"][start : start + 8192][data["mask"][start : start + 8192]]
            values = values.astype(np.float64)
            total += values.sum(0)
            squares += np.square(values).sum(0)
            count += len(values)
        if not count:
            raise ValueError("No valid training rows")
        mean += weight * total / count
        second += weight * squares / count
    scale = np.sqrt(np.maximum(second - mean * mean, 0))
    return mean.astype(np.float32), np.maximum(scale, 0.05).astype(np.float32)


def batches(natural_count, stress_count, seed, epoch, replay):
    """All natural groups once; matched ordering between arms, independent stress RNG."""
    if natural_count <= 0 or stress_count <= 0 or epoch < 1:
        raise ValueError("Invalid batch dimensions")
    natural = np.random.default_rng([seed, epoch, 0]).permutation(natural_count)
    rng = np.random.default_rng([seed, epoch, 1])
    stress = rng.permutation(stress_count)
    cursor = 0
    # Both arms have identical 768-natural-group updates; the control does not
    # get extra optimizer steps or a different natural permutation.
    for start in range(0, natural_count, 768):
        first = natural[start : start + 768]
        needed = (len(first) + 2) // 3 if replay else 0
        selected = []
        while needed:
            take = min(needed, len(stress) - cursor)
            selected.extend(stress[cursor : cursor + take])
            cursor += take
            needed -= take
            if cursor == len(stress):
                stress = rng.permutation(stress_count)
                cursor = 0
        yield first, np.asarray(selected, dtype=np.int64)


def run(root, out, deadline):
    torch.set_num_threads(2)
    torch.set_num_interop_threads(2)
    if not torch.backends.mps.is_available():
        raise RuntimeError("Registered learner requires available MPS")
    if time.time() >= min(deadline, TRAINING_END):
        raise TimeoutError("Training window closed")
    out.mkdir(parents=False, exist_ok=False)
    state = {
        "status": "loading",
        "history": [],
        "seeds": SEEDS,
        "snapshots": SNAPSHOTS,
        "arms": ARMS,
        "startedAt": time.time(),
    }
    atomic(out / "status.json", state)
    try:
        data = {
            name: load_data(root / path)
            for name, path in {
                "natural": "neural-scale/train",
                "naturalValidation": "neural-scale/validation",
                "stress": "declaration-data/train",
                "stressValidation": "declaration-data/validation",
            }.items()
        }
        validate_splits(data)
        benches = [benchmark("cpu"), benchmark("mps")]
        atomic(out / "benchmark.json", benches)
        device = max(benches, key=lambda item: item["groupsPerSecond"])["device"]
        state.update(
            status="running",
            device=device,
            data={k: v["sha256"] for k, v in data.items()},
        )
        for arm, weight in ARMS.items():
            mean, scale = weighted_normalization(
                data["natural"], data["stress"], weight
            )
            prepared = {
                name: {
                    "x": torch.from_numpy((split["x"] - mean) / scale),
                    "y": torch.from_numpy(split["y"]),
                    "mask": torch.from_numpy(split["mask"]),
                }
                for name, split in data.items()
                if weight or name != "stress"
            }
            tensor_bytes = sum(
                t.numel() * t.element_size()
                for d in prepared.values()
                for t in d.values()
            )
            cached = device == "mps" and tensor_bytes <= 8 * 2**30
            if cached:
                prepared = {
                    n: {k: t.to(device) for k, t in d.items()}
                    for n, d in prepared.items()
                }
            for seed in SEEDS:
                torch.manual_seed(seed)
                net = model().to(device)
                optimizer = torch.optim.AdamW(
                    net.parameters(), lr=0.0003, weight_decay=0.0001
                )
                for epoch in range(1, 5):
                    started = time.perf_counter()
                    net.train()
                    total, count = 0.0, 0
                    for natural, stress in batches(
                        len(data["natural"]["x"]),
                        len(data["stress"]["x"]),
                        seed,
                        epoch,
                        bool(weight),
                    ):
                        if time.time() >= min(deadline, TRAINING_END):
                            raise TimeoutError("Training cutoff reached")
                        optimizer.zero_grad(set_to_none=True)
                        losses = []
                        for name, indices, contribution in (
                            ("natural", natural, 1 - weight),
                            ("stress", stress, weight),
                        ):
                            if not contribution:
                                continue
                            index = torch.as_tensor(
                                indices, device=device if cached else "cpu"
                            )
                            x, y, mask = [
                                prepared[name][k][index].to(device)
                                for k in ("x", "y", "mask")
                            ]
                            losses.append(
                                contribution * objective(net(x).squeeze(-1), y, mask)
                            )
                        loss = sum(losses)
                        if not torch.isfinite(loss):
                            raise ValueError("Nonfinite curriculum loss")
                        loss.backward()
                        nn.utils.clip_grad_norm_(net.parameters(), 5)
                        optimizer.step()
                        total += float(loss.detach().cpu()) * len(natural)
                        count += len(natural)
                    report = {
                        "arm": arm,
                        "seed": seed,
                        "epoch": epoch,
                        "trainLoss": total / count,
                        "seconds": time.perf_counter() - started,
                        "cachedOnMPS": cached,
                        "tensorBytes": tensor_bytes,
                        "rssBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                        "mpsBytes": torch.mps.current_allocated_memory(),
                    }
                    if epoch in SNAPSHOTS:
                        report["naturalValidation"] = evaluate(
                            net, prepared["naturalValidation"], device
                        )
                        report["stressValidation"] = evaluate(
                            net, prepared["stressValidation"], device
                        )
                        metadata = {
                            "arm": arm,
                            "stressWeight": weight,
                            "seed": seed,
                            "epoch": epoch,
                            "data": state["data"],
                        }
                        stem = f"{arm}-{seed}-{epoch:02}"
                        path = out / f"model-{stem}.json"
                        export(net, mean, scale, path, metadata)
                        parity_fixtures(
                            net,
                            prepared["naturalValidation"]["x"],
                            mean,
                            scale,
                            out / f"parity-{stem}.json",
                            path,
                        )
                        parity_fixtures(
                            net,
                            prepared["stressValidation"]["x"],
                            mean,
                            scale,
                            out / f"stress-parity-{stem}.json",
                            path,
                        )
                        torch.save(
                            {
                                "model": {
                                    k: v.detach().cpu()
                                    for k, v in net.state_dict().items()
                                },
                                "optimizer": optimizer.state_dict(),
                                "mean": mean,
                                "scale": scale,
                                **metadata,
                            },
                            out / f"checkpoint-{stem}.pt",
                        )
                    state["history"].append(report)
                    atomic(out / "status.json", state)
                    print(json.dumps(report), flush=True)
                del optimizer, net
            del prepared
            torch.mps.empty_cache()
        state["status"] = "complete"
    except Exception as error:
        state.update(status="failed", error=repr(error))
        raise
    finally:
        atomic(out / "status.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--deadline", type=float, required=True)
    args = parser.parse_args()
    run(args.root.resolve(), args.out.resolve(), args.deadline)
