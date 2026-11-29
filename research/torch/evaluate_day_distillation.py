"""Fixed fresh full-match screen and replication for wider-teacher students."""

import argparse
import copy
import time
from pathlib import Path

import numpy as np

from calibrate_day_choice import SCENARIOS
from day_curriculum_pipeline import digest, read
from day_program import TRAINING_END, Bridge, atomic, summary, verify_runtime
from train_day_wide_distillation import (
    ARMS,
    CONTROL_SHA,
    RATES,
    STUDENT_SEEDS,
    schedule,
)


def interval(values, confidence, seed):
    values = np.asarray(values, dtype=np.float64)
    if values.ndim != 2 or values.shape[1] != 2 or not np.isfinite(values).all():
        raise ValueError("Expected finite whole mirrored pairs")
    pair_means = values.mean(1)
    rng = np.random.default_rng(seed)
    samples = np.empty(10000)
    for start in range(0, 10000, 250):
        indices = rng.integers(0, len(values), (250, len(values)))
        samples[start : start + 250] = pair_means[indices].mean(1)
    alpha = (1 - confidence) / 2
    return {
        "mean": float(pair_means.mean()),
        "interval": np.quantile(samples, [alpha, 1 - alpha]).tolist(),
    }


def choose_screen(scenarios):
    eligible = [
        i
        for i in range(1, len(scenarios["team"]))
        if scenarios["team"][i]["margin"]["mean"]
        > scenarios["team"][0]["margin"]["mean"]
        and all(scenarios[name][i]["rate"]["mean"] >= 0.5 for name in ("mixed", "duo"))
    ]
    return (
        min(eligible, key=lambda i: (-scenarios["team"][i]["margin"]["mean"], i))
        if eligible
        else None
    )


def passes(scenarios, reference=0):
    team = scenarios["team"][1]["changes"][reference]
    return (
        team["margin"]["interval"][0] > 0
        and team["rate"]["interval"][0] > 0
        and all(
            scenarios[name][1]["rate"]["mean"] >= 0.5
            and scenarios[name][1]["changes"][reference]["rate"]["interval"][0] >= limit
            for name, limit in (("mixed", -0.03), ("duo", -0.05))
        )
    )


def catalog(root, fit):
    calibration = root / "choice-calibration"
    receipt = read(calibration / "exit-receipt.json")
    if receipt["verifiedSession"] != 19227 or receipt["exitCode"] != 0:
        raise ValueError("Calibration lacks completed exit")
    if digest(calibration / "result.json") != receipt["result.json"]:
        raise ValueError("Calibration result changed")
    if read(calibration / "result.json")["decision"] != {
        "selectedThreshold": 5,
        "promoted": True,
        "releaseAuthorized": False,
    }:
        raise ValueError("Wrong retained finalist")
    for stage in ("screen", "replicate"):
        for name, checksum in receipt["stages"][stage].items():
            if digest(calibration / stage / name) != checksum:
                raise ValueError("Calibration stage changed")
    control = read(calibration / "replicate/manifest.json")["models"][2]
    if digest(Path(control["path"])) != CONTROL_SHA:
        raise ValueError("Retained artifact differs")
    state = read(fit / "status.json")
    verified = read(fit / "exit-receipt.json")
    if verified["exitCode"] != 0 or verified["status.json"] != digest(
        fit / "status.json"
    ):
        raise ValueError("Fit lacks verified successful exit")
    if (
        state["status"] != "complete"
        or state["engineering"]
        or state["schedule"] != read_schedule()
        or state["controlSHA256"] != CONTROL_SHA
        or not state["initialParameterEquality"]
        or len(state["students"]) != 8
    ):
        raise ValueError("Incomplete or wrong fit schedule")
    parity = read(fit / "verification.json")
    if (
        verified["verification.json"] != digest(fit / "verification.json")
        or len(parity["parities"]) != 9
    ):
        raise ValueError("Missing exact portable student verification")
    artifacts = {
        str(calibration / "exit-receipt.json"): digest(
            calibration / "exit-receipt.json"
        )
    }
    models, provenance = [control], [{"arm": "retained"}]
    for rate_index, rate in enumerate(RATES):
        for seed in STUDENT_SEEDS:
            for arm in ARMS:
                name = f"r{rate_index}-{seed}-{arm}"
                path = fit / f"model-{name}.json"
                metadata = read(path)
                expected = {
                    "rateIndex": rate_index,
                    "rate": rate,
                    "seed": seed,
                    "arm": arm,
                    "epochs": 2,
                    "controlSHA256": CONTROL_SHA,
                    "engineering": False,
                    "data": state["data"],
                    "teacher": state["selectedTeacher"],
                }
                if any(metadata.get(k) != v for k, v in expected.items()):
                    raise ValueError("Student artifact identity differs")
                check = next(row for row in parity["parities"] if row["name"] == name)
                if (
                    not check["result"]["passed"]
                    or check["result"]["modelSHA256"] != digest(path)
                    or check["result"]["rows"] != 128
                ):
                    raise ValueError("Student portability failed")
                models.append({**copy.deepcopy(control), "path": str(path)})
                provenance.append(expected)
    for path in [Path(model["path"]) for model in models] + [
        fit / n for n in ("status.json", "exit-receipt.json", "verification.json")
    ]:
        artifacts[str(path)] = digest(path)
    return models, provenance, artifacts


def read_schedule():
    import json

    return json.loads(json.dumps(schedule()))


def analyze(directory):
    manifest, status = (
        read(directory / "manifest.json"),
        read(directory / "status.json"),
    )
    stage, models = manifest["stage"], manifest["models"]
    if status["status"] != "complete" or len(status["completed"]) != len(models) * 5:
        raise ValueError("Incomplete comparison cannot select")
    study = manifest.get("study", "wide-distillation")
    if study not in ("wide-distillation", "policy-iteration"):
        raise ValueError("Unregistered development study")
    seed_offset = 2 if study == "policy-iteration" else 0
    confidence, seed = (
        (0.95, 20261203 + seed_offset)
        if stage == "screen"
        else (0.99, 20261204 + seed_offset)
    )
    scenarios = {}
    for scenario, (count, mode, _, _) in SCENARIOS[stage].items():
        batches = []
        for index, model in enumerate(models):
            cell = read(directory / f"{scenario}-{index}.json")
            rows = cell["pairs"]
            chunks = [
                row
                for start in range(0, count, 128)
                for row in read(directory / f"{scenario}-{index}-{start:04}.json")[
                    "pairs"
                ]
            ]
            if (
                cell["model"] != model
                or rows != chunks
                or [row["pair"] for row in rows] != list(range(count))
            ):
                raise ValueError("Comparison chunks or identity differ")
            if summary(rows) != cell["report"]:
                raise ValueError("Comparison summary differs")
            for row in rows:
                if len(row["results"]) != 2:
                    raise ValueError("Incomplete mirrored pair")
                for side, result in enumerate(row["results"]):
                    margin = result["margin"]
                    if (
                        not np.isfinite(margin)
                        or result["win"]
                        != (1 if margin > 0 else 0 if margin < 0 else 0.5)
                        or result["moves"] <= 0
                        or len(result["traceSHA256"]) != 64
                    ):
                        raise ValueError("Invalid match outcome")
                    if mode == "match" and margin == 0:
                        raise ValueError("Full match cannot tie")
                    if mode == "round":
                        declaration = result["declaration"]
                        if (
                            result["rounds"] != 1
                            or declaration["kind"] != scenario
                            or declaration["seat"] != row["pair"] % 6
                            or declaration["callerOnCandidateTeam"]
                            != (row["pair"] % 2 == side)
                        ):
                            raise ValueError("Wrong forced-call condition")
            batches.append(
                np.array([[r["margin"] for r in row["results"]] for row in rows])
            )
        scenarios[scenario] = []
        for index, values in enumerate(batches):
            changes = []
            for baseline in batches:
                changes.append(
                    {
                        "margin": interval(values - baseline, confidence, seed),
                        "rate": interval(
                            (values > 0).astype(float) - (baseline > 0),
                            confidence,
                            seed,
                        ),
                    }
                )
            scenarios[scenario].append(
                {
                    "index": index,
                    "pairs": count,
                    "unit": mode,
                    "margin": interval(values, confidence, seed),
                    "rate": interval((values > 0).astype(float), confidence, seed),
                    "changes": changes,
                }
            )
    if stage == "screen":
        decision = {"selectedIndex": choose_screen(scenarios), "promoted": False}
    else:
        promoted = passes(scenarios)
        matched = scenarios["team"][1]["changes"][2]
        attribution = manifest["provenance"][1]["arm"] == (
            "preserved" if study == "policy-iteration" else "distilled"
        ) and all(matched[k]["interval"][0] > 0 for k in ("margin", "rate"))
        decision = {
            "selectedIndex": 1 if promoted else None,
            "promoted": promoted,
            (
                "preservationBenefitEstablished"
                if study == "policy-iteration"
                else "distillationBenefitEstablished"
            ): bool(attribution),
        }
    decision["releaseAuthorized"] = False
    result = {
        "purpose": "Separate development study, not final confirmation",
        "study": study,
        "stage": stage,
        "manifestSHA256": digest(directory / "manifest.json"),
        "bootstrap": {"confidence": confidence, "seed": seed, "resamples": 10000},
        "provenance": manifest["provenance"],
        "scenarios": scenarios,
        "decision": decision,
    }
    atomic(directory / "analysis.json", result)
    return result


def stage(
    runtime,
    out,
    name,
    models,
    provenance,
    artifacts,
    sources,
    study="wide-distillation",
):
    if study not in ("wide-distillation", "policy-iteration"):
        raise ValueError("Unregistered development study")
    out.mkdir(exist_ok=False)
    deadline = min(
        time.time() + (2700 if name == "screen" else 5400), TRAINING_END - 1800
    )
    manifest = {
        "stage": name,
        "namespace": f"day-{study}-{name}-20261130-v1",
        "study": study,
        "models": models,
        "provenance": provenance,
        "artifacts": artifacts,
        "sources": sources,
        "scenarios": SCENARIOS[name],
        "actors": 16,
    }
    state = {"status": "running", "completed": [], "deadline": deadline}
    atomic(out / "manifest.json", manifest)
    atomic(out / "status.json", state)
    bridge = None

    def verify():
        verify_runtime(runtime)
        for path, expected in artifacts.items():
            if digest(Path(path)) != expected:
                raise ValueError("Frozen distillation input changed")

    try:
        verify()
        bridge = Bridge(runtime, 16, out, deadline)
        state["actorPid"] = bridge.child.pid
        for scenario, (count, mode, configuration, declaration) in SCENARIOS[
            name
        ].items():
            for index, model in enumerate(models):
                rows = []
                for start in range(0, count, 128):
                    verify()
                    if time.time() >= deadline:
                        raise TimeoutError("Distillation evaluation deadline")
                    state["current"] = {
                        "scenario": scenario,
                        "model": index,
                        "pairStart": start,
                    }
                    atomic(out / "status.json", state)
                    chunk = bridge.request(
                        namespace=f"{manifest['namespace']}:{scenario}",
                        models=[model],
                        pairs=128,
                        pairStart=start,
                        mode=mode,
                        scenario=configuration,
                        declaration=declaration,
                        fastHistory=True,
                    )["models"][0]
                    if [row["pair"] for row in chunk] != list(
                        range(start, start + 128)
                    ):
                        raise ValueError("Incomplete match chunk")
                    atomic(
                        out / f"{scenario}-{index}-{start:04}.json", {"pairs": chunk}
                    )
                    rows.extend(chunk)
                report = summary(rows)
                atomic(
                    out / f"{scenario}-{index}.json",
                    {"model": model, "mode": mode, "report": report, "pairs": rows},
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
    return analyze(out)


def run(runtime, root, fit, out):
    if time.time() + 9900 > TRAINING_END:
        raise ValueError("Insufficient bounded evaluation reserve")
    sources = verify_runtime(runtime)
    models, provenance, artifacts = catalog(root, fit)
    out.mkdir(exist_ok=False)
    result = stage(
        runtime, out / "screen", "screen", models, provenance, artifacts, sources
    )
    selected = result["decision"]["selectedIndex"]
    if selected is not None:
        matched = selected + 1 if selected % 2 else selected - 1
        indices = [0, selected, matched]
        for name in ("manifest.json", "status.json", "analysis.json"):
            path = out / "screen" / name
            artifacts[str(path)] = digest(path)
        result = stage(
            runtime,
            out / "replicate",
            "replicate",
            [models[i] for i in indices],
            [provenance[i] for i in indices],
            artifacts,
            sources,
        )
    atomic(
        out / "result.json",
        {
            "status": "complete",
            "decision": result["decision"],
            "stage": result["stage"],
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "root", "fit", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    run(
        args.runtime.resolve(),
        args.root.resolve(),
        args.fit.resolve(),
        args.out.resolve(),
    )
