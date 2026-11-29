"""Bounded human imitation candidate; never mutates a running learner.

Exports omit history/pile: disconnect those input columns in BOTH the prior and
candidate. This is a separate reduced-observation policy, not full-state tuning.
"""

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import torch

from models import FEATURES, model
from train import atomic, digest

DISABLED = [*range(126, 188), 195]


def disconnect(network):
    with torch.no_grad():
        network[0].weight[:, DISABLED] = 0


def fit(network, examples, anchors, epochs=3):
    if not examples:
        raise ValueError("No eligible human training choices")
    prior = copy.deepcopy(network).eval()
    disconnect(prior)
    disconnect(network)
    optimizer = torch.optim.Adam(network.parameters(), lr=1e-5)
    rng = np.random.default_rng(93017)
    prior_values = prior(anchors).detach()
    updates = 0
    for _ in range(epochs):
        order = rng.permutation(len(examples))
        for start in range(0, len(order), 8):
            losses = []
            for index in order[start : start + 8]:
                rows, choice = examples[index]
                logits = network(rows).reshape(1, -1)
                losses.append(
                    torch.nn.functional.cross_entropy(logits, torch.tensor([choice]))
                )
            indices = rng.integers(len(anchors), size=128)
            preservation = (
                (network(anchors[indices]) - prior_values[indices]).square().mean()
            )
            loss = torch.stack(losses).mean() + 10 * preservation
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            network[0].weight.grad[:, DISABLED] = 0
            torch.nn.utils.clip_grad_norm_(network.parameters(), 1)
            optimizer.step()
            disconnect(network)
            updates += 1
            if not torch.isfinite(loss):
                raise ValueError("Non-finite human loss")
    return prior, updates


def load_examples(data):
    if data.get("schema") != 1 or data.get("disabledColumns") != DISABLED:
        raise ValueError("Unsupported human feature contract")
    if data.get("stats", {}).get("invalid", 0):
        raise ValueError("Resolve incompatible recorded actions before training")
    values = data.get("examples", [])
    if not 1 <= len(values) <= 5000:
        raise ValueError("Expected 1..5000 training-only human choices")
    result = []
    for example in values:
        rows = np.asarray(example["rows"], dtype=np.float32)
        choice = example["choice"]
        if (
            rows.ndim != 2
            or rows.shape[1] != FEATURES
            or not 2 <= len(rows) <= 4096
            or not np.isfinite(rows).all()
            or np.any(rows[:, DISABLED])
            or not isinstance(choice, int)
            or not 0 <= choice < len(rows)
        ):
            raise ValueError("Invalid human choice matrix")
        result.append((torch.from_numpy(rows), choice))
    return result


def run(args):
    torch.set_num_threads(2)
    torch.manual_seed(93017)
    out = Path(args.out).resolve()
    if out.exists():
        raise ValueError("Candidate output already exists; never overwrite a run")
    data = json.loads(Path(args.examples).read_text())
    examples = load_examples(data)
    initial = json.loads(Path(args.initial).read_text())
    for name in ["weights", "anchors"]:
        if digest(initial[name]) != initial[name + "Hash"]:
            raise ValueError("Initial checkpoint hash mismatch")
    saved = torch.load(initial["weights"], map_location="cpu", weights_only=True)
    network = model(False)
    network.load_state_dict(saved["models"]["student"])
    original = copy.deepcopy(network)
    with np.load(initial["anchors"], allow_pickle=False) as archive:
        count = int(archive["anchorSize"])
        anchors = torch.from_numpy(
            np.concatenate(
                [
                    archive["anchorChosen"][:count],
                    archive["anchorOther"][:count],
                ]
            )
        )
    if not len(anchors):
        raise ValueError("Synthetic prior anchors are required")
    prior, updates = fit(network, examples, anchors)
    assert torch.count_nonzero(network[0].weight[:, DISABLED]) == 0
    out.mkdir(mode=0o700, parents=True)
    weights = {}
    for name, net in [
        ("original", original),
        ("visibleBefore", prior),
        ("visibleAfter", network),
    ]:
        path = out / (name + ".pt")
        torch.save(net.state_dict(), path)
        os.chmod(path, 0o600)
        weights[name] = {"path": str(path), "hash": digest(path)}
    with torch.no_grad():
        agreement = {
            name: sum(int(net(rows).argmax()) == choice for rows, choice in examples)
            / len(examples)
            for name, net in [("before", prior), ("after", network)]
        }
        changed = sum(
            float((a - b).square().sum())
            for a, b in zip(network.parameters(), prior.parameters(), strict=True)
        )
    report = {
        "sourceKind": "synthetic-smoke" if args.synthetic_smoke else "human-export",
        "trainingComplete": True,
        "deployed": False,
        "weights": weights,
        "examples": len(examples),
        "matchGroups": len({e["group"] for e in data["examples"]}),
        "rounds": len({e["round"] for e in data["examples"]}),
        "epochs": 3,
        "updates": updates,
        "learningRate": 1e-5,
        "trainingAgreement": agreement,
        "squaredParameterChange": changed,
        "anchorWeight": 10,
        "anchorRows": len(anchors),
        "disabledColumns": DISABLED,
        "inputHash": digest(args.examples),
        "exportHash": data["sourceHash"],
        "initialManifestHash": digest(args.initial),
        "stats": data["stats"],
        "notice": "Training-only human imitation; small correlated sample, no human heldout-strength claim. Reduced-observation candidate, not the original full-feature policy.",
        "sourceHashes": {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [
                Path(__file__),
                Path("research/human/dataset.mjs"),
                Path("src/game.js"),
                Path("research/dmc/policy.mjs"),
                Path("scripts/training-dataset.mjs"),
            ]
        },
    }
    atomic(out / "training-report.json", report)
    print(
        json.dumps(
            {
                k: report[k]
                for k in [
                    "examples",
                    "rounds",
                    "matchGroups",
                    "epochs",
                    "updates",
                    "trainingComplete",
                ]
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--examples", required=True)
    parser.add_argument("--initial", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--synthetic-smoke", action="store_true")
    run(parser.parse_args())
