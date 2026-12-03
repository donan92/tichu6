"""Grouped actual-outcome card-choice learner, development only."""

import argparse
import gzip
import hashlib
import json
import resource
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from day_program import TRAINING_END, atomic

FEATURES = 401
SEEDS = (202611293, 202611294)
SNAPSHOTS = (8, 16, 32, 64)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def audit_observation(sample):
    state = sample["state"]
    seat = sample["seat"]
    own = state["hands"][seat]
    specials = ("mahjong", "dog", "phoenix", "dragon")

    def faces(cards):
        result = np.zeros(56)
        for card in cards:
            index = (
                52 + specials.index(card["special"])
                if "special" in card
                else card["suit"] * 13 + card["rank"] - 2
            )
            result[index] += 0.5 if index < 52 else 1
        return result

    seats = [(seat + offset) % 6 for offset in range(6)]
    for row, action in zip(sample["rows"], sample["actions"], strict=True):
        np.testing.assert_array_equal(row[:56], faces(own))
        np.testing.assert_array_equal(
            row[122:178],
            faces([card for card in own if card["id"] not in action.get("ids", [])]),
        )
        np.testing.assert_allclose(
            row[257:263], [len(state["hands"][i]) / 18 for i in seats]
        )
        np.testing.assert_allclose(
            row[263:269], [state["calls"][i] / 200 for i in seats]
        )


def load_data(root):
    raw = (root / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    audit = json.loads((root / "audit.json").read_text())
    if (
        manifest["status"] != "complete"
        or manifest["featureCount"] != FEATURES
        or manifest.get("featureVersion") != "day-choice-public-v1"
        or not audit["passed"]
        or audit["manifestSHA256"] != digest(raw)
    ):
        raise ValueError("Unsealed choice data")
    continuation = manifest.get("continuation")
    if continuation not in (None, "neural-parent-v1", "pass-base-v1"):
        raise ValueError("Unknown choice continuation")
    if continuation and (
        digest((root / "parent.json").read_bytes()) != manifest.get("parentSHA256")
        or type(manifest.get("parentThreshold")) not in (int, float)
        or not np.isfinite(manifest["parentThreshold"])
        or manifest["parentThreshold"] < 0
    ):
        raise ValueError("Choice continuation artifact differs")
    if continuation == "pass-base-v1" and (
        manifest.get("actionSpace") != "pass-v1"
        or digest((root / "card-base.json").read_bytes())
        != manifest.get("cardBaseSHA256")
    ):
        raise ValueError("Pass card base differs")
    n = manifest["samples"]
    x = np.zeros((n, 4, FEATURES), dtype=np.float32)
    y = np.zeros((n, 4), dtype=np.float32)
    mask = np.zeros((n, 4), dtype=bool)
    group = np.zeros(n, dtype=np.int64)
    games, deals, cursor = set(), set(), 0
    categories = {}
    for shard in manifest["shards"]:
        raw = (root / shard["filename"]).read_bytes()
        if digest(raw) != shard["sha256"]:
            raise ValueError("Shard changed after audit")
        for game in json.loads(gzip.decompress(raw)):
            if game["game"] in games or game["dealSHA256"] in deals:
                raise ValueError("Duplicate game group")
            games.add(game["game"])
            deals.add(game["dealSHA256"])
            for sample in game["samples"]:
                if game["game"] < 4:
                    audit_observation(sample)
                count = len(sample["rows"])
                if not 2 <= count <= 4 or count != len(sample["outcomes"]):
                    raise ValueError("Invalid candidate group")
                x[cursor, :count] = sample["rows"]
                y[cursor, :count] = [o["margin"] / 400 for o in sample["outcomes"]]
                mask[cursor, :count] = True
                group[cursor] = game["game"]
                categories[sample["category"]] = (
                    categories.get(sample["category"], 0) + 1
                )
                cursor += 1
    if cursor != n or games != set(range(manifest["games"])):
        raise ValueError("Missing game groups")
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Nonfinite dataset")
    return {
        "x": x,
        "y": y,
        "mask": mask,
        "group": group,
        "deals": deals,
        "manifest": manifest,
        "sha256": audit["manifestSHA256"],
        "categories": categories,
    }


def model():
    layers = []
    for source, target in zip((FEATURES, 256, 128, 64), (256, 128, 64, 1), strict=True):
        layers.append(nn.Linear(source, target))
        if target > 1:
            layers.append(nn.Tanh())
    return nn.Sequential(*layers)


def objective(predictions, targets, mask):
    absolute = ((predictions - targets).square() * mask).sum(1) / mask.sum(1)
    differences = (predictions - predictions[:, :1]) - (targets - targets[:, :1])
    alternate = mask.clone()
    alternate[:, 0] = False
    paired = (differences.square() * alternate).sum(1) / alternate.sum(1)
    return (paired + 0.25 * absolute).mean()


def synchronize(device):
    if device == "mps":
        torch.mps.synchronize()


def benchmark(device, groups=1024, steps=20):
    torch.manual_seed(20261129)
    net = model().to(device)
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.0003, weight_decay=0.0001)
    x = torch.randn(groups, 4, FEATURES, device=device)
    y = torch.randn(groups, 4, device=device)
    mask = torch.ones(groups, 4, device=device, dtype=torch.bool)
    started = None
    for step in range(steps + 5):
        if step == 5:
            synchronize(device)
            started = time.perf_counter()
        optimizer.zero_grad(set_to_none=True)
        loss = objective(net(x).squeeze(-1), y, mask)
        loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 5)
        optimizer.step()
    synchronize(device)
    return {
        "device": device,
        "groupsPerSecond": groups * steps / (time.perf_counter() - started),
        "loss": float(loss.detach().cpu()),
    }


def export(net, mean, scale, path, metadata):
    layers = [
        {
            "weight": layer.weight.detach().cpu().double().tolist(),
            "bias": layer.bias.detach().cpu().double().tolist(),
        }
        for layer in net
        if isinstance(layer, nn.Linear)
    ]
    atomic(
        path,
        {
            "featureVersion": "day-choice-public-v1",
            "mean": mean.tolist(),
            "scale": scale.tolist(),
            "layers": layers,
            **metadata,
        },
    )


def parity_fixtures(net, normalized, mean, scale, path, model_path):
    inputs = (
        normalized[:32].cpu().numpy().reshape(-1, FEATURES).astype(np.float64) * scale
        + mean
    )
    portable = model().double()
    portable.load_state_dict(
        {key: value.detach().cpu().double() for key, value in net.state_dict().items()}
    )
    with torch.no_grad():
        expected = (
            portable(torch.from_numpy((inputs - mean) / scale)).reshape(-1).numpy()
            * 400
        )
    atomic(
        path,
        {
            "modelSHA256": digest(model_path.read_bytes()),
            "rows": inputs.tolist(),
            "expected": expected.tolist(),
        },
    )


def evaluate(net, data, device):
    net.eval()
    predictions = []
    with torch.no_grad():
        for start in range(0, len(data["x"]), 1024):
            predictions.append(
                net(data["x"][start : start + 1024].to(device)).squeeze(-1).cpu()
            )
    prediction = torch.cat(predictions)
    targets, valid = data["y"].cpu(), data["mask"].cpu()
    loss = float(objective(prediction, targets, valid))
    q, y, mask = prediction.numpy() * 400, targets.numpy() * 400, valid.numpy()
    q[~mask] = -np.inf
    choices = q.argmax(1)
    rows = np.arange(len(q))
    reports = []
    for threshold in (0, 5, 10, 20):
        chosen = np.where(q[rows, choices] - q[:, 0] > threshold, choices, 0)
        reports.append(
            {
                "threshold": threshold,
                "meanAdvantage": float((y[rows, chosen] - y[:, 0]).mean()),
                "changeRate": float((chosen != 0).mean()),
            }
        )
    return {"loss": loss, "restrictedChoices": reports}


def run(
    train_root,
    validation_root,
    out,
    deadline,
    seeds=SEEDS,
    epochs=64,
    snapshots=SNAPSHOTS,
    loader=None,
):
    if (
        not seeds
        or len(set(seeds)) != len(seeds)
        or not 1 <= epochs <= 64
        or not snapshots
        or any(epoch < 1 or epoch > epochs for epoch in snapshots)
    ):
        raise ValueError("Invalid registered training schedule")
    torch.set_num_threads(2)
    torch.set_num_interop_threads(2)
    if not torch.backends.mps.is_available():
        raise RuntimeError("Registered GPU learner requires available Apple MPS")
    out.mkdir(parents=False, exist_ok=False)
    benches = [benchmark("cpu"), benchmark("mps")]
    atomic(out / "benchmark.json", benches)
    device = max(benches, key=lambda item: item["groupsPerSecond"])["device"]
    read_data = loader or load_data
    train, validation = read_data(train_root), read_data(validation_root)
    if train["manifest"]["modelSHA256"] != validation["manifest"]["modelSHA256"]:
        raise ValueError("Data reference policies differ")
    if any(
        train["manifest"].get(key) != validation["manifest"].get(key)
        for key in ("continuation", "parentSHA256", "parentThreshold")
    ):
        raise ValueError("Data continuation policies differ")
    if (
        train["deals"] & validation["deals"]
        or train["manifest"]["namespace"] == validation["manifest"]["namespace"]
    ):
        raise ValueError("Training/validation overlap")
    valid = train["x"][train["mask"]]
    mean = valid.mean(0, dtype=np.float64).astype(np.float32)
    scale = np.maximum(valid.std(0, dtype=np.float64), 0.05).astype(np.float32)
    del valid
    for data in (train, validation):
        data["x"] = torch.from_numpy((data["x"] - mean) / scale)
        data["y"] = torch.from_numpy(data["y"])
        data["mask"] = torch.from_numpy(data["mask"])
    tensor_bytes = sum(
        data[key].numel() * data[key].element_size()
        for data in (train, validation)
        for key in ("x", "y", "mask")
    )
    cached = device == "mps" and tensor_bytes <= 4 * 2**30
    if cached:
        # Reuse unified-memory tensors across epochs, avoiding repeated host copies.
        for data in (train, validation):
            for key in ("x", "y", "mask"):
                data[key] = data[key].to(device)
    manifest = {
        "status": "running",
        "device": device,
        "cachedOnMPS": cached,
        "tensorBytes": tensor_bytes,
        "data": [train["sha256"], validation["sha256"]],
        "categories": {
            "train": train["categories"],
            "validation": validation["categories"],
        },
        "seeds": seeds,
        "epochs": epochs,
        "snapshots": snapshots,
        "rows": [len(train["x"]), len(validation["x"])],
        "startedAt": time.time(),
        "history": [],
    }
    try:
        for seed in seeds:
            torch.manual_seed(seed)
            rng = np.random.default_rng(seed)
            net = model().to(device)
            optimizer = torch.optim.AdamW(
                net.parameters(), lr=0.0003, weight_decay=0.0001
            )
            for epoch in range(1, epochs + 1):
                if time.time() >= min(deadline, TRAINING_END):
                    raise TimeoutError("Training deadline reached")
                started = time.perf_counter()
                net.train()
                permutation = rng.permutation(len(train["x"]))
                total_loss = 0
                for start in range(0, len(permutation), 1024):
                    if time.time() >= min(deadline, TRAINING_END):
                        raise TimeoutError("Training deadline reached")
                    indices = torch.as_tensor(
                        permutation[start : start + 1024],
                        device=device if cached else "cpu",
                    )
                    x, y, mask = [
                        train[key][indices].to(device) for key in ("x", "y", "mask")
                    ]
                    optimizer.zero_grad(set_to_none=True)
                    loss = objective(net(x).squeeze(-1), y, mask)
                    if not torch.isfinite(loss):
                        raise ValueError("Nonfinite training loss")
                    loss.backward()
                    nn.utils.clip_grad_norm_(net.parameters(), 5)
                    optimizer.step()
                    total_loss += float(loss.detach().cpu()) * len(indices)
                report = {
                    "seed": seed,
                    "epoch": epoch,
                    "trainLoss": total_loss / len(permutation),
                    "seconds": time.perf_counter() - started,
                    "rssBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    "mpsBytes": torch.mps.current_allocated_memory(),
                }
                if epoch in snapshots:
                    report["validation"] = evaluate(net, validation, device)
                    metadata = {"seed": seed, "epoch": epoch, "data": manifest["data"]}
                    export(
                        net,
                        mean,
                        scale,
                        out / f"model-{seed}-{epoch:02}.json",
                        metadata,
                    )
                    parity_fixtures(
                        net,
                        validation["x"],
                        mean,
                        scale,
                        out / f"parity-{seed}-{epoch:02}.json",
                        out / f"model-{seed}-{epoch:02}.json",
                    )
                    torch.save(
                        {
                            "model": {
                                key: value.detach().cpu()
                                for key, value in net.state_dict().items()
                            },
                            "optimizer": optimizer.state_dict(),
                            "mean": mean,
                            "scale": scale,
                            "rng": rng.bit_generator.state,
                            **metadata,
                        },
                        out / f"checkpoint-{seed}-{epoch:02}.pt",
                    )
                manifest["history"].append(report)
                atomic(out / "status.json", manifest)
                print(json.dumps(report), flush=True)
        manifest["status"] = "complete"
    except Exception as error:
        manifest["status"] = "failed"
        manifest["error"] = repr(error)
        raise
    finally:
        atomic(out / "status.json", manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--seeds", default=",".join(map(str, SEEDS)))
    parser.add_argument("--epochs", type=int, default=64)
    parser.add_argument("--snapshots", default=",".join(map(str, SNAPSHOTS)))
    args = parser.parse_args()
    run(
        args.train,
        args.validation,
        args.out,
        args.deadline,
        tuple(map(int, args.seeds.split(","))),
        args.epochs,
        tuple(map(int, args.snapshots.split(","))),
    )
