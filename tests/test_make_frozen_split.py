from collections import Counter

import pytest

from tools.make_frozen_split import split_rows


def test_split_rows_is_deterministic_disjoint_and_stratified():
    rows = [
        {"case_id": f"MIB-{index:06d}", "adjudication": outcome}
        for outcome in ("APPROVED", "DENIED", "NEEDS_REVIEW")
        for index in range(10)
    ]

    dev_a, holdout_a = split_rows(rows, 0.2, "seed")
    dev_b, holdout_b = split_rows(list(reversed(rows)), 0.2, "seed")

    assert dev_a == dev_b
    assert holdout_a == holdout_b
    assert {row["case_id"] + row["adjudication"] for row in dev_a}.isdisjoint(
        row["case_id"] + row["adjudication"] for row in holdout_a
    )
    assert Counter(row["adjudication"] for row in holdout_a) == {
        "APPROVED": 2,
        "DENIED": 2,
        "NEEDS_REVIEW": 2,
    }


def test_split_rows_rejects_invalid_fraction():
    with pytest.raises(ValueError, match="between zero and one"):
        split_rows([], 1.0, "seed")
