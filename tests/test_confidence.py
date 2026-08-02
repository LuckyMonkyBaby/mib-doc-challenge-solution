from mib.confidence import confidence_features


def test_confidence_features_exclude_identity():
    row = {
        "case_id": "MIB-999999", "applicant_name": "Jane Example",
        "species_code": "HUM", "home_world": "Mars Dome-7",
        "visa_class": "XW-1", "sponsor_id": "SPN-1234",
        "arrival_date": "2026-01-01", "declared_purpose": "Research",
        "risk_flags": "none", "fee_status": "paid",
        "adjudication": "APPROVED", "confidence": 0.8,
    }
    features = confidence_features(row, {"page_count": 2.0})
    joined = " ".join(features)
    assert "MIB-999999" not in joined
    assert "Jane Example" not in joined
    assert "SPN-1234" not in joined
    assert features["evidence:page_count"] == 2.0
