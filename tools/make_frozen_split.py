#!/usr/bin/env python3
"""Create deterministic, adjudication-stratified development/holdout labels.

The holdout is a one-time final gate for locally developed changes. The
upstream model was fitted on all public labels, so this split estimates the
*delta* between extraction/policy variants; it is not an unbiased estimate of
the inherited model's absolute private-test score.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def split_rows(rows: list[dict], fraction: float, seed: str) -> tuple[list[dict], list[dict]]:
    if not 0.0 < fraction < 1.0:
        raise ValueError("holdout fraction must be between zero and one")
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        groups[row["adjudication"].strip().upper()].append(row)

    development: list[dict] = []
    holdout: list[dict] = []
    for group in groups.values():
        ordered = sorted(
            group,
            key=lambda row: hashlib.sha256(
                f'{seed}:{row["case_id"]}'.encode()
            ).digest(),
        )
        count = max(1, round(len(ordered) * fraction))
        holdout.extend(ordered[:count])
        development.extend(ordered[count:])
    return (
        sorted(development, key=lambda row: (
            row["case_id"], row["adjudication"])),
        sorted(holdout, key=lambda row: (
            row["case_id"], row["adjudication"])),
    )


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--holdout-fraction", type=float, default=0.2)
    parser.add_argument("--seed", default="ablo-mib-v1")
    args = parser.parse_args()

    with args.labels.open(newline="") as source:
        reader = csv.DictReader(source)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    development, holdout = split_rows(rows, args.holdout_fraction, args.seed)

    write_csv(args.out_dir / "development_labels.csv", development, fieldnames)
    write_csv(args.out_dir / "holdout_labels.csv", holdout, fieldnames)
    manifest = {
        "source": str(args.labels),
        "seed": args.seed,
        "holdout_fraction": args.holdout_fraction,
        "development_count": len(development),
        "holdout_count": len(holdout),
        "development_classes": Counter(
            row["adjudication"] for row in development),
        "holdout_classes": Counter(row["adjudication"] for row in holdout),
    }
    (args.out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
