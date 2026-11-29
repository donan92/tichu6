"""One fixed corrective declaration learner; reads only sealed development data."""

import argparse
import copy
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

SEEDS = (20261129, 20261130)
EPOCHS = (8, 16, 32, 64)
THRESHOLDS = (0, 5, 10, 20)
IDS = tuple(
    f"{c}-{s}-{r}" for c in range(2) for s in range(4) for r in range(2, 15)
) + (
    "mahjong",
    "dog",
    "phoenix",
    "dragon",
)
FACES = {card: i % 52 if i < 104 else i - 52 for i, card in enumerate(IDS)}


def encode(observation):
    own, first, seat = (observation[k] for k in ("ownIds", "firstTenIds", "focalSeat"))
    if type(seat) is not int or not 0 <= seat < 6:
        raise ValueError("Invalid seat")
    for cards, count in ((own, 18), (first, 10)):
        if (
            len(cards) != count
            or len(set(cards)) != count
            or any(c not in FACES for c in cards)
        ):
            raise ValueError("Invalid own cards")
    if not set(first) <= set(own):
        raise ValueError("First ten outside own hand")
    raw = np.zeros(118, dtype=np.float64)
    for cards, offset in ((own, 0), (first, 56)):
        for card in cards:
            raw[offset + FACES[card]] += 1
    raw[112 + seat] = 1
    suits = raw[:52].reshape(4, 13)
    counts = suits.sum(axis=0)

    def run(present, start, minimum):
        length, best = 0, (0, 0)
        for index, exists in enumerate(present):
            length = length + 1 if exists else 0
            if length >= minimum:
                best = max(best, (length, start + index))
        return best

    return np.concatenate(
        (
            raw,
            counts,
            counts >= 2,
            counts >= 3,
            counts >= 4,
            run(np.r_[raw[52] > 0, counts > 0], 1, 5),
            run(counts >= 2, 2, 2),
            *[run(suit > 0, 2, 5) for suit in suits],
        )
    )


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_development(directory):
    seal = json.loads((directory / "seal.json").read_text())
    audit = json.loads((directory / "audit.json").read_text())
    if seal["smoke"] or not audit["passed"] or audit["files"] != seal["files"]:
        raise ValueError("Only audited full development data accepted")
    groups, datasets = set(), {}
    for split, count, worlds in (("train", 4096, 8), ("validation", 768, 16)):
        data = (directory / f"{split}.jsonl").read_bytes()
        if digest(data) != seal["files"][f"{split}.jsonl"]:
            raise ValueError("Dataset seal mismatch")
        rows = sorted(
            (json.loads(line) for line in data.splitlines()),
            key=lambda row: row["index"],
        )
        if len(rows) != count or [row["index"] for row in rows] != list(range(count)):
            raise ValueError("Incomplete or duplicated contexts")
        for row in rows:
            if row["split"] != split or len(row["worlds"]) != worlds:
                raise ValueError("Wrong split/world count")
            features = encode(row["observation"])
            if not np.array_equal(features, row["features"]):
                raise ValueError("Independent encoder disagrees")
            group = tuple(features[:56])
            if group in groups:
                raise ValueError("Overlapping own-hand contexts")
            groups.add(group)
            for world in row["worlds"]:
                if (
                    world["gain"]
                    != world["call"]["margin"] - world["baseline"]["margin"]
                ):
                    raise ValueError("Broken paired gain")
                for branch in ("call", "baseline"):
                    result = world[branch]
                    seat_team = row["observation"]["focalSeat"] % 2
                    if (
                        result["margin"]
                        != result["scores"][seat_team] - result["scores"][1 - seat_team]
                    ):
                        raise ValueError("Broken margin")
                    if not 0 < result["moves"] <= 2000:
                        raise ValueError("Invalid action count")
            if row["target"] != sum(w["gain"] for w in row["worlds"]) / worlds:
                raise ValueError("Broken target")
        x = np.array([row["features"] for row in rows], dtype=np.float64)
        y = np.array([row["target"] for row in rows], dtype=np.float64)
        if (
            x.shape != (count, 182)
            or not np.isfinite(x).all()
            or not np.isfinite(y).all()
        ):
            raise ValueError("Invalid learning matrix")
        datasets[split] = (x, y, rows)
    return datasets, seal


def new_model():
    return nn.Sequential(
        nn.Linear(182, 32), nn.ReLU(), nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 1)
    )


def cpu_reference(model):
    # Transfer float32 first: Metal cannot perform a float64 device conversion.
    return copy.deepcopy(model).cpu().double().eval()


def predict(models, inputs):
    with torch.inference_mode():
        return np.mean(
            [
                model(torch.tensor(inputs, dtype=torch.float64)).numpy().ravel() * 200
                for model in models
            ],
            axis=0,
        )


def candidate_value(prediction, targets, threshold):
    selected = prediction > threshold
    values = selected * targets
    rng = np.random.default_rng(20261129)
    samples = np.array(
        [
            values[rng.integers(0, len(values), size=len(values))].mean()
            for _ in range(5000)
        ]
    )
    lower, upper = np.quantile(samples, [0.025, 0.975])
    return {
        "threshold": threshold,
        "calls": int(selected.sum()),
        "mean": float(values.mean()),
        "lower95": float(lower),
        "upper95": float(upper),
        "eligible": bool(selected.sum() >= 32 and values.mean() > 0 and lower > 0),
    }


def train(directory, out):
    started = time.monotonic()
    datasets, seal = load_development(directory)
    out.mkdir(parents=True, exist_ok=False)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    torch.set_num_threads(2)
    (train_x, train_y, _), (val_x, val_y, val_rows) = (
        datasets["train"],
        datasets["validation"],
    )
    mean, std = train_x.mean(axis=0), train_x.std(axis=0)
    std[std == 0] = 1
    train_x, val_x = (train_x - mean) / std, (val_x - mean) / std
    x = torch.tensor(train_x, dtype=torch.float32, device=device)
    y = torch.tensor(train_y / 200, dtype=torch.float32, device=device)
    models, optimizers, generators = [], [], []
    for seed in SEEDS:
        torch.manual_seed(seed)
        model = new_model()
        nn.init.zeros_(model[4].weight)
        nn.init.zeros_(model[4].bias)
        model.to(device)
        models.append(model)
        optimizers.append(
            torch.optim.AdamW(
                model.parameters(),
                lr=0.001,
                weight_decay=0.01,
                foreach=False,
                fused=False,
            )
        )
        generators.append(torch.Generator().manual_seed(seed))
    metadata = {
        "device": device,
        "seeds": SEEDS,
        "epochs": 64,
        "checkpoints": EPOCHS,
        "thresholds": THRESHOLDS,
        "batchSize": 256,
        "targetScale": 200,
        "source": seal["source"],
        "dataSHA256": seal["files"],
        "learnerSHA256": digest(Path(__file__).read_bytes()),
        "auditSHA256": digest((directory / "audit.json").read_bytes()),
    }
    (out / "run.json").write_text(json.dumps(metadata, indent=2) + "\n")
    history, candidates, checkpoints = [], [], {}
    for epoch in range(1, 65):
        for model, optimizer, generator in zip(
            models, optimizers, generators, strict=True
        ):
            model.train()
            permutation = torch.randperm(len(x), generator=generator).to(device)
            for begin in range(0, len(x), 256):
                indices = permutation[begin : begin + 256]
                optimizer.zero_grad(set_to_none=True)
                loss = torch.mean((model(x[indices]).flatten() - y[indices]) ** 2)
                if not torch.isfinite(loss).item():
                    raise ValueError("Nonfinite loss")
                loss.backward()
                optimizer.step()
        cpu_models = [cpu_reference(model) for model in models]
        train_prediction = predict(cpu_models, train_x)
        val_prediction = predict(cpu_models, val_x)
        history.append(
            {
                "epoch": epoch,
                "trainMSE": float(np.mean(((train_prediction - train_y) / 200) ** 2)),
                "validationMSE": float(np.mean(((val_prediction - val_y) / 200) ** 2)),
            }
        )
        if epoch in EPOCHS:
            checkpoints[epoch] = cpu_models
            candidates.extend(
                {"epoch": epoch, **candidate_value(val_prediction, val_y, threshold)}
                for threshold in THRESHOLDS
            )
    eligible = [candidate for candidate in candidates if candidate["eligible"]]
    selected = (
        max(eligible, key=lambda c: (c["mean"], -c["epoch"], c["threshold"]))
        if eligible
        else None
    )
    result = {
        **metadata,
        "history": history,
        "candidates": candidates,
        "selected": selected,
        "elapsedSeconds": time.monotonic() - started,
    }
    (out / "selection.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    if selected:
        chosen = checkpoints[selected["epoch"]]
        networks = [
            [
                {
                    "weight": model[index].weight.detach().tolist(),
                    "bias": model[index].bias.detach().tolist(),
                }
                for index in (0, 2, 4)
            ]
            for model in chosen
        ]
        artifact = {
            "schema": 1,
            "kind": "current-engine-pre-exchange-small-tichu",
            "targetScale": 200,
            "threshold": selected["threshold"],
            "mean": mean.tolist(),
            "std": std.tolist(),
            "networks": networks,
            "dataSHA256": seal["files"],
            "learnerSHA256": metadata["learnerSHA256"],
        }
        (out / "model.json").write_text(json.dumps(artifact, allow_nan=False) + "\n")
        # Reference fixtures contain synthetic own hands only, no hidden worlds/targets.
        prediction = predict(chosen, val_x[:96])
        fixtures = [
            {
                "observation": row["observation"],
                "features": row["features"],
                "prediction": float(value),
            }
            for row, value in zip(val_rows[:96], prediction, strict=True)
        ]
        (out / "parity.json").write_text(json.dumps(fixtures, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "device": device,
                "selected": selected,
                "elapsedSeconds": result["elapsedSeconds"],
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    train(arguments.data, arguments.out)
