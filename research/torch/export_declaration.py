"""Export the already-selected Small declaration ensemble; never fit or select.

The private checkpoints and original encoder are read only, hash pinned, and
loaded without pickle globals. Fixtures are new synthetic hands, not study rows.
"""

import argparse
import hashlib
import importlib.util
import json
import random
import sys
from pathlib import Path

import torch

SOURCE_SHA = "b118221c4ec042cd81b3dec0e922a84690cc89a7cd8ddf3f2b30a6ec0c71327e"
NORMALIZATION_SHA = "2187a8fb92ea0e2fa4cb6161da5660531df29ff221eeb063a3ea352c93afbf32"
CHECKPOINTS = {
    "structured-seed-20261202-epoch-32.pt": "741b6f092c9da1f00009bb474cf2e1fadfa98ae10fe395bbfaca59d3d554f8a6",
    "structured-seed-20261203-epoch-32.pt": "ecb96a6dca6363fc4baf94ddc09c71e9a92a829181452e70cba46f75dedcd238",
}


def verified(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Artifact hash mismatch: {path.name}")
    return data


def export(source, output):
    import io

    verified(source / "learner.py", SOURCE_SHA)
    spec = importlib.util.spec_from_file_location(
        "frozen_encoder", source / "learner.py"
    )
    reference = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = reference
    spec.loader.exec_module(reference)
    fit = source / "full" / "fit"
    normalization = json.loads(verified(fit / "normalization.json", NORMALIZATION_SHA))
    normalization = normalization["methods"]["structured"]
    networks, models = [], []
    for name, digest in CHECKPOINTS.items():
        checkpoint = torch.load(
            io.BytesIO(verified(fit / name, digest)),
            map_location="cpu",
            weights_only=True,
        )
        state = checkpoint["model"]
        model = torch.nn.Sequential(
            torch.nn.Linear(182, 32),
            torch.nn.ReLU(),
            torch.nn.Linear(32, 16),
            torch.nn.ReLU(),
            torch.nn.Linear(16, 1),
        ).double()
        model.load_state_dict(state, strict=True)
        model.eval()
        layers = []
        for index in (0, 2, 4):
            layers.append(
                {
                    "weight": state[f"{index}.weight"].tolist(),
                    "bias": state[f"{index}.bias"].tolist(),
                }
            )
        models.append(model)
        networks.append(layers)
    artifact = {
        "schema": 1,
        "kind": "pre-exchange-small-tichu",
        "sourceSHA256": SOURCE_SHA,
        "checkpointSHA256": CHECKPOINTS,
        "normalizationSHA256": NORMALIZATION_SHA,
        "targetScale": 100,
        "mean": normalization["mean"],
        "std": normalization["std"],
        "networks": networks,
    }
    rng = random.Random("six-t-portability-fixtures-2026-11-29")
    fixtures = []
    for index in range(96):
        cards = rng.sample(reference.IDS, 18)
        observation = {
            "ownIds": sorted(cards),
            "firstTenIds": sorted(cards[:10]),
            "focalSeat": index % 6,
        }
        raw = reference.observation_features(observation)
        features = reference.model_features(raw[None, :], "structured")[0]
        inputs = torch.tensor(features, dtype=torch.float64)
        inputs = (
            inputs - torch.tensor(artifact["mean"], dtype=torch.float64)
        ) / torch.tensor(
            artifact["std"],
            dtype=torch.float64,
        )
        with torch.inference_mode():
            prediction = sum(model(inputs).item() * 100 for model in models) / 2
        fixtures.append(
            {
                "observation": observation,
                "features": features.tolist(),
                "prediction": prediction,
            }
        )
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (("model.json", artifact), ("parity.json", fixtures)):
        # Refuse accidental overwrite of a frozen export.
        with (output / name).open("x") as stream:
            json.dump(value, stream, allow_nan=False, separators=(",", ":"))
            stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    export(args.source, args.output)
