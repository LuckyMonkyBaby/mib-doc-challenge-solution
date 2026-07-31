from tools.summarize_case_scores import summarize


def test_summarize_prioritizes_weighted_misses_and_confident_errors():
    rows = [
        {
            "case_id": "MIB-000001",
            "present": True,
            "truth_adjudication": "DENIED",
            "pred_adjudication": "APPROVED",
            "classification_reason": "catastrophic_false_approval",
            "catastrophic_false_approval": True,
            "confidence": 0.9,
            "field_results": {
                "risk_flags": {"status": "missed", "max_points": 8},
                "fee_status": {"status": "matched", "max_points": 4},
            },
        },
        {
            "case_id": "MIB-000002",
            "present": True,
            "truth_adjudication": "APPROVED",
            "pred_adjudication": "NEEDS_REVIEW",
            "classification_reason": "conservative_review",
            "catastrophic_false_approval": False,
            "confidence": 0.7,
            "field_results": {
                "risk_flags": {"status": "missed", "max_points": 8},
                "fee_status": {"status": "missed", "max_points": 4},
            },
        },
    ]

    report = summarize(rows)

    assert report["field_misses"] == {"risk_flags": 2, "fee_status": 1}
    assert report["field_points_lost"] == {"risk_flags": 16, "fee_status": 4}
    assert report["catastrophic_false_approvals"] == ["MIB-000001"]
    assert report["high_confidence_errors"][0]["case_id"] == "MIB-000001"
