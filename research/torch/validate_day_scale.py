"""Fixed all-snapshot DEVELOPMENT matches after both current actor pools exit."""

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

from day_program import TRAINING_END, Bridge, atomic, summary, verify_runtime

SEEDS = (202611295, 202611296)
EPOCHS = (1, 2, 4, 8, 16)
CORE = (
    "src/game.js",
    "src/bot-structure.js",
    "src/bot-declaration.js",
    "research/duplicate-plan/strategy.js",
    "research/day-program/simulation-act.js",
    "research/day-program/policy.js",
    "research/day-program/neural-features.js",
    "research/day-program/neural-policy.js",
)


def read(path):
    return json.loads(path.read_text())


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def dependencies_ready(root, dependencies, process_alive=alive):
    ready = True
    for name, pid in dependencies.items():
        status = read(root / name / "status.json")
        if status.get("pid") != pid:
            raise ValueError("Dependency process identity changed")
        if status["status"] == "failed":
            raise RuntimeError(f"Dependency failed: {name}")
        running = process_alive(pid)
        if not running and status["status"] != "complete":
            raise RuntimeError(f"Dependency stopped without completing: {name}")
        ready = ready and not running and status["status"] == "complete"
    return ready


def catalog(root):
    scale, wide = root / "neural-scale", root / "neural-wide"
    if any(
        read(path / "status.json")["status"] != "complete" for path in (scale, wide)
    ):
        raise ValueError("Both dependency studies must be complete")
    parameters = read(scale / "reference.json")["parameters"]
    prior_manifest = read(wide / "manifest.json")
    prior = prior_manifest["models"]
    models = [parameters, prior[-1]]
    provenance = [{"kind": "compact-data-reference"}, {"kind": "selected-compact"}]
    for seed in SEEDS:
        for epoch in EPOCHS:
            path = scale / f"fit/model-{seed}-{epoch:02}.json"
            model = read(path)
            if model.get("seed") != seed or model.get("epoch") != epoch:
                raise ValueError("Snapshot identity differs from registered schedule")
            parity = read(scale / f"fit/parity-{seed}-{epoch:02}.json")
            if hashlib.sha256(path.read_bytes()).hexdigest() != parity["modelSHA256"]:
                raise ValueError("Snapshot differs from verified parity artifact")
            for threshold in (10, 20):
                models.append(
                    {
                        "kind": "neural",
                        "path": str(path),
                        "parameters": parameters,
                        "threshold": threshold,
                    }
                )
                provenance.append(
                    {
                        "kind": "expanded-data",
                        "seed": seed,
                        "epoch": epoch,
                        "threshold": threshold,
                    }
                )
    eligible = []
    for index, model in enumerate(prior):
        if not isinstance(model, dict) or model.get("kind") != "neural":
            continue
        team = read(wide / f"team-{index}.json")["report"]
        mixed = read(wide / f"mixed-{index}.json")["report"]
        if mixed["winRate"] >= 0.5 and team["meanMargin"] > 0:
            eligible.append((team["meanMargin"], index))
    if eligible:
        _, index = max(eligible, key=lambda item: (item[0], -item[1]))
        path = Path(prior[index]["path"])
        if (
            hashlib.sha256(path.read_bytes()).hexdigest()
            != prior_manifest["hashes"][path.name]
        ):
            raise ValueError("Retained model differs from wider evaluation artifact")
        models.append(prior[index])
        provenance.append({"kind": "retained-early-neural", "wideIndex": index})
    return models, provenance


def run(runtime, root, out, actors, dependencies):
    sources = verify_runtime(runtime)
    out.mkdir(parents=False, exist_ok=False)
    status = {
        "status": "waiting",
        "pid": os.getpid(),
        "dependencies": dependencies,
        "completed": [],
    }
    bridge = None
    try:
        atomic(out / "status.json", status)
        while not dependencies_ready(root, dependencies):
            if time.time() >= TRAINING_END:
                raise TimeoutError("Training cutoff reached while waiting")
            time.sleep(10)
        if time.time() >= TRAINING_END:
            raise TimeoutError("Training window closed")
        for name in dependencies:
            dependency_sources = read(
                root
                / name
                / ("status.json" if name == "neural-scale" else "manifest.json")
            )["sources"]
            if any(sources[file] != dependency_sources[file] for file in CORE):
                raise ValueError("Core policy or engine changed across studies")
        models, provenance = catalog(root)
        artifacts = {
            str(root / "neural-wide" / name): hashlib.sha256(
                (root / "neural-wide" / name).read_bytes()
            ).hexdigest()
            for name in [
                "manifest.json",
                *[
                    f"{scenario}-{index}.json"
                    for scenario in ("team", "mixed")
                    for index in range(6)
                ],
            ]
        }
        for model in models:
            if isinstance(model, dict):
                artifacts[model["path"]] = hashlib.sha256(
                    Path(model["path"]).read_bytes()
                ).hexdigest()

        def verify_inputs():
            verify_runtime(runtime)
            if any(
                hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected
                for path, expected in artifacts.items()
            ):
                raise ValueError("Frozen comparison artifact changed")

        deadline = min(TRAINING_END, time.time() + 3 * 3600)
        atomic(
            out / "manifest.json",
            {
                "purpose": "DEVELOPMENT ONLY",
                "sources": sources,
                "models": models,
                "provenance": provenance,
                "artifacts": artifacts,
                "deadline": deadline,
                "actors": actors,
                "pairs": {"team": 256, "mixed": 128},
            },
        )
        verify_inputs()
        bridge = Bridge(runtime, actors, out, deadline)
        status.update(status="running", actorPid=bridge.child.pid, deadline=deadline)
        for scenario, pairs in (("team", 256), ("mixed", 128)):
            for index, model in enumerate(models):
                rows = []
                for start in range(0, pairs, 128):
                    verify_inputs()
                    status["current"] = {
                        "scenario": scenario,
                        "model": index,
                        "pairStart": start,
                    }
                    atomic(out / "status.json", status)
                    result = bridge.request(
                        namespace=f"day-neural-scale-development-20261129:{scenario}",
                        models=[model],
                        pairs=min(128, pairs - start),
                        pairStart=start,
                        mode="match",
                        scenario=scenario,
                        fastHistory=True,
                    )
                    chunk = result["models"][0]
                    if [row["pair"] for row in chunk] != list(
                        range(start, start + min(128, pairs - start))
                    ):
                        raise ValueError("Incomplete or misaligned evaluation chunk")
                    atomic(
                        out / f"{scenario}-{index}-{start:04}.json", {"pairs": chunk}
                    )
                    rows.extend(chunk)
                report = summary(rows)
                atomic(
                    out / f"{scenario}-{index}.json",
                    {"model": model, "report": report, "pairs": rows},
                )
                status["completed"].append(
                    {"scenario": scenario, "model": index, **report}
                )
                atomic(out / "status.json", status)
                print(json.dumps(status["completed"][-1]), flush=True)
        verify_inputs()
        status["status"] = "complete"
    except Exception as error:
        status["status"] = "failed"
        status["error"] = repr(error)
        raise
    finally:
        if bridge is not None:
            bridge.close()
        atomic(out / "status.json", status)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=16)
    parser.add_argument("--scale-pid", type=int, required=True)
    parser.add_argument("--wide-pid", type=int, required=True)
    args = parser.parse_args()
    if min(args.scale_pid, args.wide_pid) <= 0:
        parser.error("Dependency PIDs must be positive")
    run(
        args.runtime.resolve(),
        args.root.resolve(),
        args.out.resolve(),
        args.actors,
        {"neural-scale": args.scale_pid, "neural-wide": args.wide_pid},
    )
