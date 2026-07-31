#!/usr/bin/env python3
"""Turn the official evaluator's per-case JSONL into an error census.

Usage:
    PYTHONPATH=. python tools/summarize_case_scores.py \
        scratch/baseline-case-scores.jsonl
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def load_rows(path: Path) -> list[dict]:
    with path.open() as source:
        return [json.loads(line) for line in source if line.strip()]


def summarize(rows: list[dict]) -> dict:
    field_misses: Counter[str] = Counter()
    field_points_lost: Counter[str] = Counter()
    classification_reasons: Counter[str] = Counter()
    confusion: Counter[str] = Counter()
    catastrophic: list[str] = []
    high_confidence_errors: list[dict] = []

    for row in rows:
        classification_reasons[row["classification_reason"]] += 1
        confusion[
            f'{row["truth_adjudication"]}->{row["pred_adjudication"]}'
        ] += 1
        if row.get("catastrophic_false_approval"):
            catastrophic.append(row["case_id"])
        for field, result in row.get("field_results", {}).items():
            if result.get("status") == "missed":
                field_misses[field] += 1
                field_points_lost[field] += result.get("max_points", 0)
        if (row.get("present") and row["truth_adjudication"]
                != row["pred_adjudication"]):
            high_confidence_errors.append({
                "case_id": row["case_id"],
                "truth": row["truth_adjudication"],
                "predicted": row["pred_adjudication"],
                "confidence": row.get("confidence"),
                "reason": row["classification_reason"],
            })

    high_confidence_errors.sort(
        key=lambda item: float(item["confidence"] or 0.0), reverse=True)
    return {
        "cases": len(rows),
        "field_misses": dict(field_misses.most_common()),
        "field_points_lost": dict(field_points_lost.most_common()),
        "classification_reasons": dict(classification_reasons.most_common()),
        "confusion": dict(confusion.most_common()),
        "catastrophic_false_approvals": catastrophic,
        "high_confidence_errors": high_confidence_errors,
    }


def print_report(report: dict, limit: int) -> None:
    print(f'Cases: {report["cases"]}')
    print("\nField misses (count / raw points lost):")
    for field, count in report["field_misses"].items():
        lost = report["field_points_lost"][field]
        print(f"  {field:22} {count:4} / {lost:5g}")

    print("\nClassification reasons:")
    for reason, count in report["classification_reasons"].items():
        print(f"  {reason:32} {count:4}")

    print("\nConfusion:")
    for pair, count in report["confusion"].items():
        print(f"  {pair:32} {count:4}")

    cfas = report["catastrophic_false_approvals"]
    print(f"\nCatastrophic false approvals ({len(cfas)}):")
    print("  " + (", ".join(cfas) if cfas else "none"))

    print(f"\nHighest-confidence errors (top {limit}):")
    for error in report["high_confidence_errors"][:limit]:
        print(
            f'  {error["case_id"]}  {error["truth"]:12} -> '
            f'{error["predicted"]:12}  conf={error["confidence"]:.4f}  '
            f'{error["reason"]}'
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_scores", type=Path)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args()

    report = summarize(load_rows(args.case_scores))
    print_report(report, args.limit)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
