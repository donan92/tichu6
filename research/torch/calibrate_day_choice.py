"""Separately registered intervention-threshold screening and replication."""

import argparse
import copy
import os
import time
from pathlib import Path

from day_curriculum_pipeline import digest, execute, read
from day_program import TRAINING_END, Bridge, atomic, summary, verify_runtime
from generate_day_expanded import check_receipt
from replicate_day_development import CORE

THRESHOLDS = (0, 5, 20, 40)
SCENARIOS = {
    "screen": {
        "team": (512, "match", "team", None),
        "mixed": (256, "match", "mixed", None),
        "duo": (256, "match", "duo", None),
        "small": (128, "round", "team", "small"),
        "large": (128, "round", "team", "large"),
    },
    "replicate": {
        "team": (4096, "match", "team", None),
        "mixed": (1024, "match", "mixed", None),
        "duo": (1024, "match", "duo", None),
        "small": (256, "round", "team", "small"),
        "large": (256, "round", "team", "large"),
    },
}


def policies(parent, student, selected=None):
    if parent["threshold"] != 10 or student["threshold"] != 10:
        raise ValueError("Both controls require threshold ten")
    if parent.get("declarations") or student.get("declarations"):
        raise ValueError("Declaration calibration is excluded")
    if parent["parameters"] != student["parameters"]:
        raise ValueError("Chooser parameters differ")
    if selected is not None and (
        type(selected) is not int or selected not in THRESHOLDS
    ):
        raise ValueError("Unregistered threshold")
    values = THRESHOLDS if selected is None else (selected,)
    return [copy.deepcopy(parent), copy.deepcopy(student)] + [
        {**copy.deepcopy(student), "threshold": threshold} for threshold in values
    ]


def inputs(root, runtime):
    expanded, replication = root / "expanded-learning", root / "development-replication"
    check_receipt(expanded, 36296)
    check_receipt(replication, 26361)
    prior = read(expanded / "manifest.json")
    decision_path = root / "development-replication-analysis.json"
    decision = read(decision_path)
    if (
        decision["sourceManifestSHA256"] != digest(replication / "manifest.json")
        or decision["decision"]["selectedExpandedIndex"] != 16
        or decision["decision"]["eligibleChallengers"]
    ):
        raise ValueError("Closed replication did not retain the original parent")
    sources = verify_runtime(runtime)
    for name in CORE:
        if sources[name] == prior["sources"][name]:
            continue
        # The only inference-source edit since the evaluated study is this comment.
        original = (root / "runtime-expanded-learning" / name).read_text()
        updated = (runtime / name).read_text()
        if (
            name != "research/day-program/neural-policy.js"
            or updated
            != original.replace(
                "/** Portable CPU inference for actual-engine evaluation; never imported by production yet. */",
                "/** Portable CPU inference shared by evaluation and bundled application policies. */",
            )
        ):
            raise ValueError(f"Unreviewed inference runtime change: {name}")
    artifacts = dict(prior["artifacts"])
    for directory in (expanded, replication):
        for name in ("manifest.json", "status.json", "exit-receipt.json"):
            path = directory / name
            artifacts[str(path)] = digest(path)
    artifacts[str(decision_path)] = digest(decision_path)
    for path, expected in artifacts.items():
        if digest(Path(path)) != expected:
            raise ValueError("Prior input artifact changed")
    parent, student = prior["models"][16], prior["models"][9]
    if parent["kind"] != "neural" or student["kind"] != "neural":
        raise ValueError("Expected frozen neural controls")
    return parent, student, sources, artifacts


def stage(
    runtime, out, name, models, sources, artifacts, actors, selection_report=None
):
    out.mkdir(parents=False, exist_ok=False)
    deadline = min(
        time.time() + (2700 if name == "screen" else 5400), TRAINING_END - 1800
    )
    state = {
        "status": "running",
        "pid": os.getpid(),
        "completed": [],
        "deadline": deadline,
    }
    manifest = {
        "purpose": "DEVELOPMENT ONLY: separately registered choice calibration",
        "stage": name,
        "namespace": f"day-choice-calibration-{name}-20261130-v1",
        "models": models,
        "scenarios": SCENARIOS[name],
        "sources": sources,
        "artifacts": artifacts,
        "actors": actors,
        "deadline": deadline,
        "selectionReport": str(selection_report) if selection_report else None,
    }
    atomic(out / "manifest.json", manifest)
    atomic(out / "status.json", state)
    bridge = None

    def verify():
        verify_runtime(runtime)
        for path, expected in artifacts.items():
            if digest(Path(path)) != expected:
                raise ValueError("Calibration artifact changed")

    try:
        verify()
        bridge = Bridge(runtime, actors, out, deadline)
        state["actorPid"] = bridge.child.pid
        for scenario, (count, mode, configuration, declaration) in SCENARIOS[
            name
        ].items():
            for index, model in enumerate(models):
                rows = []
                for start in range(0, count, 128):
                    verify()
                    if time.time() >= deadline:
                        raise TimeoutError("Calibration stage deadline")
                    state["current"] = {
                        "scenario": scenario,
                        "model": index,
                        "pairStart": start,
                    }
                    atomic(out / "status.json", state)
                    result = bridge.request(
                        namespace=f"{manifest['namespace']}:{scenario}",
                        models=[model],
                        pairs=128,
                        pairStart=start,
                        mode=mode,
                        scenario=configuration,
                        declaration=declaration,
                        fastHistory=True,
                    )
                    if len(result["models"]) != 1:
                        raise ValueError("Unexpected actor model count")
                    chunk = result["models"][0]
                    if [row["pair"] for row in chunk] != list(
                        range(start, start + 128)
                    ):
                        raise ValueError("Incomplete calibration chunk")
                    atomic(
                        out / f"{scenario}-{index}-{start:04}.json", {"pairs": chunk}
                    )
                    rows.extend(chunk)
                report = summary(rows)
                atomic(
                    out / f"{scenario}-{index}.json",
                    {
                        "model": model,
                        "mode": mode,
                        "report": report,
                        "pairs": rows,
                    },
                )
                state["completed"].append(
                    {"scenario": scenario, "model": index, "mode": mode, **report}
                )
                atomic(out / "status.json", state)
        verify()
        state["status"] = "complete"
    except Exception as error:
        state.update(status="failed", error=repr(error))
        raise
    finally:
        if bridge is not None:
            bridge.close()
        atomic(out / "status.json", state)
    report_path = out / "analysis.json"
    execute(
        [
            "node",
            str(runtime / "research/day-program/choice-calibration-analysis.mjs"),
            str(out),
            str(runtime),
            str(report_path),
        ],
        out / "analysis.log",
        deadline,
    )
    return report_path


def run(runtime, root, out, actors):
    if not 1 <= actors <= 16 or time.time() + 10800 > TRAINING_END:
        raise ValueError("Calibration requires three hours before training cutoff")
    parent, student, sources, artifacts = inputs(root, runtime)
    out.mkdir(parents=False, exist_ok=False)
    report = stage(
        runtime,
        out / "screen",
        "screen",
        policies(parent, student),
        sources,
        artifacts,
        actors,
    )
    selected = read(report)["decision"]["selectedThreshold"]
    if selected is not None:
        artifacts[str(report)] = digest(report)
        for name in ("manifest.json", "status.json"):
            path = out / "screen" / name
            artifacts[str(path)] = digest(path)
        report = stage(
            runtime,
            out / "replicate",
            "replicate",
            policies(parent, student, selected),
            sources,
            artifacts,
            actors,
            report,
        )
    atomic(
        out / "result.json",
        {
            "status": "complete",
            "report": str(report),
            "decision": read(report)["decision"],
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "root", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--actors", type=int, choices=range(1, 17), default=16)
    args = parser.parse_args()
    run(args.runtime.resolve(), args.root.resolve(), args.out.resolve(), args.actors)
