import gzip
import json

import pytest

from audit_day_separation import compare, dataset, digest


def write_dataset(root, namespace, deals):
    root.mkdir()
    records = [{"game": i, "dealSHA256": deal} for i, deal in enumerate(deals)]
    compressed = gzip.compress(json.dumps(records).encode())
    (root / "shard.gz").write_bytes(compressed)
    manifest = {
        "status": "complete",
        "namespace": namespace,
        "games": len(deals),
        "shards": [
            {"filename": "shard.gz", "sha256": digest(compressed), "count": len(deals)}
        ],
    }
    raw = json.dumps(manifest).encode()
    (root / "manifest.json").write_bytes(raw)
    (root / "audit.json").write_text(
        json.dumps({"passed": True, "manifestSHA256": digest(raw)})
    )
    return root


def test_cross_experiment_validation_overlap_is_rejected(tmp_path):
    train = write_dataset(tmp_path / "train", "fresh-TRAIN", ["a" * 64, "b" * 64])
    current = write_dataset(tmp_path / "current", "fresh-validation", ["c" * 64])
    old = write_dataset(tmp_path / "old", "old-validation", ["a" * 64])
    assert compare(train, [current])["passed"]
    report = compare(train, [current, old])
    assert not report["passed"]
    assert report["validation"][1]["overlappingInitialDeals"] == 1


def test_same_namespace_and_empty_catalogue_fail_closed(tmp_path):
    train = write_dataset(tmp_path / "train", "same", ["a" * 64])
    validation = write_dataset(tmp_path / "validation", "same", ["b" * 64])
    assert not compare(train, [validation])["passed"]
    with pytest.raises(ValueError, match="empty"):
        compare(train, [])


def test_changed_shard_and_unsealed_manifest_fail(tmp_path):
    root = write_dataset(tmp_path / "data", "validation", ["a" * 64])
    (root / "shard.gz").write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        dataset(root)
    (root / "manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="sealed"):
        dataset(root)


def test_duplicate_deal_is_not_hidden_by_set_deduplication(tmp_path):
    root = write_dataset(tmp_path / "data", "validation", ["a" * 64, "a" * 64])
    with pytest.raises(ValueError, match="duplicate"):
        dataset(root)
