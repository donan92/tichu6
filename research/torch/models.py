"""Learned action values; the shared JavaScript engine still decides legality."""

import base64
import itertools
import json
from pathlib import Path

import numpy as np
import torch

FEATURES = 221


def model(large: bool):
    sizes = [FEATURES, 2048, 2048, 1024, 1] if large else [FEATURES, 128, 128, 64, 1]
    layers = []
    for index, (left, right) in enumerate(itertools.pairwise(sizes)):
        layers.append(torch.nn.Linear(left, right))
        if index < len(sizes) - 2:
            layers.append(torch.nn.Tanh())
    return torch.nn.Sequential(*layers)


def decode_rows(encoded, maximum=4096):
    raw = base64.b64decode(encoded, validate=True)
    if not raw or len(raw) % (FEATURES * 4) or len(raw) > maximum * FEATURES * 4:
        raise ValueError("Invalid feature payload")
    rows = np.frombuffer(raw, dtype="<f4").reshape(-1, FEATURES).copy()
    if not np.isfinite(rows).all():
        raise ValueError("Non-finite features")
    return rows


def export_student(student, template, destination):
    """Export the small network to the existing TF.js artifact contract."""
    artifact = json.loads(Path(template).read_text())
    arrays = []
    for layer in student:
        if isinstance(layer, torch.nn.Linear):
            arrays.extend(
                [
                    layer.weight.detach().cpu().numpy().T,
                    layer.bias.detach().cpu().numpy(),
                ]
            )
    specs = artifact["weightSpecs"]
    if len(arrays) != len(specs) or any(
        list(a.shape) != s["shape"] for a, s in zip(arrays, specs)
    ):
        raise ValueError("Student/template architecture mismatch")
    artifact["weightData"] = base64.b64encode(
        b"".join(np.asarray(a, dtype="<f4").tobytes() for a in arrays)
    ).decode()
    path = Path(destination)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(artifact))
    temp.replace(path)


class Replay:
    def __init__(self, capacity=65536):
        self.rows = np.empty((capacity, FEATURES), dtype=np.float32)
        self.targets = np.empty((capacity, 1), dtype=np.float32)
        self.size = 0
        self.cursor = 0

    def add(self, rows, targets):
        targets = np.asarray(targets, dtype=np.float32).reshape(-1, 1)
        if len(rows) != len(targets) or not np.isfinite(targets).all():
            raise ValueError("Invalid rewards")
        if len(rows) > len(self.rows):
            raise ValueError("Oversized replay append")
        indices = (np.arange(len(rows)) + self.cursor) % len(self.rows)
        self.rows[indices] = rows
        self.targets[indices] = targets
        self.cursor = (self.cursor + len(rows)) % len(self.rows)
        self.size = min(len(self.rows), self.size + len(rows))

    def sample(self, rng, count):
        if not self.size:
            raise ValueError("Replay is empty")
        indices = rng.integers(self.size, size=count)
        return self.rows[indices], self.targets[indices]
