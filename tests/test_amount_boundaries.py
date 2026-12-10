from decimal import Decimal

import pytest

from src.evidence_matcher import (
    extract_reported_amount,
)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("I lost RM 450.", "450"),
        ("I lost RM 450,", "450"),
        ("RM450!", "450"),
        ("RM450?", "450"),
        ("RM 450.50.", "450.50"),
        ("RM 1,250.75.", "1250.75"),
        ("MYR 500.", "500"),
        ("Saya hilang RM 800.", "800"),
        ("Duit RM 300 dah gone.", "300"),
        ("RM 5000.", "5000"),
        ("RM 99.99.", "99.99"),
        ("RM 1000;", "1000"),
    ],
)
def test_valid_amount_boundaries(
    text,
    expected,
):

    assert extract_reported_amount(
        text
    ) == Decimal(expected)


@pytest.mark.parametrize(
    "text",
    [
        "RM 450.555",
        "RM 12,34",
        "RM 450abc",
        "RM 450 and RM 900",
        "RM -450",
        "RM 0",
        "No amount provided",
    ],
)
def test_invalid_amount_boundaries(text):

    assert extract_reported_amount(
        text
    ) is None