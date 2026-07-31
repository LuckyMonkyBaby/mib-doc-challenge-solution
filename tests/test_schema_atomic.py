from __future__ import annotations

import json

import pytest

from mib.schema import Prediction, write_jsonl


def _prediction(case_id: str) -> Prediction:
    return Prediction(
        case_id=case_id,
        applicant_name="Zed Zarnax",
        species_code="ORION_GRAYS",
        home_world="Kepler-186f",
        visa_class="XW-2",
        sponsor_id="SPN-1042",
        arrival_date="2026-04-17",
        declared_purpose="research",
        risk_flags="none",
        fee_status="paid",
        adjudication="APPROVED",
        confidence=0.91,
    )


def test_write_jsonl_replaces_existing_file_without_temp_artifacts(tmp_path):
    output = tmp_path / "predictions.jsonl"
    output.write_text("stale\n")

    assert write_jsonl(output, [_prediction("MIB-999999")]) == 1

    assert json.loads(output.read_text())['case_id'] == "MIB-999999"
    assert list(tmp_path.iterdir()) == [output]


def test_write_jsonl_preserves_existing_file_when_generation_fails(tmp_path):
    output = tmp_path / "predictions.jsonl"
    output.write_text("stable\n")

    def broken_predictions():
        yield _prediction("MIB-999999")
        raise RuntimeError("injected failure")

    with pytest.raises(RuntimeError, match="injected failure"):
        write_jsonl(output, broken_predictions())

    assert output.read_text() == "stable\n"
    assert list(tmp_path.iterdir()) == [output]
