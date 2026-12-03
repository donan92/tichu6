"""Independent, fixed-candidate confirmation against a series' original baseline."""

import argparse
import json
import os
import shutil
import time
import uuid
from pathlib import Path

import train_local as local


def read(path):
    return json.loads(path.read_text())


def select(series):
    state = read(series / "series.json")
    champion = state.get("champion")
    if not champion:
        raise ValueError("Series has no completed champion")
    candidate = Path(champion["path"])
    if local.digest(candidate) != champion["sha256"]:
        raise ValueError("Champion hash mismatch")
    completed = [c for c in state["cycles"] if c["status"] == "complete"]
    if not completed:
        raise ValueError("No completed baseline cycle")
    original = Path(completed[0]["directory"])
    manifest = read(original / "manifest.json")
    local.verify_artifacts(original, manifest["artifacts"])
    reference = original / "reference.json"
    if local.digest(Path(champion["reference"])) != local.digest(reference):
        raise ValueError("Champion and original reference differ")
    if local.digest(candidate) == local.digest(original / "parent.json"):
        raise ValueError("Champion is still the original baseline")
    owner = next(
        (c for c in completed if Path(c["directory"]) == candidate.parent), None
    )
    if owner is None or not owner.get("promoted"):
        raise ValueError("Champion is not a completed promoted candidate")
    selection = read(candidate.parent / "selection.json")
    if selection["candidateSHA256"] != champion["sha256"]:
        raise ValueError("Candidate differs from its evaluated selection")
    local.verify_runtime(series / "runtime")
    sources = {
        "candidate.json": candidate,
        "parent.json": original / "parent.json",
        "reference.json": reference,
    }
    owner_manifest = (
        read(candidate.parent / "manifest.json")
        if (candidate.parent / "manifest.json").exists()
        else {}
    )
    if owner_manifest.get("action_space") == "pass":
        card_base = candidate.parent / "card-base.json"
        if local.digest(card_base) != owner_manifest["artifacts"]["card-base.json"]:
            raise ValueError("Pass card base changed")
        if local.digest(card_base) != local.digest(original / "parent.json"):
            raise ValueError("Pass card base differs from original")
        sources["card-base.json"] = card_base
    return sources


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series", type=Path, required=True)
    parser.add_argument("--actors", type=int, default=4)
    parser.add_argument("--hours", type=float, default=24)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.actors <= 16 or not 0 < args.hours <= 168:
        raise ValueError("Invalid actor/time limit")
    series = args.series.resolve()
    sources = select(series)
    hashes = {name: local.digest(path) for name, path in sources.items()}
    # One full confirmation per candidate/baseline pair. Never keep rerolling
    # independent tests until a candidate happens to pass.
    identity = f"{hashes['candidate.json'][:16]}-{hashes['parent.json'][:16]}"
    if "card-base.json" in sources:
        identity += "-pass-v1"
    namespace = (
        f"confirm-smoke-{uuid.uuid4().hex}" if args.smoke else f"confirm-{identity}"
    )
    out = local.ROOT / ".research-private" / namespace
    config = {
        "namespace": namespace,
        "profile": "smoke" if args.smoke else "full",
        "pairs": 4 if args.smoke else 8192,
        "actors": args.actors,
        "seed": int.from_bytes(os.urandom(4), "big"),
        "series": str(series),
        "artifacts": hashes,
        "deadline": time.time() + args.hours * 3600,
        "purpose": "independent-confirmation-against-original-baseline",
        "action_space": "pass" if "card-base.json" in sources else "cards",
        "pass_parent_active": False,
        "deploymentAuthorized": False,
    }
    if args.dry_run:
        print(json.dumps({**config, "directory": str(out)}, indent=2))
        return
    if out.exists():
        raise ValueError(
            f"Confirmation already exists; inspect it instead of rerolling: {out}"
        )
    out.mkdir(parents=True, exist_ok=False)
    state = {"status": "running", "stage": "freeze", "deploymentAuthorized": False}
    local.atomic(out / "manifest.json", config)
    local.atomic(out / "status.json", state)
    print(f"Confirmation directory: {out}", flush=True)
    try:
        runtime = Path(shutil.copytree(series / "runtime", out / "runtime"))
        local.verify_runtime(runtime)
        for name, source in sources.items():
            shutil.copyfile(source, out / name)
        local.verify_artifacts(out, hashes)
        state["stage"] = "evaluate"
        local.atomic(out / "status.json", state)
        local.evaluate_matches(out, config, runtime, config["deadline"])
        local.verify_artifacts(out, hashes)
        local.verify_runtime(runtime)
        local.command(
            ["node", str(runtime / "research/local/report.mjs"), str(out)],
            out / "report.log",
            config["deadline"],
            runtime,
        )
        report = read(out / "report.json")
        # Keep the original statistics intact; label the independent decision.
        result = {
            **report,
            "confirmedImprovement": not args.smoke and report["eligibleForReview"],
            "candidateSHA256": hashes["candidate.json"],
            "baselineSHA256": hashes["parent.json"],
            "scope": (
                "Fresh confirmation of one frozen candidate against its original "
                "baseline. Synthetic matchups only; no human-strength claim. "
                "Do not use these deals for training or candidate selection."
            ),
        }
        local.atomic(out / "confirmation.json", result)
        state.update(status="complete", stage="report")
        print(json.dumps(result, indent=2), flush=True)
        verdict = (
            "SMOKE ONLY"
            if args.smoke
            else "IMPROVEMENT CONFIRMED"
            if result["confirmedImprovement"]
            else "IMPROVEMENT NOT CONFIRMED"
        )
        print(f"Result: {verdict}", flush=True)
        for scenario, stats in result["statistics"].items():
            low, high = stats["winRateChangeInterval"]
            print(
                f"{scenario}: win={stats['candidate']['gameWinRate']:.2%}, "
                f"change={stats['winRateChange'] * 100:+.2f}pp, "
                f"99% change interval=[{low * 100:+.2f}, {high * 100:+.2f}]pp",
                flush=True,
            )
        print(f"Saved report: {out / 'confirmation.json'}", flush=True)
    except (Exception, KeyboardInterrupt) as error:
        state.update(status="incomplete", error=repr(error))
        raise
    finally:
        local.atomic(out / "status.json", state)


if __name__ == "__main__":
    main()
