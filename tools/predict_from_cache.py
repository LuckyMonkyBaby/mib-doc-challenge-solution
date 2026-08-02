#!/usr/bin/env python3
"""Produce predictions from cached extraction without reading PDFs.

The cached path reuses the production reference-date and finalization functions
to keep scoring behavior consistent with the container.

Usage:
    PYTHONPATH=. python tools/predict_from_cache.py \\
        --cache scratch/cache_train.pkl --out /tmp/mib-train/cached.jsonl
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from mib.cli import (_enforce_output_schema, corpus_median_date,
                     corpus_reference_date, fallback_prediction)
from mib.lexicon import Lexicon
from mib.policy import (Calibration, apply_reference_date, corpus_revoked_sponsors,
                        corpus_years, decision_path)
from mib.pipeline import finalize, resolve_printed_date
from mib.schema import write_rows_jsonl
from tools.build_cache import load_cache


def build_rows(cache: dict, calibration: Calibration, lexicon: Lexicon,
               adjudicator=None,
               model_paths: set[str] | None = None,
               context_cache: dict | None = None,
               case_ids: set[str] | None = None,
               confidence_calibrator=None) -> list[dict]:
    rows = cache["rows"]
    if case_ids is not None:
        rows = [row for row in rows if row["case_id"] in case_ids]
    # Corpus facts must come from the corpus, not whichever slice is scored.
    # Revoked-sponsor frequency deliberately turns off on small corpora, so a
    # 200-case replay otherwise behaves unlike those records in production.
    context_rows = (context_cache or cache)["rows"]
    context_records = [r["record"] for r in context_rows if not r["failed"]]
    reference = corpus_reference_date(context_records)
    revoked = corpus_revoked_sponsors(context_records)
    median_date = corpus_median_date(context_records)
    years = corpus_years(context_records)

    out: list[dict] = []
    for row in rows:
        if row["failed"]:
            out.append(fallback_prediction(
                row["case_id"], lexicon, calibration, row.get("reason", "?")).to_row())
            continue
        record = apply_reference_date(row["record"], reference, revoked)
        resolve_printed_date(row["printed"], record, median_date, years)
        routed_adjudicator = adjudicator
        if model_paths is not None and decision_path(record) not in model_paths:
            routed_adjudicator = None
        prediction = finalize(row["printed"], record, row["note"], calibration,
                              adjudicator=routed_adjudicator,
                              features=row.get("features"))
        prediction_row = prediction.to_row()
        if confidence_calibrator is not None:
            prediction_row["confidence"] = confidence_calibrator.calibrate(
                prediction_row, row.get("features"))
        out.append(prediction_row)

    _enforce_output_schema(out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", required=True, type=Path)
    ap.add_argument(
        "--context-cache", type=Path,
        help="Optional full-corpus cache used only for reference date, year, "
             "median-date, and revoked-sponsor context.",
    )
    ap.add_argument(
        "--case-ids-csv", type=Path,
        help="Optional CSV with a case_id column. Emit only those cases while "
             "still deriving corpus context from the complete cache.",
    )
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--calibration", type=Path, default=None)
    ap.add_argument("--model", type=Path, default=None,
                    help="Optional trained adjudicator (.joblib).")
    ap.add_argument("--confidence", type=Path, default=None,
                    help="Optional confidence-only calibrator (.joblib).")
    ap.add_argument(
        "--model-paths",
        help="Comma-separated deterministic decision paths allowed to reach "
             "the model. Omit to preserve the shipped all-path behavior.",
    )
    args = ap.parse_args()

    cache = load_cache(args.cache)
    context_cache = load_cache(args.context_cache) if args.context_cache else None
    calibration = Calibration(args.calibration) if args.calibration else Calibration()
    lexicon = Lexicon()

    adjudicator = None
    if args.model:
        from mib.model import Adjudicator
        adjudicator = Adjudicator.load(args.model)
    confidence_calibrator = None
    if args.confidence:
        from mib.confidence import ConfidenceCalibrator
        confidence_calibrator = ConfidenceCalibrator.load(args.confidence)

    model_paths = None
    if args.model_paths is not None:
        model_paths = {path.strip() for path in args.model_paths.split(",")
                       if path.strip()}
    case_ids = None
    if args.case_ids_csv:
        with open(args.case_ids_csv, newline="") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames or "case_id" not in reader.fieldnames:
                raise SystemExit(f"{args.case_ids_csv} has no case_id column")
            case_ids = {row["case_id"].strip() for row in reader
                        if row.get("case_id", "").strip()}
    rows = build_rows(cache, calibration, lexicon, adjudicator, model_paths,
                      context_cache, case_ids,
                      confidence_calibrator=confidence_calibrator)
    write_rows_jsonl(args.out, rows)
    print(f"Wrote {len(rows)} predictions to {args.out}")


if __name__ == "__main__":
    main()
