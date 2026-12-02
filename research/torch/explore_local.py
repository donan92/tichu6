"""Generate a fresh, bounded pass/bomb opportunity diagnostic (no training)."""

import argparse
import json
import time
import uuid

import train_local as local


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rounds", type=int, default=2000)
    p.add_argument("--actors", type=int, default=4)
    p.add_argument("--hours", type=float, default=12)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)
    if (
        not 2 <= args.rounds <= 20000
        or args.rounds % 2
        or not 1 <= args.actors <= 16
        or not 0 < args.hours <= 168
    ):
        raise ValueError("Use even rounds 2..20000, actors 1..16, hours (0,168]")
    config = {
        "namespace": "opportunity-" + uuid.uuid4().hex,
        "pairs": args.rounds // 2,
        "actors": args.actors,
        "deadline": (time.time() + args.hours * 3600) * 1000,
        "scope": "exploratory-rollouts-not-policy-validation",
    }
    if args.dry_run:
        print(json.dumps(config, indent=2))
        return
    out = local.ROOT / ".research-private" / config["namespace"]
    out.mkdir(parents=True, exist_ok=False)
    runtime = local.freeze(out)
    state = {"status": "running", "deploymentAuthorized": False}
    local.atomic(out / "status.json", state)
    print(f"Exploration directory: {out}", flush=True)
    try:
        local.command(
            ["node", str(runtime / "research/local/export-parent.mjs"), str(out)],
            out / "export.log",
            config["deadline"] / 1000,
            runtime,
        )
        config["artifacts"] = {
            name: local.digest(out / name) for name in ("parent.json", "reference.json")
        }
        local.atomic(out / "manifest.json", config)
        local.verify_runtime(runtime)
        local.command(
            ["node", str(runtime / "research/local/explore-actions.mjs"), str(out)],
            out / "explore.log",
            config["deadline"] / 1000,
            runtime,
        )
        local.verify_runtime(runtime)
        local.verify_artifacts(out, config["artifacts"])
        state["status"] = "complete"
        print((out / "opportunity-report.json").read_text(), flush=True)
    except (Exception, KeyboardInterrupt) as error:
        state.update(status="incomplete", error=repr(error))
        raise
    finally:
        local.atomic(out / "status.json", state)


if __name__ == "__main__":
    main()
