import gzip
import hashlib
import json

import pytest

from train_day_residual import load_residual


def fixture(root, purpose="training", duplicate=False):
    shards = []
    for index, scenario in enumerate(("natural", "small", "large")):
        rows = [
            {
                "pair": pair,
                "dealSHA256": str(0 if duplicate else index * 2 + pair).zfill(64),
                "samples": [
                    {
                        "category": "pass-instead",
                        "branches": [
                            {"label": "reference", "features": [0] * 401, "margin": 40},
                            {
                                "label": "only-alternative",
                                "features": [1] * 401,
                                "margin": -40,
                            },
                        ],
                    }
                ],
            }
            for pair in range(2)
        ]
        raw = gzip.compress(json.dumps(rows).encode())
        name = f"{scenario}.json.gz"
        (root / name).write_bytes(raw)
        shards.append(
            {
                "filename": name,
                "scenario": scenario,
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    manifest = {
        "status": "complete",
        "samples": 6,
        "completedPairs": 6,
        "config": {
            "scenarioPairs": {k: 2 for k in ("natural", "small", "large")},
            "purpose": purpose,
            "variedContext": True,
            "namespace": "unit-residual-train",
            "modelSHA256": "a" * 64,
            "referenceSHA256": "b" * 64,
        },
        "shards": shards,
    }
    raw = json.dumps(manifest).encode()
    (root / "manifest.json").write_bytes(raw)
    (root / "audit.json").write_text(
        json.dumps({"passed": True, "manifestSHA256": hashlib.sha256(raw).hexdigest()})
    )


def test_residual_loader_keeps_mirrored_groups_and_masks_padding(tmp_path):
    fixture(tmp_path)
    data = load_residual(tmp_path)
    assert data["x"].shape == (6, 4, 401)
    assert data["mask"].sum() == 12
    assert len(data["deals"]) == 6
    assert data["group"].tolist() == list(range(6))
    assert data["y"][0].tolist() == pytest.approx([0.1, -0.1, 0, 0])


def test_residual_loader_refuses_diagnostic_reuse_or_changed_artifacts(tmp_path):
    fixture(tmp_path, purpose="diagnostic")
    with pytest.raises(ValueError, match="diagnostic"):
        load_residual(tmp_path)
    fixture(tmp_path)
    (tmp_path / "natural.json.gz").write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        load_residual(tmp_path)


def test_residual_loader_rejects_duplicate_deals(tmp_path):
    fixture(tmp_path, duplicate=True)
    with pytest.raises(ValueError, match="Duplicate"):
        load_residual(tmp_path)
