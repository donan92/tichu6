"""Registered tenfold-data warm-start learner with bounded useful MPS caching."""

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
from day_tensor_memory import (
    check_live_memory,
    normalize_in_place,
    system_memory,
    tensor_budget,
)
from train_day_choice import (
    benchmark,
    evaluate,
    export,
    load_data,
    parity_fixtures,
    synchronize,
)
from train_day_teacher import (
    PARENT_SHA256,
    drift_report,
    frozen_predictions,
    load_parent,
    preserving_loss,
    validate_teacher_data,
)

RATES = (0.000003, 0.00003)
ANCHORS = (0, 1)
SEEDS = (202611305, 202611306)
SNAPSHOTS = (1, 2)


def schedule(engineering=False):
    return {
        "counts": (4096, 512) if engineering else (327680, 40960),
        "seeds": (202611706, 202611707) if engineering else SEEDS,
        "snapshots": (1,) if engineering else SNAPSHOTS,
        "namespaces": tuple(
            f"day-expanded-engineering-{split}-20261129-v1"
            if engineering
            else f"day-expanded-parent-{split}-20261129-v2"
            for split in ("TRAIN", "validation")
        ),
    }


def stem(rate_index, anchor, seed, epoch):
    return f"r{rate_index}-a{anchor}-{seed}-{epoch:02}"


def validate_inputs(
    roots,
    engineering=False,
    *,
    specification=None,
    parent_sha=None,
    parent_threshold=10,
):
    parent_sha = PARENT_SHA256 if parent_sha is None else parent_sha
    spec = schedule(engineering) if specification is None else specification
    for root, count, namespace in zip(
        roots, spec["counts"], spec["namespaces"], strict=True
    ):
        manifest = json.loads((root / "manifest.json").read_text())
        if (
            manifest.get("status") != "complete"
            or manifest.get("games") != count
            or manifest.get("completedGames") != count
            or manifest.get("namespace") != namespace
            or manifest.get("parentSHA256") != parent_sha
            or manifest.get("parentThreshold") != parent_threshold
        ):
            raise ValueError("Wrong expanded data population")
    return spec


def run(
    train_root,
    validation_root,
    parent_path,
    out,
    deadline,
    engineering=False,
    *,
    specification=None,
    parent_sha=None,
    parent_threshold=10,
):
    parent_sha = PARENT_SHA256 if parent_sha is None else parent_sha
    cutoff = min(deadline, TRAINING_END)
    if time.time() >= cutoff:
        raise TimeoutError("Expanded learner training window closed")
    roots = (train_root, validation_root)
    spec = validate_inputs(
        roots,
        engineering,
        specification=specification,
        parent_sha=parent_sha,
        parent_threshold=parent_threshold,
    )
    if spec["snapshots"] != (1,) and spec["snapshots"] != (1, 2):
        raise ValueError("Warm learner requires consecutive registered epochs")
    initial, mean, scale, parent = load_parent(parent_path, parent_sha)
    allocation = tensor_budget(roots, system_memory())
    torch.set_num_threads(2)
    torch.set_num_interop_threads(2)
    if not torch.backends.mps.is_available():
        raise RuntimeError("Expanded learner requires available Apple MPS")
    out.mkdir(parents=False, exist_ok=False)
    state = {
        "status": "running",
        "engineering": engineering,
        "schedule": spec,
        "rates": RATES,
        "anchors": ANCHORS,
        "parentSHA256": parent_sha,
        "allocation": allocation,
        "startedAt": time.time(),
        "timings": {},
        "history": [],
    }
    atomic(out / "status.json", state)

    def guard():
        if time.time() >= cutoff:
            raise TimeoutError("Expanded learner training window closed")
        memory = system_memory()
        check_live_memory(allocation["initialMemory"], memory)
        state["latestMemory"] = memory

    def phase(name, action):
        guard()
        state["phase"] = name
        atomic(out / "status.json", state)
        started = time.perf_counter()
        result = action()
        state["timings"][name] = time.perf_counter() - started
        guard()
        atomic(out / "status.json", state)
        return result

    try:
        train = phase("load-train", lambda: load_data(train_root))
        validation = phase("load-validation", lambda: load_data(validation_root))
        validate_teacher_data(train, validation, parent_sha, parent_threshold)
        state["data"] = [train["sha256"], validation["sha256"]]
        benches = phase("benchmark", lambda: [benchmark("cpu"), benchmark("mps")])
        atomic(out / "benchmark.json", benches)
        device = max(benches, key=lambda row: row["groupsPerSecond"])["device"]
        state["device"] = device

        def prepare():
            for data in (train, validation):
                normalize_in_place(data["x"], mean, scale)
                for key in ("x", "y", "mask"):
                    data[key] = torch.from_numpy(data[key])
            tensors = sum(
                data[key].numel() * data[key].element_size()
                for data in (train, validation)
                for key in ("x", "y", "mask")
            ) + sum(data["y"].numel() * 4 for data in (train, validation))
            if tensors > allocation["tensorBytes"]:
                raise MemoryError("Loaded tensors exceed planned allocation")
            cached = device == "mps" and tensors <= allocation["cacheLimitBytes"]
            if cached:
                for data in (train, validation):
                    for key in ("x", "y", "mask"):
                        data[key] = data[key].to(device)
            state.update(tensorBytes=tensors, cachedOnMPS=cached)
            return cached

        cached = phase("prepare-cache", prepare)
        teacher = copy.deepcopy(initial).to(device).eval().requires_grad_(False)

        def cache_teacher():
            for data in (train, validation):
                data["teacher"] = frozen_predictions(teacher, data["x"], device)
                if not cached:
                    data["teacher"] = data["teacher"].cpu()

        phase("teacher-predictions", cache_teacher)
        export(
            initial,
            mean,
            scale,
            out / "initial-model.json",
            {"parentSHA256": parent_sha},
        )
        saved = json.loads((out / "initial-model.json").read_text())
        if any(
            saved[key] != parent[key]
            for key in ("featureVersion", "mean", "scale", "layers")
        ):
            raise ValueError("Expanded initialization changed parent")
        parity_fixtures(
            initial,
            validation["x"],
            mean,
            scale,
            out / "initial-parity.json",
            out / "initial-model.json",
        )
        state["initialParameterEquality"] = True
        state["initialValidation"] = phase(
            "initial-validation",
            lambda: evaluate(initial.to(device), validation, device),
        )
        initial = initial.cpu()
        for rate_index, rate in enumerate(RATES):
            for anchor in ANCHORS:
                for seed in spec["seeds"]:
                    guard()
                    torch.manual_seed(seed)
                    rng = np.random.default_rng(seed)
                    network = copy.deepcopy(initial).to(device)
                    optimizer = torch.optim.AdamW(
                        network.parameters(), lr=rate, weight_decay=0.0001
                    )
                    for epoch in spec["snapshots"]:
                        guard()
                        synchronize(device)
                        started = time.perf_counter()
                        network.train()
                        permutation = rng.permutation(len(train["x"]))
                        total = 0
                        for start in range(0, len(permutation), 1024):
                            if time.time() >= cutoff:
                                raise TimeoutError("Expanded update cutoff reached")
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
                                raise ValueError("Nonfinite expanded learner loss")
                            loss.backward()
                            nn.utils.clip_grad_norm_(network.parameters(), 5)
                            optimizer.step()
                            total += float(loss.detach().cpu()) * len(indices)
                        synchronize(device)
                        report = {
                            "rateIndex": rate_index,
                            "rate": rate,
                            "anchor": anchor,
                            "seed": seed,
                            "epoch": epoch,
                            "trainLoss": total / len(permutation),
                            "updateSeconds": time.perf_counter() - started,
                            "rssBytes": resource.getrusage(
                                resource.RUSAGE_SELF
                            ).ru_maxrss,
                            "mpsBytes": torch.mps.current_allocated_memory(),
                        }
                        started = time.perf_counter()
                        report["validation"] = evaluate(network, validation, device)
                        report["teacherDrift"] = drift_report(
                            network, validation, device
                        )
                        report["evaluationSeconds"] = time.perf_counter() - started
                        metadata = {
                            key: report[key]
                            for key in ("rateIndex", "rate", "anchor", "seed", "epoch")
                        }
                        metadata.update(
                            data=state["data"],
                            parentSHA256=parent_sha,
                            engineering=engineering,
                        )
                        name = stem(rate_index, anchor, seed, epoch)
                        path = out / f"model-{name}.json"
                        export(network, mean, scale, path, metadata)
                        parity_fixtures(
                            network,
                            validation["x"],
                            mean,
                            scale,
                            out / f"parity-{name}.json",
                            path,
                        )
                        state["history"].append(report)
                        guard()
                        atomic(out / "status.json", state)
                        print(json.dumps(report), flush=True)
        state["status"] = "complete"
    except Exception as error:
        state.update(status="failed", error=repr(error))
        raise
    finally:
        state["peakRssBytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        state["finishedAt"] = time.time()
        atomic(out / "status.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("train", "validation", "parent", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--engineering", action="store_true")
    args = parser.parse_args()
    run(
        args.train,
        args.validation,
        args.parent,
        args.out,
        args.deadline,
        args.engineering,
    )
