from types import SimpleNamespace

from mib.lexicon import Lexicon
from mib.policy import Calibration, Record
from tools.predict_from_cache import build_rows


def _row(case_id: str, sponsor_id: str) -> dict:
    return {
        "case_id": case_id,
        "printed": {
            "case_id": case_id,
            "applicant_name": "Zorg Blip",
            "species_code": "GREY",
            "home_world": "Mars",
            "visa_class": "XW-1",
            "sponsor_id": sponsor_id,
            "arrival_date": "2026-05-01",
            "declared_purpose": "research",
            "fee_status": "paid",
            "risk_flags": "none",
            "_injection": "",
            "_damaged": "",
        },
        "record": Record(
            case_id=case_id,
            visa_class="XW-1",
            sponsor_id=sponsor_id,
            fee_status="paid",
            arrival_date="2026-05-01",
            risk_flags=frozenset(),
            risk_flags_known=True,
        ),
        "note": None,
        "features": {},
        "failed": False,
    }


def test_separate_context_cache_supplies_revoked_sponsor_frequency(monkeypatch):
    target = {"rows": [_row("MIB-000001", "SPN-9999")]}
    # Build the minimum meaningful corpus and make SPN-9999 its sole frequency
    # outlier. Ordinary sponsors remain unique.
    context_rows = [_row(f"MIB-{i:06d}", f"SPN-{i:04d}")
                    for i in range(1, 402)]
    context_rows.extend(_row(f"MIB-{i:06d}", "SPN-9999")
                        for i in range(402, 412))
    context = {"rows": context_rows}

    # Expose the policy record after context application without coupling this
    # test to confidence calibration or the learned adjudicator.
    monkeypatch.setattr(
        "tools.predict_from_cache.finalize",
        lambda printed, record, *args, **kwargs: SimpleNamespace(
            to_row=lambda: {"revoked": record.sponsor_revoked_in_packet}),
    )
    monkeypatch.setattr("tools.predict_from_cache._enforce_output_schema",
                        lambda rows: None)

    without = build_rows(target, Calibration(), Lexicon())
    with_context = build_rows(target, Calibration(), Lexicon(),
                              context_cache=context)

    assert without == [{"revoked": False}]
    assert with_context == [{"revoked": True}]


def test_case_filter_limits_output_but_not_context(monkeypatch):
    target = _row("MIB-000001", "SPN-9999")
    other = _row("MIB-000002", "SPN-1234")
    context_rows = [_row(f"MIB-{i:06d}", f"SPN-{i:04d}")
                    for i in range(3, 404)]
    context_rows.extend(_row(f"MIB-{i:06d}", "SPN-9999")
                        for i in range(404, 414))
    cache = {"rows": [target, other, *context_rows]}

    monkeypatch.setattr(
        "tools.predict_from_cache.finalize",
        lambda printed, record, *args, **kwargs: SimpleNamespace(
            to_row=lambda: {
                "case_id": record.case_id,
                "revoked": record.sponsor_revoked_in_packet,
            }),
    )
    monkeypatch.setattr("tools.predict_from_cache._enforce_output_schema",
                        lambda rows: None)

    rows = build_rows(cache, Calibration(), Lexicon(),
                      case_ids={"MIB-000001"})

    assert rows == [{"case_id": "MIB-000001", "revoked": True}]
