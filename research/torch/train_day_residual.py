"""Fresh public-input omitted-action residual learner; no diagnostic data reuse."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from train_day_choice import FEATURES, audit_observation, run

SEEDS = (202611299, 202611300)
SNAPSHOTS = (1, 2, 4, 8)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load_residual(root):
    raw = (root / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    audit = json.loads((root / "audit.json").read_text())
    config = manifest["config"]
    sizes = config["scenarioPairs"]
    if (
        manifest["status"] != "complete"
        or not audit["passed"]
        or audit["manifestSHA256"] != digest(raw)
        or config.get("purpose") not in ("training", "validation")
        or not config.get("variedContext")
        or set(sizes) != {"natural", "small", "large"}
        or manifest["completedPairs"] != sum(sizes.values())
    ):
        raise ValueError("Unsealed or diagnostic residual data")
    n = manifest["samples"]
    x = np.zeros((n, 4, FEATURES), dtype=np.float32)
    y = np.zeros((n, 4), dtype=np.float32)
    mask = np.zeros((n, 4), dtype=bool)
    group = np.zeros(n, dtype=np.int64)
    deals, keys, categories = set(), set(), {}
    cursor = 0
    for shard in manifest["shards"]:
        raw = (root / shard["filename"]).read_bytes()
        if digest(raw) != shard["sha256"]:
            raise ValueError("Residual shard changed")
        scenario = shard["scenario"]
        for pair in json.loads(gzip.decompress(raw)):
            key = (scenario, pair["pair"])
            if key in keys or pair["dealSHA256"] in deals:
                raise ValueError("Duplicate residual game group")
            keys.add(key)
            deals.add(pair["dealSHA256"])
            for sample in pair["samples"]:
                branches = sample["branches"]
                if not 2 <= len(branches) <= 3 or branches[0]["label"] != "reference":
                    raise ValueError("Invalid residual alternatives")
                rows = [b["features"] for b in branches]
                if "state" in sample:
                    audit_observation(
                        {
                            "state": sample["state"],
                            "seat": sample["seat"],
                            "rows": rows,
                            "actions": [b["action"] for b in branches],
                        }
                    )
                x[cursor, : len(branches)] = rows
                y[cursor, : len(branches)] = [b["margin"] / 400 for b in branches]
                mask[cursor, : len(branches)] = True
                group[cursor] = len(keys) - 1
                category = f"{scenario}:{sample['category']}"
                categories[category] = categories.get(category, 0) + 1
                cursor += 1
    expected = {(name, pair) for name, count in sizes.items() for pair in range(count)}
    if (
        cursor != n
        or keys != expected
        or not np.isfinite(x).all()
        or not np.isfinite(y).all()
    ):
        raise ValueError("Incomplete or nonfinite residual data")
    return {
        "x": x,
        "y": y,
        "mask": mask,
        "group": group,
        "deals": deals,
        "manifest": {
            "modelSHA256": digest(
                (config["modelSHA256"] + config["referenceSHA256"]).encode()
            ),
            "namespace": config["namespace"],
            "purpose": config["purpose"],
        },
        "sha256": audit["manifestSHA256"],
        "categories": categories,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--deadline", type=float, required=True)
    args = parser.parse_args()
    for path, expected in ((args.train, "training"), (args.validation, "validation")):
        if (
            json.loads((path / "manifest.json").read_text())["config"]["purpose"]
            != expected
        ):
            raise ValueError("Training/validation roles reversed")
    run(
        args.train,
        args.validation,
        args.out,
        args.deadline,
        seeds=SEEDS,
        epochs=8,
        snapshots=SNAPSHOTS,
        loader=load_residual,
    )
