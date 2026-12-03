"""Bounded local research cycles; never activate or deploy a model."""

import json
import os
import shutil
import subprocess
import time
import uuid

import train_local as local
from local_schedule import AdaptiveSchedule, explain


def run_series(config):
    out = local.ROOT / ".research-private" / config["namespace"]
    out.mkdir(parents=True, exist_ok=False)
    runtime = local.freeze(out)
    deadline = time.time() + config["hours"] * 3600
    state = {
        "status": "running",
        "deadline": deadline,
        "cycles": [],
        "champion": None,
        "deploymentAuthorized": False,
    }
    local.atomic(out / "manifest.json", config)
    schedule = (
        AdaptiveSchedule(
            config["learning_rate"], config["anchor_weight"], config["stall_cycles"]
        )
        if config.get("adaptive")
        else None
    )
    if schedule:
        state["experimentPlan"] = schedule.settings
        state["nextAction"] = "start-baseline"
    parent = None
    hashes = {}

    def save():
        local.atomic(out / "series.json", state)
        summary = [
            "# Local research progress",
            "",
            f"Status: {state['status']}",
            f"Completed cycles: {sum(c['status'] == 'complete' for c in state['cycles'])}",
            f"Next action: {state.get('nextAction', 'fixed-setting')}",
            f"Champion: {state.get('champion')}",
            "",
            "Development evaluation only. Fresh independent confirmation is required.",
            f"Action space: {config.get('action_space', 'cards')}. No automatic deployment; bomb expansion is not implemented.",
        ]
        for index, cycle in enumerate(state["cycles"], 1):
            summary.append(
                f"- Cycle {index}: {cycle['status']}; setting={cycle.get('setting')}; "
                f"promoted={cycle.get('promoted')}; reasons={cycle.get('reasons')}; "
                f"decision={cycle.get('decision')}"
            )
        (out / "summary.md").write_text("\n".join(summary) + "\n")

        local.atomic(
            out / "status.json",
            {
                "status": state["status"],
                "stage": "continuous",
                "error": state.get("error"),
                "deploymentAuthorized": False,
            },
        )

    print(f"Series directory: {out}", flush=True)
    save()
    try:
        while time.time() < deadline:
            if schedule and schedule.exhausted:
                state["status"] = "stagnation"
                break
            if config["max_cycles"] and len(state["cycles"]) >= config["max_cycles"]:
                state["status"] = "cycle-limit"
                break
            if shutil.disk_usage(out).free < config["min_free_gib"] * 1024**3:
                state["status"] = "disk-limit"
                break
            local.verify_runtime(runtime)
            for path, expected in hashes.items():
                if local.digest(path) != expected:
                    raise ValueError(f"Series parent changed: {path}")
            cycle = {
                **config,
                "namespace": f"local-{uuid.uuid4().hex}",
                "seed": int.from_bytes(os.urandom(4), "big"),
                "continuous": False,
            }
            if config.get("action_space") == "pass":
                cycle["pass_parent_active"] = bool(
                    parent and parent["parent.json"].name == "candidate.json"
                )
            if schedule:
                setting = schedule.current()
                cycle.update({k: v for k, v in setting.items() if k != "name"})
            entry = {
                "setting": schedule.current() if schedule else None,
                "directory": str(local.ROOT / ".research-private" / cycle["namespace"]),
                "status": "running",
                "startedAt": time.time(),
            }
            state["cycles"].append(entry)
            save()
            result = local.run_once(cycle, deadline, parent=parent, frozen=runtime)
            report = json.loads((result / "report.json").read_text())
            # Only full, independently evaluated cycles may replace the research
            # champion. This is adaptive selection, NOT a production confirmation.
            promoted = (
                config["profile"] == "full" and report["eligibleForReview"] is True
            )
            if parent is None or promoted:
                parent = {
                    "parent.json": result
                    / ("candidate.json" if promoted else "parent.json"),
                    "reference.json": result / "reference.json",
                }
                if config.get("action_space") == "pass":
                    parent["card-base.json"] = result / "card-base.json"
                hashes = {path: local.digest(path) for path in parent.values()}
                state["champion"] = {
                    "path": str(parent["parent.json"]),
                    "sha256": hashes[parent["parent.json"]],
                    "reference": str(parent["reference.json"]),
                }
            entry.update(
                status="complete",
                finishedAt=time.time(),
                promoted=promoted,
                report=str(result / "report.json"),
                statistics=report["statistics"],
                reasons=explain(report),
            )
            if schedule:
                entry["decision"] = schedule.observe(promoted)
                state["nextAction"] = entry["decision"]
            save()
        else:
            state["status"] = "time-limit"
    except KeyboardInterrupt:
        state.update(status="interrupted")
        if state["cycles"] and state["cycles"][-1]["status"] == "running":
            state["cycles"][-1]["status"] = "interrupted"
        raise
    except Exception as error:
        # A deadline can interrupt generation, fitting or a match batch. Partial
        # output is retained, but cannot be considered for champion selection.
        timed_out = time.time() >= deadline and isinstance(
            error, (TimeoutError, subprocess.TimeoutExpired, RuntimeError)
        )
        state.update(status="time-limit" if timed_out else "failed", error=str(error))
        if state["cycles"] and state["cycles"][-1]["status"] == "running":
            state["cycles"][-1]["status"] = "incomplete"
        if not timed_out:
            raise
    finally:
        save()
    print(f"Series stopped: {state['status']}; results: {out}", flush=True)
    return out
