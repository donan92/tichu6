"""Matched update-ratio development, then independent confirmation if qualified."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

import numpy as np

from train import atomic, digest, summary

RATIOS = {"control": (4, 1), "quarter": (1, 1), "sixteenth": (1, 4)}
SEEDS = [84211, 52793]


def read_report(directory):
    report = json.loads((directory / "development-report.json").read_text())
    status = json.loads((directory / "status.json").read_text())
    if not report.get("complete") or status["status"] != "complete" or status["errors"]:
        raise ValueError("Development child did not complete cleanly")
    if digest(report["weights"]) != report["weightsHash"]:
        raise ValueError("Development weights changed")
    item = report["latestEvaluation"]
    if digest(item["path"]) != item["hash"]:
        raise ValueError("Development result changed")
    return report, json.loads(Path(item["path"]).read_text())


def select_candidate(root, seeds=SEEDS):
    comparisons = {}
    for name in RATIOS:
        if name == "control":
            continue
        differences, vs_control, seed_means, guards = [], [], [], []
        for seed in seeds:
            directory = root / f"seed-{seed}-{name}"
            report, latest = read_report(directory)
            control_report, control = read_report(root / f"seed-{seed}-control")
            if (
                report["rounds"] != control_report["rounds"]
                or report["deadlineReached"]
            ):
                raise ValueError("Incomplete or unmatched development exposure")
            initial = json.loads((directory / "development-0.json").read_text())
            reference_initial = json.loads(
                (root / f"seed-{seed}-control/development-0.json").read_text()
            )
            if initial["results"] != reference_initial["results"]:
                raise ValueError("Matched initializer produced different validation")
            key = "student-mixed-3"
            values = np.asarray(latest["results"][key]).reshape(-1, 2)
            delta = values - np.asarray(initial["results"][key]).reshape(-1, 2)
            differences.append(delta)
            vs_control.append(
                values - np.asarray(control["results"][key]).reshape(-1, 2)
            )
            seed_means.append(float(delta.mean()))
            before, after = (x["behavior"][key]["rates"] for x in [initial, latest])
            guards.append(
                {
                    "seed": seed,
                    "overcallChange": after["overcallPartner"]
                    - before["overcallPartner"],
                    "missedFinishChange": after["missedFinish"]
                    - before["missedFinish"],
                    "firstOutChange": after["firstOut"] - before["firstOut"],
                }
            )
        prior = summary(np.concatenate(differences))
        control = summary(np.concatenate(vs_control))
        eligible = (
            prior["mean"] >= 5
            and prior["interval95"][0] > 0
            and control["interval95"][0] > 0
            and min(seed_means) >= 0
            and all(
                g["overcallChange"] <= 0.02
                and g["missedFinishChange"] <= 0.02
                and g["firstOutChange"] >= -0.02
                for g in guards
            )
        )
        comparisons[name] = {
            "vsInitial": prior,
            "vsControl": control,
            "seedMeanChanges": seed_means,
            "behaviorGuards": guards,
            "eligible": eligible,
        }
    eligible = [name for name, result in comparisons.items() if result["eligible"]]
    chosen = max(
        eligible, key=lambda name: comparisons[name]["vsInitial"]["mean"], default=None
    )
    return {
        "chosen": chosen,
        "comparisons": comparisons,
        "unit": "paired score change; conditional on two training seeds",
        "note": "Development selection only; independent confirmation required. No production promotion.",
    }


def run(args):
    args.node = shutil.which(args.node)
    if not args.node:
        raise ValueError("Node runtime unavailable")
    node_version = subprocess.check_output([args.node, "--version"], text=True).strip()
    root = Path(args.out).resolve()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    pointer, lock = root / "study.json", root / "lock.json"
    if lock.exists():
        try:
            os.kill(json.loads(lock.read_text())["pid"], 0)
        except ProcessLookupError:
            lock.unlink()
        else:
            raise ValueError("Recovery supervisor already active")
    if pointer.exists():
        if not args.resume:
            raise ValueError("Existing study requires --resume")
        state = json.loads(pointer.read_text())
        if state["status"] in ["complete", "needs_revision", "deadline_reached"]:
            raise ValueError("Finished study cannot be restarted")
        args.deadline = state["deadline"]
        if (
            state["sourceHash"] != digest(__file__)
            or state["smoke"] != args.smoke
            or state["nodeVersion"] != node_version
        ):
            raise ValueError("Study source/settings changed")
        child_pid = state.get("childPid")
        if child_pid:
            try:
                os.kill(child_pid, 0)
            except ProcessLookupError:
                pass
            else:
                raise ValueError("Recorded child is still active; do not duplicate")
    else:
        state = {
            "status": "running",
            "namespace": "six-t-recovery-" + str(uuid.uuid4()),
            "deadline": args.deadline,
            "completed": [],
            "smoke": args.smoke,
            "sourceHash": digest(__file__),
            "roundsPerArm": 4 if args.smoke else 2048,
            "seeds": SEEDS,
            "primary": "student",
            "ratios": RATIOS,
            "node": args.node,
            "nodeVersion": node_version,
        }
    with lock.open("x") as stream:
        json.dump({"pid": os.getpid()}, stream)

    def child(label, ratio, seed, initial=None, confirmation=False):
        output = root / label
        report = output / (
            "final-report.json" if confirmation else "development-report.json"
        )
        if label in state["completed"]:
            return
        if report.exists() and json.loads(report.read_text()).get("complete"):
            status = json.loads((output / "status.json").read_text())
            if status["status"] != "complete" or status["errors"]:
                raise ValueError("Report exists without clean child completion")
            state["completed"].append(label)
            return
        updates, every = RATIOS[ratio]
        command = [
            sys.executable,
            "research/torch/recovery.py",
            f"--out={output}",
            f"--deadline={args.deadline}",
            f"--template={args.template}",
            f"--node={args.node}",
            "--device=mps",
            "--actors=4",
            "--profile=combined",
            "--call-scenarios",
            f"--model-seed={seed}",
            f"--rl-updates={updates}",
            f"--update-every={every}",
            f"--namespace={state['namespace']}:{'confirmation' if confirmation else 'development'}:{seed}",
            f"--validation-pairs={2 if args.smoke else 256}",
            f"--final-pairs={2 if args.smoke else 1000}",
            f"--validation-rounds={0 if confirmation else state['roundsPerArm'] // 2}",
            f"--train-rounds={0 if confirmation else state['roundsPerArm']}",
            f"--warm-rounds={4 if args.smoke else 1000}",
        ]
        if args.smoke:
            command.append("--smoke")
        if not confirmation:
            command.append("--development-only")
        if initial:
            command.append(f"--initial={initial}")
        if (output / "checkpoint.json").exists():
            if (output / "final-manifest.json").exists():
                raise ValueError("Interrupted sealed final: preserve and review")
            command.append("--resume")
        state.update(
            status="running",
            phase=label,
            pid=os.getpid(),
            command=command,
            cwd=str(Path.cwd()),
            updatedAt=time.time(),
        )
        atomic(pointer, state)
        with (root / f"{label}.log").open("ab") as log:
            process = subprocess.Popen(command, stdout=log, stderr=log)
            state["childPid"] = process.pid
            atomic(pointer, state)
            code = process.wait()
        status = json.loads((output / "status.json").read_text())
        if (
            code
            or not report.exists()
            or status["status"] != "complete"
            or status["errors"]
        ):
            raise RuntimeError(f"Incomplete child {label}; inspect status/log")
        state["completed"].append(label)
        state.pop("childPid", None)
        atomic(pointer, state)

    try:
        for seed in SEEDS:
            for ratio in RATIOS:
                if time.time() >= args.deadline:
                    state["status"] = "deadline_reached"
                    return
                initial = (
                    None
                    if ratio == "control"
                    else root / f"seed-{seed}-control/initial.json"
                )
                child(f"seed-{seed}-{ratio}", ratio, seed, initial)
        selection = select_candidate(root)
        atomic(root / "selection.json", selection)
        state["selection"] = selection
        if not selection["chosen"] or args.smoke:
            state["status"] = "needs_revision" if not args.smoke else "complete"
            state["nextStep"] = (
                "Review development behavior and credit assignment; launch a new isolated experiment before the original deadline. Do not reuse final results for tuning."
            )
        elif time.time() < args.deadline:
            child("confirmation", selection["chosen"], 77319, confirmation=True)
            state["status"] = "complete"
        else:
            state["status"] = "deadline_reached"
    except Exception as error:
        state.update(status="failed", error=str(error))
        raise
    finally:
        state.update(updatedAt=time.time(), pid=os.getpid())
        atomic(pointer, state)
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--deadline", required=True, type=float)
    parser.add_argument("--template", required=True)
    parser.add_argument("--node", default="node")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    run(parser.parse_args())
