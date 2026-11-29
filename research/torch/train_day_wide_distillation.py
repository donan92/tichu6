"""Bounded Net2Wider-style teacher and matched small-student continuation."""

import argparse
import copy
import json
import resource
import time
from functools import partial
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
    objective,
    parity_fixtures,
    synchronize,
)
from train_day_expanded import validate_inputs
from train_day_teacher import frozen_predictions, load_parent, validate_teacher_data

CONTROL_SHA = "c0d2b139ff363bf53b49eb536824a7910a3a13ced21e3d8f5a8778e21284d9d5"
TEACHER_SEEDS = (202612031, 202612032)
STUDENT_SEEDS = (202612041, 202612042)
RATES = (0.000003, 0.00003)
ARMS = ("outcome", "distilled")


def widen(initial, seed, noise=0.0001):
    """Duplicate each hidden unit; paired outgoing perturbations sum to zero."""
    if noise < 0 or not np.isfinite(noise):
        raise ValueError("Invalid widening noise")
    generator = torch.Generator().manual_seed(seed)
    old = [layer for layer in initial if isinstance(layer, nn.Linear)]
    if [(layer.in_features, layer.out_features) for layer in old] != [
        (401, 256),
        (256, 128),
        (128, 64),
        (64, 1),
    ]:
        raise ValueError("Unexpected small architecture")
    layers = []
    with torch.no_grad():
        for index, source in enumerate(old):
            weight, bias = source.weight.detach().cpu(), source.bias.detach().cpu()
            if index:
                jitter = torch.randn(weight.shape, generator=generator) * noise
                weight = torch.stack((weight / 2 + jitter, weight / 2 - jitter), 2)
                weight = weight.reshape(source.out_features, source.in_features * 2)
            if index < len(old) - 1:
                weight = weight.repeat_interleave(2, 0)
                bias = bias.repeat_interleave(2)
            target = nn.Linear(weight.shape[1], weight.shape[0])
            target.weight.copy_(weight)
            target.bias.copy_(bias)
            layers.append(target)
            if index < len(old) - 1:
                layers.append(nn.Tanh())
    return nn.Sequential(*layers)


def student_loss(prediction, target, mask, teacher, arm):
    if arm not in ARMS:
        raise ValueError("Unregistered student arm")
    actual = objective(prediction, target, mask)
    return (
        actual
        if arm == "outcome"
        else (0.5 * actual + 0.5 * objective(prediction, teacher.detach(), mask))
    )


def schedule(engineering=False):
    return {
        "teacherSeeds": (202612731,) if engineering else TEACHER_SEEDS,
        "studentSeeds": (202612741,) if engineering else STUDENT_SEEDS,
        "teacherEpochs": 1 if engineering else 8,
        "studentEpochs": 1 if engineering else 2,
        "teacherSnapshots": (1,) if engineering else (1, 2, 4, 8),
        "rates": RATES,
        "arms": ARMS,
    }


def run(train_root, validation_root, control_path, out, deadline, engineering=False):
    cutoff = min(deadline, TRAINING_END - 1800, time.time() + 3600)
    if time.time() >= cutoff:
        raise TimeoutError("Wider teacher training window closed")
    roots = (train_root, validation_root)
    validate_inputs(roots, engineering)
    initial, mean, scale, original = load_parent(control_path, CONTROL_SHA)
    allocation = tensor_budget(roots, system_memory())
    spec = schedule(engineering)
    torch.set_num_threads(2)
    torch.set_num_interop_threads(2)
    if not torch.backends.mps.is_available():
        raise RuntimeError("Apple MPS unavailable")
    out.mkdir(parents=False, exist_ok=False)
    state = {
        "status": "running",
        "engineering": engineering,
        "schedule": spec,
        "controlSHA256": CONTROL_SHA,
        "allocation": allocation,
        "startedAt": time.time(),
        "deadline": cutoff,
        "history": [],
        "timings": {},
    }

    def guard():
        if time.time() >= cutoff:
            raise TimeoutError("Wider teacher deadline")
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
        validate_teacher_data(train, validation)
        state["data"] = [train["sha256"], validation["sha256"]]
        benches = phase("benchmark", lambda: [benchmark("cpu"), benchmark("mps")])
        state["benchmark"] = benches
        device = max(benches, key=lambda row: row["groupsPerSecond"])["device"]
        state["device"] = device
        for data in (train, validation):
            normalize_in_place(data["x"], mean, scale)
            for key in ("x", "y", "mask"):
                data[key] = torch.from_numpy(data[key]).to(device)
        state["tensorBytes"] = sum(
            data[key].numel() * data[key].element_size()
            for data in (train, validation)
            for key in ("x", "y", "mask")
        ) + sum(data["y"].numel() * 4 for data in (train, validation))
        if state["tensorBytes"] > allocation["cacheLimitBytes"]:
            raise MemoryError("Wide learner cache budget exceeded")
        export(
            initial,
            mean,
            scale,
            out / "initial-model.json",
            {"controlSHA256": CONTROL_SHA},
        )
        saved = json.loads((out / "initial-model.json").read_text())
        if any(
            saved[key] != original[key]
            for key in ("featureVersion", "mean", "scale", "layers")
        ):
            raise ValueError("Student initialization changed")
        state["initialParameterEquality"] = True
        parity_fixtures(
            initial,
            validation["x"],
            mean,
            scale,
            out / "initial-parity.json",
            out / "initial-model.json",
        )

        def update(network, optimizer, rng, arm):
            network.train()
            permutation = rng.permutation(len(train["x"]))
            total = 0
            for start in range(0, len(permutation), 1024):
                if time.time() >= cutoff:
                    raise TimeoutError("Wide learner update deadline")
                indices = torch.as_tensor(
                    permutation[start : start + 1024], device=device
                )
                x, y, mask = [train[key][indices] for key in ("x", "y", "mask")]
                optimizer.zero_grad(set_to_none=True)
                prediction = network(x).squeeze(-1)
                loss = (
                    objective(prediction, y, mask)
                    if arm is None
                    else student_loss(
                        prediction, y, mask, train["teacher"][indices], arm
                    )
                )
                if not torch.isfinite(loss):
                    raise ValueError("Nonfinite wider learner loss")
                loss.backward()
                nn.utils.clip_grad_norm_(network.parameters(), 5)
                optimizer.step()
                total += float(loss.detach().cpu()) * len(indices)
            synchronize(device)
            return total / len(permutation)

        best = None
        for seed in spec["teacherSeeds"]:
            torch.manual_seed(seed)
            rng = np.random.default_rng(seed)
            network = widen(initial, seed).to(device)
            with torch.no_grad():
                probe = validation["x"][:256]
                drift = float(
                    (network(probe) - initial.to(device)(probe)).abs().max().cpu()
                )
            initial = initial.cpu()
            if not np.isfinite(drift) or drift > 0.001:
                raise ValueError("Widening changed initial predictions")
            optimizer = torch.optim.AdamW(
                network.parameters(), lr=0.00003, weight_decay=0.0001
            )
            for epoch in range(1, spec["teacherEpochs"] + 1):
                loss = phase(
                    f"teacher-{seed}-{epoch}",
                    partial(update, network, optimizer, rng, None),
                )
                report = {
                    "kind": "teacher",
                    "seed": seed,
                    "epoch": epoch,
                    "trainLoss": loss,
                    "initialDrift": drift,
                }
                if epoch in spec["teacherSnapshots"]:
                    report["validation"] = evaluate(network, validation, device)
                    name = f"teacher-{seed}-{epoch:02}.json"
                    export(network, mean, scale, out / name, report)
                    key = (report["validation"]["loss"], seed, epoch)
                    if best is None or key < best[0]:
                        best = (key, copy.deepcopy(network).cpu(), name)
                state["history"].append(report)
                atomic(out / "status.json", state)
            del optimizer, network
        state["selectedTeacher"] = {"file": best[2], "validationLoss": best[0][0]}
        teacher = best[1].to(device).eval().requires_grad_(False)
        for split, data in (("train", train), ("validation", validation)):
            data["teacher"] = phase(
                f"cache-teacher-{split}",
                partial(frozen_predictions, teacher, data["x"], device),
            )
        del teacher, best
        state["students"] = []
        for rate_index, rate in enumerate(RATES):
            for seed in spec["studentSeeds"]:
                for arm in ARMS:
                    torch.manual_seed(seed)
                    rng = np.random.default_rng(seed)
                    network = copy.deepcopy(initial).to(device)
                    optimizer = torch.optim.AdamW(
                        network.parameters(), lr=rate, weight_decay=0.0001
                    )
                    name = f"r{rate_index}-{seed}-{arm}"
                    for epoch in range(1, spec["studentEpochs"] + 1):
                        loss = phase(
                            f"student-{name}-{epoch}",
                            partial(update, network, optimizer, rng, arm),
                        )
                    report = {
                        "kind": "student",
                        "rateIndex": rate_index,
                        "rate": rate,
                        "seed": seed,
                        "arm": arm,
                        "epochs": spec["studentEpochs"],
                        "trainLoss": loss,
                        "validation": evaluate(network, validation, device),
                        "controlSHA256": CONTROL_SHA,
                        "data": state["data"],
                        "teacher": state["selectedTeacher"],
                        "engineering": engineering,
                    }
                    path = out / f"model-{name}.json"
                    export(network, mean, scale, path, report)
                    parity_fixtures(
                        network,
                        validation["x"],
                        mean,
                        scale,
                        out / f"parity-{name}.json",
                        path,
                    )
                    state["students"].append({"name": name, **report})
                    state["rssBytes"] = resource.getrusage(
                        resource.RUSAGE_SELF
                    ).ru_maxrss
                    state["mpsBytes"] = torch.mps.current_allocated_memory()
                    atomic(out / "status.json", state)
                    del optimizer, network
        guard()
        state.update(status="complete", finishedAt=time.time())
    except Exception as error:
        state.update(status="failed", error=repr(error))
        raise
    finally:
        atomic(out / "status.json", state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("train", "validation", "control", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--engineering", action="store_true")
    args = parser.parse_args()
    run(
        args.train,
        args.validation,
        args.control,
        args.out,
        args.deadline,
        args.engineering,
    )
