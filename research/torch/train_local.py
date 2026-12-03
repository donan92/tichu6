"""User-run local training: fresh data, warm-start GPU fit, held-out match report.

No historical private artifacts, fixed calendar dates, API calls or deployment.
"""

import argparse
import copy
import hashlib
import json
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path

import numpy as np
import torch

from confirm_day_final import validate_rows
from day_program import Bridge, atomic, verify_runtime
from day_tensor_memory import (
    check_live_memory,
    normalize_in_place,
    system_memory,
    tensor_budget,
)
from train_day_choice import evaluate, export, load_data, parity_fixtures
from train_day_teacher import load_parent, preserving_loss, validate_teacher_data

ROOT = Path(__file__).resolve().parents[2]
PROFILES = {
    "smoke": {"train": 128, "validation": 64, "epochs": 1, "pairs": 4},
    "quick": {"train": 4096, "validation": 512, "epochs": 4, "pairs": 128},
    "full": {"train": 65536, "validation": 8192, "epochs": 8, "pairs": 2048},
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_artifacts(out, hashes):
    for name, expected in hashes.items():
        if digest(out / name) != expected:
            raise ValueError(f"Frozen artifact changed: {name}")


def device_for(request):
    available = torch.backends.mps.is_available()
    if request == "mps" and not available:
        raise RuntimeError("Apple MPS is unavailable; use --device cpu to debug")
    return "mps" if request == "mps" or request == "auto" and available else "cpu"


def command(args, log, deadline, cwd, cancel=None):
    with log.open("w") as stream:
        process = subprocess.Popen(args, cwd=cwd, stdout=stream, stderr=stream)
        try:
            while process.poll() is None:
                if cancel is not None and cancel.is_set():
                    raise InterruptedError("Pipeline cancelled")
                if time.time() >= deadline:
                    raise TimeoutError("Command time limit reached")
                try:
                    process.wait(timeout=min(0.25, max(0.01, deadline - time.time())))
                except subprocess.TimeoutExpired:
                    pass
            if process.returncode:
                raise RuntimeError(f"Command failed ({process.returncode}); see {log}")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def freeze(out):
    runtime = out / "runtime"
    runtime.mkdir()
    paths = (
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
        )
        .decode()
        .split("\0")
    )
    sources = {}
    for name in sorted(set(filter(None, paths))):
        source = ROOT / name
        if source.suffix not in {
            ".py",
            ".js",
            ".mjs",
            ".ts",
            ".json",
            ".toml",
            ".lock",
        }:
            continue
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"Not a regular source: {name}")
        target = runtime / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        sources[name] = digest(target)
    atomic(runtime / "sources.json", sources)
    return runtime


def fit(out, config, deadline, train_roots=None):
    """Keep network/optimizer across sealed chunks; validation never trains."""
    device = config["device"]
    torch.set_num_threads(2)
    torch.manual_seed(config["seed"])
    parent_sha = digest(out / "parent.json")
    network, mean, scale, _ = load_parent(out / "parent.json", parent_sha)
    teacher = copy.deepcopy(network).to(device).eval().requires_grad_(False)
    network = network.to(device)
    optimizer = torch.optim.AdamW(
        network.parameters(), lr=config["learning_rate"], weight_decay=0.0001
    )
    rng = np.random.default_rng(config["seed"])
    best, history, seen = float("inf"), [], set()
    validation = None
    for chunk, root in enumerate(
        train_roots if train_roots is not None else [out / "train"], 1
    ):
        roots = [root, out / "validation"]
        allocation = tensor_budget(roots, system_memory())
        train = load_data(root)
        if validation is None:
            validation = load_data(roots[1])
            normalize_in_place(validation["x"], mean, scale)
            for key in ("x", "y", "mask"):
                validation[key] = torch.from_numpy(validation[key])
        validate_teacher_data(
            train,
            validation,
            parent_sha,
            config["threshold"],
            config.get("action_space", "cards"),
            config.get("artifacts", {}).get("card-base.json"),
        )
        if seen & train["deals"]:
            raise ValueError("Repeated training deals across chunks")
        seen.update(train["deals"])
        normalize_in_place(train["x"], mean, scale)
        for key in ("x", "y", "mask"):
            train[key] = torch.from_numpy(train[key])
        tensor_bytes = sum(
            item[k].numel() * item[k].element_size()
            for item in (train, validation)
            for k in ("x", "y", "mask")
        )
        cached = device == "mps" and tensor_bytes <= allocation["cacheLimitBytes"]
        if cached:
            for item in (train, validation):
                for key in ("x", "y", "mask"):
                    item[key] = item[key].to(device)
        stale = 0
        for epoch in range(1, config["epochs"] + 1):
            epoch_started = time.time()
            check_live_memory(allocation["initialMemory"], system_memory())
            network.train()
            permutation = rng.permutation(len(train["x"]))
            for start in range(0, len(train["x"]), config["batch_size"]):
                if time.time() >= deadline:
                    raise TimeoutError("Time limit reached during fit")
                index = torch.as_tensor(
                    permutation[start : start + config["batch_size"]],
                    device=device if cached else "cpu",
                )
                x, y, mask = [train[k][index].to(device) for k in ("x", "y", "mask")]
                with torch.no_grad():
                    target = teacher(x).squeeze(-1)
                optimizer.zero_grad(set_to_none=True)
                loss = preserving_loss(
                    network(x).squeeze(-1),
                    y,
                    mask,
                    target,
                    config.get("anchor_weight", 1),
                )
                if not torch.isfinite(loss):
                    raise ValueError("Nonfinite loss")
                loss.backward()
                torch.nn.utils.clip_grad_norm_(network.parameters(), 5)
                optimizer.step()
            score = evaluate(network, validation, device)["loss"]
            if not np.isfinite(score):
                raise ValueError("Nonfinite validation loss")
            improved = score < best
            if improved:
                best, stale = score, 0
                export(
                    network,
                    mean,
                    scale,
                    out / "candidate.json",
                    {
                        "chunk": chunk,
                        "epoch": epoch,
                        "parentSHA256": parent_sha,
                        "actionSpace": config.get("action_space", "cards"),
                        "cardBaseSHA256": config.get("artifacts", {}).get(
                            "card-base.json"
                        ),
                    },
                )
                parity_fixtures(
                    network,
                    validation["x"],
                    mean,
                    scale,
                    out / "parity.json",
                    out / "candidate.json",
                )
            else:
                stale += 1
            history.append(
                {
                    "chunk": chunk,
                    "epoch": epoch,
                    "startedAt": epoch_started,
                    "finishedAt": time.time(),
                    "validationLoss": score,
                    "selected": improved,
                }
            )
            atomic(
                out / "fit-status.json",
                {
                    "history": history,
                    "device": device,
                    "cached": cached,
                    "tensorBytes": tensor_bytes,
                    "bestLoss": best,
                },
            )
            print(
                f"chunk={chunk} epoch={epoch} validation_loss={score:.6f}", flush=True
            )
            if stale >= 3:
                break
        # Release the consumed chunk before waiting for the next producer result.
        del train, x, y, mask, target, loss, index
        if device == "mps":
            torch.mps.synchronize()
            torch.mps.empty_cache()


def evaluate_matches(out, config, runtime, deadline):
    reference = json.loads((out / "reference.json").read_text())
    base = {
        "kind": "neural",
        "parameters": reference["parameters"],
        "threshold": reference["threshold"],
    }
    pass_mode = config.get("action_space") == "pass"
    expanded = {
        **base,
        "kind": "neural-pass",
        "cardBasePath": str(out / "card-base.json"),
        "passThreshold": 5,
    }
    candidate = {
        **(expanded if pass_mode else base),
        "path": str(out / "candidate.json"),
    }
    parent = {
        **(expanded if pass_mode and config.get("pass_parent_active") else base),
        "path": str(out / "parent.json"),
    }
    # Freeze selection before opening held-out complete matches.
    atomic(
        out / "selection.json",
        {
            "candidateSHA256": digest(out / "candidate.json"),
            "parentSHA256": digest(out / "parent.json"),
            "candidate": candidate,
            "parent": parent,
        },
    )
    hashes = {
        name: digest(out / name)
        for name in ("candidate.json", "parent.json", "reference.json")
    }
    if pass_mode:
        hashes["card-base.json"] = digest(out / "card-base.json")
    bridge = Bridge(runtime, config["actors"], out, deadline)
    results = {}
    try:
        for scenario in ("team", "mixed", "duo"):
            count = (
                config["pairs"] if scenario == "team" else max(4, config["pairs"] // 4)
            )
            rows = [[], []]
            for start in range(0, count, 128):
                verify_runtime(runtime)
                verify_artifacts(out, hashes)
                result = bridge.request(
                    namespace=f"{config['namespace']}:TEST:{scenario}",
                    scenario=scenario,
                    models=[candidate, parent],
                    opponent=parent,
                    pairs=min(128, count - start),
                    pairStart=start,
                    mode="match",
                    fastHistory=True,
                )
                chunk = result["models"]
                for index, values in enumerate(chunk):
                    validate_rows(values, start, min(128, count - start))
                    rows[index].extend(values)
                atomic(out / f"test-{scenario}-{start:05}.json", chunk)
            results[scenario] = {"candidate": rows[0], "reference": rows[1]}
        verify_artifacts(out, hashes)
        atomic(out / "evaluation.json", results)
    finally:
        bridge.close()


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile", choices=PROFILES, default="full")
    p.add_argument("--device", choices=("auto", "mps", "cpu"), default="auto")
    p.add_argument("--actors", type=int, default=min(16, os.cpu_count() or 1))
    p.add_argument("--epochs", type=int)
    p.add_argument("--learning-rate", type=float, default=0.000003)
    p.add_argument("--batch-size", type=int, default=1024)
    p.add_argument("--hours", type=float, default=24)
    p.add_argument("--action-space", choices=("cards", "pass"), default="cards")
    p.add_argument("--adaptive", action="store_true")
    p.add_argument("--stall-cycles", type=int, default=2)
    p.add_argument("--anchor-weight", type=int, choices=(0, 1, 4), default=1)
    p.add_argument("--pipeline", action="store_true")
    p.add_argument("--chunk-games", type=int, default=4096)
    p.add_argument("--continuous", action="store_true")
    p.add_argument("--max-cycles", type=int)
    p.add_argument("--min-free-gib", type=float, default=20)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--status", nargs="?", const="latest")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    if args.status:
        candidates = list((ROOT / ".research-private").glob("local-*"))
        if args.status == "latest":
            if not candidates:
                raise ValueError("No local training runs found")
            target = max(candidates, key=lambda p: p.stat().st_mtime)
        else:
            target = Path(args.status).resolve()
        result = {"directory": str(target)}
        for name in (
            "status.json",
            "series.json",
            "fit-status.json",
            "report.json",
            "train/manifest.json",
            "validation/manifest.json",
        ):
            path = target / name
            if path.exists():
                value = json.loads(path.read_text())
                result[name] = {
                    k: value[k]
                    for k in (
                        "nextAction",
                        "experimentPlan",
                        "cycles",
                        "champion",
                        "deadline",
                        "status",
                        "stage",
                        "error",
                        "history",
                        "device",
                        "bestLoss",
                        "games",
                        "completedGames",
                        "samples",
                        "eligibleForReview",
                    )
                    if k in value
                }
        print(json.dumps(result, indent=2))
        return
    if (
        not 1 <= args.actors <= 16
        or args.adaptive
        and not args.continuous
        or not 1 <= args.stall_cycles <= 10
        or not 0 <= args.anchor_weight <= 10
        or not 32 <= args.chunk_games <= 65536
        or not 1 <= args.min_free_gib <= 10000
        or args.max_cycles is not None
        and args.max_cycles < 1
        or args.max_cycles is not None
        and not args.continuous
        or not 0 < args.hours <= 168
        or not 1 <= args.batch_size <= 8192
        or not 0 < args.learning_rate <= 0.001
        or args.epochs is not None
        and not 1 <= args.epochs <= 64
    ):
        raise ValueError("Invalid actor/time/batch/rate/epoch limit")
    config = {**PROFILES[args.profile], **vars(args), "device": device_for(args.device)}
    config["epochs"] = args.epochs or PROFILES[args.profile]["epochs"]
    config.update(
        namespace=f"local-{uuid.uuid4().hex}", seed=int.from_bytes(os.urandom(4), "big")
    )
    if args.dry_run:
        print(json.dumps(config, indent=2))
        return
    if args.continuous:
        from train_local_series import run_series

        run_series(config)
    else:
        run_once(config, time.time() + args.hours * 3600)


def run_once(config, deadline, parent=None, frozen=None):
    out = ROOT / ".research-private" / config["namespace"]
    out.mkdir(parents=True, exist_ok=False)
    if frozen is None:
        runtime = freeze(out)
    else:
        verify_runtime(frozen)
        runtime = Path(shutil.copytree(frozen, out / "runtime"))
    state = {"status": "running", "stage": "export-parent"}

    def run(command_args, name):
        verify_runtime(runtime)
        verify_artifacts(out, config.get("artifacts", {}))
        command(command_args, out / f"{name}.log", deadline, runtime)

    try:
        if parent is None:
            run(
                ["node", str(runtime / "research/local/export-parent.mjs"), str(out)],
                "export",
            )
        else:
            for name, source in parent.items():
                shutil.copyfile(source, out / name)
        if (
            config.get("action_space") == "pass"
            and not (out / "card-base.json").exists()
        ):
            shutil.copyfile(out / "parent.json", out / "card-base.json")
        config["threshold"] = json.loads((out / "reference.json").read_text())[
            "threshold"
        ]
        config["artifacts"] = {
            name: digest(out / name) for name in ("parent.json", "reference.json")
        }
        if config.get("action_space") == "pass":
            config["artifacts"]["card-base.json"] = digest(out / "card-base.json")
        config["deadline"] = deadline
        atomic(out / "manifest.json", config)
        print(f"Run directory: {out}", flush=True)
        from train_local_pipeline import generate_data, pipelined_roots

        if config.get("pipeline"):
            state["stage"] = "pipeline"
            atomic(out / "status.json", state)
            generate_data(
                out, config, runtime, deadline, "validation", config["validation"]
            )
            with pipelined_roots(out, config, runtime, deadline) as roots:
                fit(out, config, deadline, roots)
        else:
            for split in ("train", "validation"):
                state["stage"] = f"generate-{split}"
                atomic(out / "status.json", state)
                generate_data(out, config, runtime, deadline, split, config[split])
            state["stage"] = "fit"
            atomic(out / "status.json", state)
            verify_artifacts(out, config["artifacts"])
            fit(out, config, deadline)
        run(
            [
                "node",
                str(runtime / "research/day-program/neural-parity.mjs"),
                str(out / "candidate.json"),
                str(out / "parity.json"),
            ],
            "parity",
        )
        state["stage"] = "evaluate"
        atomic(out / "status.json", state)
        evaluate_matches(out, config, runtime, deadline)
        run(["node", str(runtime / "research/local/report.mjs"), str(out)], "report")
        verify_runtime(runtime)
        state.update(status="complete", stage="report", deploymentAuthorized=False)
        print((out / "report.json").read_text(), flush=True)
    except (Exception, KeyboardInterrupt) as error:
        state.update(status="failed", error=str(error))
        raise
    finally:
        atomic(out / "status.json", state)
    return out


if __name__ == "__main__":
    main()
