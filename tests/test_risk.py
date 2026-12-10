import pytest
from decimal import Decimal

from src.risk import (
    assess_risk,
    calculate_risk_score,
    calculate_amount_at_risk,
    get_risk_band,
    get_amount_tier,
    validate_amount,
)


@pytest.mark.parametrize(
    "score,expected",
    [
        (0, "low"),
        (2, "low"),
        (3, "medium"),
        (5, "medium"),
        (6, "high"),
        (11, "high"),
    ],
)
def test_risk_bands(score, expected):
    assert get_risk_band(score) == expected


@pytest.mark.parametrize(
    "amount,expected",
    [
        (0, "T0"),
        (99.99, "T0"),
        (100, "T1"),
        (999.99, "T1"),
        (1000, "T2"),
        (4999.99, "T2"),
        (5000, "T3"),
        (10000, "T3"),
    ],
)
def test_amount_tiers(amount, expected):
    assert get_amount_tier(amount) == expected


def test_low_risk():
    result = assess_risk({}, 80)
    assert result.score == 0
    assert result.band == "low"
    assert result.amount_tier == "T0"


def test_medium_risk():
    result = assess_risk(
        {"new_payee": True, "impersonation": True},
        450,
    )
    assert result.score == 3
    assert result.band == "medium"
    assert result.amount_tier == "T1"


def test_high_risk():
    result = assess_risk(
        {
            "money_already_left": True,
            "impersonation": True,
            "mule_indicator": True,
        },
        3000,
    )
    assert result.score == 6
    assert result.band == "high"
    assert result.amount_tier == "T2"


def test_amount_does_not_change_risk_score():
    assert assess_risk({}, 50).score == 0
    assert assess_risk({}, 6000).score == 0


def test_total_amount_at_risk():
    assert calculate_amount_at_risk(
        300, 150
    ) == Decimal("450")


def test_unknown_factor():
    with pytest.raises(ValueError):
        calculate_risk_score({"fake_factor": True})


def test_invalid_factor_type():
    with pytest.raises(ValueError):
        calculate_risk_score({"new_payee": "false"})


@pytest.mark.parametrize(
    "amount",
    [-100, "invalid", "NaN", "Infinity"],
)
def test_invalid_amount(amount):
    with pytest.raises(ValueError):
        validate_amount(amount)


def test_negative_score():
    with pytest.raises(ValueError):
        get_risk_band(-1)
