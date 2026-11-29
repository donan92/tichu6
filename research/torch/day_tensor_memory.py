"""Bounded tensor preparation for the registered expanded outcome learner."""

import hashlib
import json
import re
import subprocess

import numpy as np

GIB = 2**30
FEATURES = 401


def system_memory():
    def output(command):
        return subprocess.check_output(command, text=True, timeout=10)

    total = int(output(["/usr/sbin/sysctl", "-n", "hw.memsize"]).strip())
    pressure = output(["/usr/bin/memory_pressure", "-Q"])
    match = re.search(r"System-wide memory free percentage:\s*(\d+)%", pressure)
    swap = output(["/usr/sbin/sysctl", "-n", "vm.swapusage"])
    used = re.search(r"used\s*=\s*([\d.]+)([MGT])", swap)
    if not match or not used or not 0 <= int(match[1]) <= 100:
        raise ValueError("Unable to establish system memory headroom")
    return {
        "totalBytes": total,
        "availableBytes": total * int(match[1]) // 100,
        "freePercent": int(match[1]),
        "swapBytes": int(float(used[1]) * 1024 ** {"M": 2, "G": 3, "T": 4}[used[2]]),
    }


def tensor_budget(roots, memory):
    samples = []
    for root in roots:
        raw = (root / "manifest.json").read_bytes()
        manifest = json.loads(raw)
        audit = json.loads((root / "audit.json").read_text())
        count = manifest.get("samples")
        if (
            manifest.get("status") != "complete"
            or manifest.get("featureCount") != FEATURES
            or manifest.get("featureVersion") != "day-choice-public-v1"
            or type(count) is not int
            or count <= 0
            or not audit.get("passed")
            or audit.get("manifestSHA256") != hashlib.sha256(raw).hexdigest()
        ):
            raise ValueError("Unsealed tensor allocation input")
        samples.append(count)
    if len(samples) != 2:
        raise ValueError("Exactly TRAIN and validation arrays required")
    # Four padded candidates: features, outcomes, bool mask, teacher predictions;
    # int64 game index. Fixed overhead also budgets decoded shards/deal sets.
    tensors = sum(samples) * (4 * (FEATURES * 4 + 4 + 1 + 4) + 8)
    peak = 2 * tensors + 4 * GIB
    if peak > 40 * GIB or peak + 8 * GIB > memory["availableBytes"]:
        raise MemoryError("Expanded arrays exceed memory/headroom budget")
    return {
        "samples": samples,
        "tensorBytes": tensors,
        "estimatedPeakBytes": peak,
        "cacheLimitBytes": 16 * GIB,
        "initialMemory": memory,
    }


def normalize_in_place(values, mean, scale, chunk=8192):
    if (
        values.dtype != np.float32
        or values.ndim != 3
        or values.shape[1:] != (4, FEATURES)
        or not values.flags.c_contiguous
        or not values.flags.writeable
        or mean.shape != (FEATURES,)
        or scale.shape != (FEATURES,)
        or mean.dtype != np.float32
        or scale.dtype != np.float32
        or not np.isfinite(mean).all()
        or not np.isfinite(scale).all()
        or np.any(scale < 0.05 - 1e-8)
        or type(chunk) is not int
        or chunk < 1
    ):
        raise ValueError("Invalid bounded normalization input")
    for start in range(0, len(values), chunk):
        block = values[start : start + chunk]
        if not np.isfinite(block).all():
            raise ValueError("Nonfinite unnormalized feature")
        np.subtract(block, mean, out=block)
        np.divide(block, scale, out=block)
        if not np.isfinite(block).all():
            raise ValueError("Nonfinite normalized feature")
    return values


def check_live_memory(initial, current):
    if (
        current["availableBytes"] < 8 * GIB
        or current["swapBytes"] > initial["swapBytes"]
    ):
        raise MemoryError("Lost memory headroom or increasing swap")
