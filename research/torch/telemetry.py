"""Bounded cumulative timings, scoped by phase. No card or identity logging."""

import math
from contextlib import contextmanager
from time import perf_counter


class Timings:
    def __init__(self):
        self.values = {}

    def add(self, key, seconds, count=1):
        if not math.isfinite(seconds) or seconds < 0 or count < 1:
            raise ValueError("Invalid timing")
        v = self.values.setdefault(key, {"seconds": 0.0, "count": 0, "maxSeconds": 0.0})
        v["seconds"] += seconds
        v["count"] += count
        v["maxSeconds"] = max(v["maxSeconds"], seconds)

    @contextmanager
    def measure(self, key):
        start = perf_counter()
        try:
            yield
        finally:
            self.add(key, perf_counter() - start)

    def report(self):
        return {
            k: {**v, "meanMs": v["seconds"] * 1000 / v["count"]}
            for k, v in self.values.items()
        }
