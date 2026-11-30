"""Bounded local research cycles; never activate or deploy a model."""

import json
import os
import shutil
import subprocess
import time
import uuid

import train_local as local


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
    parent = None
    hashes = {}

    def save():
        local.atomic(out / "series.json", state)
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
            entry = {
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
            )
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
