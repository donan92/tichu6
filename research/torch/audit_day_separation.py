"""Check exact initial-deal separation from explicitly catalogued validation data."""

import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def dataset(root):
    root = root.resolve()
    manifest_path = root / "manifest.json"
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    audit = json.loads((root / "audit.json").read_text())
    if (
        manifest.get("status") != "complete"
        or audit.get("passed") is not True
        or audit.get("manifestSHA256") != digest(raw)
    ):
        raise ValueError("Dataset must have a sealed completed audit")
    deals, games = set(), set()
    for shard in manifest["shards"]:
        path = (root / shard["filename"]).resolve()
        if path.parent != root:
            raise ValueError("Shard escapes dataset directory")
        compressed = path.read_bytes()
        if digest(compressed) != shard["sha256"]:
            raise ValueError("Shard checksum changed")
        records = json.loads(gzip.decompress(compressed))
        if len(records) != shard["count"]:
            raise ValueError("Shard count differs")
        for record in records:
            deal = record["dealSHA256"]
            game = record["game"]
            if (
                not isinstance(deal, str)
                or not re.fullmatch(r"[0-9a-f]{64}", deal)
                or type(game) is not int
                or game < 0
                or game in games
                or deal in deals
            ):
                raise ValueError("Invalid or duplicate initial-deal identity")
            games.add(game)
            deals.add(deal)
    if games != set(range(manifest["games"])):
        raise ValueError("Incomplete dataset population")
    if manifest_path.read_bytes() != raw:
        raise ValueError("Manifest changed during audit")
    return deals, {
        "namespace": manifest["namespace"],
        "games": len(games),
        "manifestSHA256": digest(raw),
    }


def compare(train_root, validation_roots):
    if not validation_roots:
        raise ValueError("Validation catalogue is empty")
    train, train_report = dataset(train_root)
    rows = []
    for root in validation_roots:
        validation, report = dataset(root)
        rows.append({**report, "overlappingInitialDeals": len(train & validation)})
    return {
        "scope": "Exact initial deals against the supplied completed validation datasets; not all later states or unopened final deals",
        "train": train_report,
        "validation": rows,
        "passed": all(
            row["overlappingInitialDeals"] == 0
            and row["namespace"] != train_report["namespace"]
            for row in rows
        ),
        "releaseAuthorized": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    catalogue_bytes = args.catalog.read_bytes()
    catalogue = json.loads(catalogue_bytes)
    report = compare(args.train, [Path(row["path"]) for row in catalogue])
    if args.catalog.read_bytes() != catalogue_bytes:
        raise ValueError("Catalogue changed during audit")
    report["catalogueSHA256"] = digest(catalogue_bytes)
    report["auditorSHA256"] = digest(Path(__file__).read_bytes())
    with args.out.open("x") as output:
        output.write(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    if not report["passed"]:
        raise SystemExit(1)
