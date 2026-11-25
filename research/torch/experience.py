"""Bounded opponent-balanced replay and immutable warm-up ranking examples."""

import numpy as np
import torch

from models import FEATURES, Replay

GROUPS = ("self", "production", "baseline", "calls")


class Reservoir(Replay):
    def __init__(self, capacity):
        super().__init__(capacity)
        self.seen = 0

    def retain(self, rows, targets, rng):
        targets = np.asarray(targets, dtype=np.float32).reshape(-1, 1)
        if len(rows) != len(targets) or not np.isfinite(targets).all():
            raise ValueError("Invalid reservoir data")
        for row, target in zip(rows, targets):
            self.seen += 1
            index = (
                self.seen - 1
                if self.seen <= len(self.rows)
                else int(rng.integers(self.seen))
            )
            if index < len(self.rows):
                self.rows[index], self.targets[index] = row, target
            self.size = min(self.seen, len(self.rows))


def dump_buffer(buffer, prefix):
    return {
        prefix + "rows": buffer.rows[: buffer.size],
        prefix + "targets": buffer.targets[: buffer.size],
        prefix + "size": buffer.size,
        prefix + "cursor": buffer.cursor,
        prefix + "seen": getattr(buffer, "seen", 0),
    }


def load_buffer(buffer, data, prefix):
    size, cursor = int(data[prefix + "size"]), int(data[prefix + "cursor"])
    if not 0 <= size <= len(buffer.rows) or not 0 <= cursor < len(buffer.rows):
        raise ValueError("Invalid buffer checkpoint")
    rows, targets = data[prefix + "rows"], data[prefix + "targets"]
    if rows.shape != (size, FEATURES) or targets.shape != (size, 1):
        raise ValueError("Invalid checkpoint shape")
    if not np.isfinite(rows).all() or not np.isfinite(targets).all():
        raise ValueError("Invalid checkpoint values")
    buffer.rows[:size], buffer.targets[:size] = rows, targets
    buffer.size, buffer.cursor = size, cursor
    if isinstance(buffer, Reservoir):
        buffer.seen = int(data[prefix + "seen"])
        if buffer.seen < size:
            raise ValueError("Invalid reservoir count")


class DiverseReplay:
    """Equal opponent quotas; half recent, half uniform historical reservoir."""

    def __init__(self, capacity=1048576):
        if capacity < 512 or capacity % 8:
            raise ValueError("Replay capacity must be a multiple of eight >=512")
        self.capacity = capacity
        self.buckets = {
            group: (Replay(capacity // 8), Reservoir(capacity // 8)) for group in GROUPS
        }
        self.sampled = dict.fromkeys(GROUPS, 0)

    @property
    def size(self):
        return sum(b.size for pair in self.buckets.values() for b in pair)

    def add(self, rows, targets, group, rng):
        if group not in self.buckets:
            raise ValueError("Unknown opponent group")
        if not np.isfinite(rows).all():
            raise ValueError("Invalid features")
        recent, historical = self.buckets[group]
        recent.add(rows, targets)
        historical.retain(rows, targets, rng)

    def sample(self, rng, count):
        available = [g for g, (b, _) in self.buckets.items() if b.size]
        if not available:
            raise ValueError("Replay is empty")
        # Randomize which group receives an odd remainder, without weighting by size.
        available = list(rng.permutation(available))
        rows, targets = [], []
        for i, group in enumerate(available):
            n = count // len(available) + int(i < count % len(available))
            self.sampled[group] += n
            for b, k in zip(self.buckets[group], (n // 2, n - n // 2)):
                x, y = b.sample(rng, k)
                rows.append(x)
                targets.append(y)
        x, y = np.concatenate(rows), np.concatenate(targets)
        order = rng.permutation(count)
        return x[order], y[order]

    def pack(self):
        data = {}
        for group, pair in self.buckets.items():
            for i, buffer in enumerate(pair):
                data.update(dump_buffer(buffer, f"{group}_{i}_"))
        return data

    def restore(self, data):
        for group, pair in self.buckets.items():
            for i, buffer in enumerate(pair):
                load_buffer(buffer, data, f"{group}_{i}_")

    def coverage(self):
        return {
            g: {
                "recent": b.size,
                "history": h.size,
                "seen": h.seen,
                "sampled": self.sampled[g],
            }
            for g, (b, h) in self.buckets.items()
        }


class Anchors:
    """Chosen/alternative pairs from training warm-up only; never RL rewards."""

    def __init__(self, capacity=32768):
        self.chosen = np.empty((capacity, FEATURES), dtype=np.float32)
        self.other = np.empty_like(self.chosen)
        self.size = self.seen = 0
        self.frozen = False

    def add(self, rows, targets, rng):
        if self.frozen:
            raise ValueError("Initial strategy examples are frozen")
        if len(rows) % 2 or not np.isfinite(rows).all():
            raise ValueError("Invalid anchor pairs")
        if list(targets) != [0.1, -0.1] * (len(rows) // 2):
            raise ValueError("Anchor labels must be warm-up ranking pairs")
        for chosen, other in zip(rows[::2], rows[1::2]):
            self.seen += 1
            index = (
                self.seen - 1
                if self.seen <= len(self.chosen)
                else int(rng.integers(self.seen))
            )
            if index < len(self.chosen):
                self.chosen[index], self.other[index] = chosen, other
            self.size = min(self.seen, len(self.chosen))

    def sample(self, rng, count):
        if not self.size:
            raise ValueError("No initial strategy examples")
        indices = rng.integers(self.size, size=count)
        return self.chosen[indices], self.other[indices]

    def pack(self):
        return {
            "anchorChosen": self.chosen[: self.size],
            "anchorOther": self.other[: self.size],
            "anchorSize": self.size,
            "anchorSeen": self.seen,
            "anchorFrozen": self.frozen,
        }

    def restore(self, data):
        size = int(data["anchorSize"])
        if not 0 <= size <= len(self.chosen):
            raise ValueError("Invalid anchor checkpoint")
        for key, dest in [("anchorChosen", self.chosen), ("anchorOther", self.other)]:
            a = data[key]
            if a.shape != (size, FEATURES) or not np.isfinite(a).all():
                raise ValueError("Invalid anchor values")
            dest[:size] = a
        self.size, self.seen = size, int(data["anchorSeen"])
        self.frozen = bool(data["anchorFrozen"])
        if self.seen < size:
            raise ValueError("Invalid anchor count")


def ranking_loss(network, chosen, other):
    # Q-offset invariant: preserve action ordering, not obsolete value targets.
    return torch.relu(0.1 - network(chosen) + network(other)).mean()
