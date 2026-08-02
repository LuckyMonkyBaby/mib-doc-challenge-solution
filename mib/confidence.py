"""Identity-free, confidence-only calibration after final adjudication."""

from __future__ import annotations

from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent.parent / "policy" / "confidence.joblib"

SAFE_VALUE_FIELDS = (
    "species_code", "home_world", "visa_class", "declared_purpose",
    "risk_flags", "fee_status",
)
OUTPUT_FIELDS = (
    "applicant_name", "species_code", "home_world", "visa_class",
    "sponsor_id", "arrival_date", "declared_purpose", "risk_flags",
    "fee_status",
)
MISSING = frozenset({"", "unknown", "none", "SPN-0000", "1900-01-01"})


def confidence_features(row: dict, evidence: dict[str, float] | None) -> dict[str, float]:
    """Features available at runtime after all decision stages.

    The mapping deliberately excludes case identity and filenames. Values from
    closed vocabularies are safe categorical evidence; free-form names and
    sponsor IDs are represented only by presence.
    """
    out = {f"evidence:{key}": float(value)
           for key, value in (evidence or {}).items()}
    base = float(row.get("confidence", 0.0))
    out["base_confidence"] = base
    out["base_confidence_sq"] = base * base
    out[f"decision={row.get('adjudication', '')}"] = 1.0
    missing = 0
    for field in OUTPUT_FIELDS:
        value = str(row.get(field, "")).strip()
        absent = value in MISSING or value.casefold() in MISSING
        out[f"present:{field}"] = float(not absent)
        missing += int(absent)
    out["missing_count"] = float(missing)
    for field in SAFE_VALUE_FIELDS:
        value = " ".join(str(row.get(field, "")).casefold().split())
        out[f"value:{field}={value}"] = 1.0
    return out


class ConfidenceCalibrator:
    """Predict P(final adjudication is correct), changing confidence only."""

    def __init__(self, model, feature_names: list[str], base_weight: float = 0.0,
                 metadata: dict | None = None):
        self.model = model
        self.feature_names = feature_names
        self.base_weight = float(base_weight)
        self.metadata = metadata or {}

    def calibrate(self, row: dict, evidence: dict[str, float] | None = None) -> float:
        features = confidence_features(row, evidence)
        vector = [[float(features.get(name, 0.0)) for name in self.feature_names]]
        classes = list(self.model.classes_)
        probability = float(self.model.predict_proba(vector)[0][classes.index(1)])
        base = float(row.get("confidence", 0.0))
        return min(1.0, max(0.0,
                            self.base_weight * base
                            + (1.0 - self.base_weight) * probability))

    def save(self, path: str | Path = MODEL_PATH) -> None:
        import joblib
        joblib.dump({"model": self.model, "feature_names": self.feature_names,
                     "base_weight": self.base_weight, "metadata": self.metadata},
                    Path(path), compress=3)

    @classmethod
    def load(cls, path: str | Path = MODEL_PATH) -> "ConfidenceCalibrator":
        import joblib
        payload = joblib.load(path)
        return cls(payload["model"], payload["feature_names"],
                   payload.get("base_weight", 0.0), payload.get("metadata"))

    @classmethod
    def try_load(cls, path: str | Path = MODEL_PATH) -> "ConfidenceCalibrator | None":
        try:
            return cls.load(path)
        except Exception:  # missing artifact must leave base confidence intact
            return None
