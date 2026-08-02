#!/usr/bin/env python3
"""Fit an identity-free confidence-only model with an out-of-fold gate."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from mib.confidence import ConfidenceCalibrator, confidence_features
from tools.build_cache import load_cache


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    with args.predictions.open() as handle:
        predictions = {row["case_id"]: row for row in map(json.loads, handle)}
    with args.labels.open(newline="") as handle:
        truth = {row["case_id"]: row["adjudication"] for row in csv.DictReader(handle)}
    rows = [row for row in load_cache(args.cache)["rows"] if not row["failed"]]

    mappings, targets, base = [], [], []
    for cached in rows:
        prediction = predictions[cached["case_id"]]
        mappings.append(confidence_features(prediction, cached.get("features")))
        targets.append(int(prediction["adjudication"] == truth[cached["case_id"]]))
        base.append(float(prediction["confidence"]))
    feature_names = sorted({name for mapping in mappings for name in mapping})
    matrix = np.asarray([[mapping.get(name, 0.0) for name in feature_names]
                         for mapping in mappings])
    targets = np.asarray(targets)
    base = np.asarray(base)

    def factory():
        return HistGradientBoostingClassifier(
            max_depth=2, max_iter=120, learning_rate=0.05,
            min_samples_leaf=35, l2_regularization=3.0, random_state=0)

    cv = StratifiedKFold(5, shuffle=True, random_state=42)
    oof = cross_val_predict(factory(), matrix, targets, cv=cv,
                            method="predict_proba", n_jobs=1)[:, 1]
    base_brier = float(np.mean((base - targets) ** 2))
    choices = []
    for weight in (0.0, 0.25, 0.5, 0.75, 1.0):
        confidence = weight * base + (1.0 - weight) * oof
        brier = float(np.mean((confidence - targets) ** 2))
        choices.append((brier, weight))
        print(f"base_weight={weight:.2f} brier={brier:.6f} "
              f"calibration={20 * (1 - 2 * brier):.4f}")
    best_brier, best_weight = min(choices)
    if best_brier >= base_brier:
        raise SystemExit("OOF calibration did not improve; refusing to write artifact")

    model = factory().fit(matrix, targets)
    calibrator = ConfidenceCalibrator(
        model, feature_names, best_weight,
        {"kind": "post_decision_hgb", "oof_brier": best_brier,
         "base_brier": base_brier, "n_rows": len(rows)})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    calibrator.save(args.out)
    print(f"saved {args.out}; OOF brier {base_brier:.6f} -> {best_brier:.6f}")


if __name__ == "__main__":
    main()
