"""Registered warm-start outcome learning with detached teacher preservation."""

import argparse
import copy
import json
import resource
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from day_program import TRAINING_END, atomic
from train_day_choice import (
    FEATURES,
    benchmark,
    digest,
    evaluate,
    export,
    load_data,
    model,
    objective,
    parity_fixtures,
    synchronize,
)

PARENT_SHA256 = "4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c"
SEEDS = (202611303, 202611304)
ANCHORS = (0, 1, 4)
SNAPSHOTS = (1, 2, 4)


def load_parent(path, expected_sha=PARENT_SHA256):
    raw = path.read_bytes()
    if digest(raw) != expected_sha:
        raise ValueError("Frozen teacher changed")
    parent = json.loads(raw)
    if parent.get("featureVersion") != "day-choice-public-v1":
        raise ValueError("Wrong teacher observation contract")
    mean, scale = (
        np.asarray(parent[name], dtype=np.float64) for name in ("mean", "scale")
    )
    if (
        mean.shape != (FEATURES,)
        or scale.shape != (FEATURES,)
        or not np.isfinite(mean).all()
        or not np.isfinite(scale).all()
        or np.any(scale < 0.05 - 1e-8)
    ):
        raise ValueError("Invalid teacher normalization")
    network = model()
    layers = [layer for layer in network if isinstance(layer, nn.Linear)]
    if len(parent["layers"]) != len(layers):
        raise ValueError("Invalid teacher layers")
    with torch.no_grad():
        for layer, stored in zip(layers, parent["layers"], strict=True):
            for name in ("weight", "bias"):
                original = np.asarray(stored[name], dtype=np.float64)
                target = getattr(layer, name)
                if (
                    tuple(original.shape) != tuple(target.shape)
                    or not np.isfinite(original).all()
                ):
                    raise ValueError("Invalid teacher parameter")
                values = original.astype(np.float32)
                if not np.array_equal(values.astype(np.float64), original):
                    raise ValueError("Teacher parameters are not exactly representable")
                target.copy_(torch.from_numpy(values))
    for values in (mean, scale):
        if not np.array_equal(values.astype(np.float32).astype(np.float64), values):
            raise ValueError("Teacher normalization is not exactly representable")
    return network, mean.astype(np.float32), scale.astype(np.float32), parent


def preserving_loss(prediction, target, mask, teacher, anchor):
    if anchor not in ANCHORS:
        raise ValueError("Unregistered teacher weight")
    return objective(prediction, target, mask) + anchor * objective(
        prediction, teacher.detach(), mask
    )


def frozen_predictions(network, values, device):
    network.eval()
    with torch.no_grad():
        return torch.cat(
            [
                network(values[start : start + 1024].to(device)).squeeze(-1).detach()
                for start in range(0, len(values), 1024)
            ]
        )


def drift_report(network, data, device):
    prediction = frozen_predictions(network, data["x"], device)
    teacher = data["teacher"].to(device)
    mask = data["mask"].to(device)
    difference = (prediction - teacher)[mask] * 400
    return {
        "rootMeanSquarePoints": float(difference.square().mean().sqrt().cpu()),
        "sampledRankingAgreement": float(
            (
                prediction.masked_fill(~mask, -torch.inf).argmax(1)
                == teacher.masked_fill(~mask, -torch.inf).argmax(1)
            )
            .float()
            .mean()
            .cpu()
        ),
    }


def validate_teacher_data(
    train,
    validation,
    expected_sha=PARENT_SHA256,
    expected_threshold=10,
    action_space="cards",
    card_base_sha=None,
):
    if action_space not in ("cards", "pass"):
        raise ValueError("Unknown training action space")
    for data in (train, validation):
        manifest = data["manifest"]
        if (
            manifest.get("continuation")
            != ("pass-base-v1" if action_space == "pass" else "neural-parent-v1")
            or manifest.get("parentSHA256") != expected_sha
            or manifest.get("parentThreshold") != expected_threshold
        ):
            raise ValueError("Wrong teacher continuation data")
        if action_space == "pass" and (
            manifest.get("actionSpace") != "pass-v1"
            or not card_base_sha
            or manifest.get("cardBaseSHA256") != card_base_sha
        ):
            raise ValueError("Wrong pass card base")
        if action_space == "cards" and manifest.get("actionSpace"):
            raise ValueError("Unexpected action space")
    if (
        train["manifest"]["modelSHA256"] != validation["manifest"]["modelSHA256"]
        or train["deals"] & validation["deals"]
        or train["manifest"]["namespace"] == validation["manifest"]["namespace"]
    ):
        raise ValueError("Teacher data overlap or reference mismatch")


def run(
    train_root,
    validation_root,
    parent_path,
    out,
    deadline,
    seeds=SEEDS,
    anchors=ANCHORS,
    epochs=4,
    snapshots=SNAPSHOTS,
):
    if (
        not seeds
        or len(set(seeds)) != len(seeds)
        or not anchors
        or len(set(anchors)) != len(anchors)
        or any(a not in ANCHORS for a in anchors)
        or not 1 <= epochs <= 4
        or not snapshots
        or any(epoch < 1 or epoch > epochs for epoch in snapshots)
    ):
        raise ValueError("Invalid registered teacher schedule")
    if time.time() >= min(deadline, TRAINING_END):
        raise TimeoutError("Teacher training deadline reached")
    torch.set_num_threads(2)
    torch.set_num_interop_threads(2)
    if not torch.backends.mps.is_available():
        raise RuntimeError("Registered learner requires Apple MPS")
    initial, mean, scale, parent = load_parent(parent_path)
    train, validation = load_data(train_root), load_data(validation_root)
    validate_teacher_data(train, validation)
    out.mkdir(parents=False, exist_ok=False)
    benches = [benchmark("cpu"), benchmark("mps")]
    atomic(out / "benchmark.json", benches)
    device = max(benches, key=lambda item: item["groupsPerSecond"])["device"]
    for data in (train, validation):
        data["x"] = torch.from_numpy((data["x"] - mean) / scale)
        data["y"] = torch.from_numpy(data["y"])
        data["mask"] = torch.from_numpy(data["mask"])
    tensor_bytes = sum(
        data[key].numel() * data[key].element_size()
        for data in (train, validation)
        for key in ("x", "y", "mask")
    )
    tensor_bytes += sum(data["y"].numel() * 4 for data in (train, validation))
    cached = device == "mps" and tensor_bytes <= 4 * 2**30
    if cached:
        for data in (train, validation):
            for key in ("x", "y", "mask"):
                data[key] = data[key].to(device)
    teacher = copy.deepcopy(initial).to(device).eval().requires_grad_(False)
    for data in (train, validation):
        data["teacher"] = frozen_predictions(teacher, data["x"], device)
        if not cached:
            data["teacher"] = data["teacher"].cpu()
    export(
        initial,
        mean,
        scale,
        out / "initial-model.json",
        {"parentSHA256": PARENT_SHA256},
    )
    initial_export = json.loads((out / "initial-model.json").read_text())
    if any(
        initial_export[key] != parent[key]
        for key in ("featureVersion", "mean", "scale", "layers")
    ):
        raise ValueError("Initialization changed teacher parameters")
    parity_fixtures(
        initial,
        validation["x"],
        mean,
        scale,
        out / "initial-parity.json",
        out / "initial-model.json",
    )
    state = {
        "status": "running",
        "device": device,
        "cachedOnMPS": cached,
        "tensorBytes": tensor_bytes,
        "parentSHA256": PARENT_SHA256,
        "initialParameterEquality": True,
        "data": [train["sha256"], validation["sha256"]],
        "rows": [len(train["x"]), len(validation["x"])],
        "seeds": seeds,
        "anchors": anchors,
        "epochs": epochs,
        "snapshots": snapshots,
        "learningRate": 0.00003,
        "weightDecay": 0.0001,
        "startedAt": time.time(),
        "history": [],
    }
    try:
        for anchor in anchors:
            for seed in seeds:
                torch.manual_seed(seed)
                rng = np.random.default_rng(seed)
                network = copy.deepcopy(initial).to(device)
                optimizer = torch.optim.AdamW(
                    network.parameters(), lr=0.00003, weight_decay=0.0001
                )
                for epoch in range(1, epochs + 1):
                    synchronize(device)
                    started = time.perf_counter()
                    network.train()
                    permutation = rng.permutation(len(train["x"]))
                    total = 0
                    for start in range(0, len(permutation), 1024):
                        if time.time() >= min(deadline, TRAINING_END):
                            raise TimeoutError("Teacher training deadline reached")
                        indices = torch.as_tensor(
                            permutation[start : start + 1024],
                            device=device if cached else "cpu",
                        )
                        x, y, mask, target = [
                            train[key][indices].to(device)
                            for key in ("x", "y", "mask", "teacher")
                        ]
                        optimizer.zero_grad(set_to_none=True)
                        loss = preserving_loss(
                            network(x).squeeze(-1), y, mask, target, anchor
                        )
                        if not torch.isfinite(loss):
                            raise ValueError("Nonfinite teacher training loss")
                        loss.backward()
                        nn.utils.clip_grad_norm_(network.parameters(), 5)
                        optimizer.step()
                        total += float(loss.detach().cpu()) * len(indices)
                    synchronize(device)
                    report = {
                        "anchor": anchor,
                        "seed": seed,
                        "epoch": epoch,
                        "trainLoss": total / len(permutation),
                        "seconds": time.perf_counter() - started,
                        "rssBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                        "mpsBytes": torch.mps.current_allocated_memory(),
                    }
                    if epoch in snapshots:
                        report["validation"] = evaluate(network, validation, device)
                        report["teacherDrift"] = drift_report(
                            network, validation, device
                        )
                        metadata = {
                            "anchor": anchor,
                            "seed": seed,
                            "epoch": epoch,
                            "data": state["data"],
                            "parentSHA256": PARENT_SHA256,
                        }
                        stem = f"a{anchor}-{seed}-{epoch:02}"
                        path = out / f"model-{stem}.json"
                        export(network, mean, scale, path, metadata)
                        parity_fixtures(
                            network,
                            validation["x"],
                            mean,
                            scale,
                            out / f"parity-{stem}.json",
                            path,
                        )
                        torch.save(
                            {
                                "model": {
                                    key: value.detach().cpu()
                                    for key, value in network.state_dict().items()
                                },
                                "optimizer": optimizer.state_dict(),
                                "mean": mean,
                                "scale": scale,
                                "rng": rng.bit_generator.state,
                                **metadata,
                            },
                            out / f"checkpoint-{stem}.pt",
                        )
                    state["history"].append(report)
                    atomic(out / "status.json", state)
                    print(json.dumps(report), flush=True)
        state["status"] = "complete"
    except Exception as error:
        state.update(status="failed", error=repr(error))
        raise
    finally:
        atomic(out / "status.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("train", "validation", "parent", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--seeds", default=",".join(map(str, SEEDS)))
    parser.add_argument("--anchors", default=",".join(map(str, ANCHORS)))
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--snapshots", default="1,2,4")
    args = parser.parse_args()
    run(
        args.train,
        args.validation,
        args.parent,
        args.out,
        args.deadline,
        seeds=tuple(map(int, args.seeds.split(","))),
        anchors=tuple(map(int, args.anchors.split(","))),
        epochs=args.epochs,
        snapshots=tuple(map(int, args.snapshots.split(","))),
    )
