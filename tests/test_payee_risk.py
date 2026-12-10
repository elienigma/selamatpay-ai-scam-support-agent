import pytest

from src.payee_risk import (
    assess_payee_risk,
)


PAYEE = "PAYEE-001"


def payload(
    previous=0,
    mule=False,
    payee_id=PAYEE,
):

    return {
        "payee_id": payee_id,
        "your_previous_payments": previous,
        "mule_indicator": mule,
        "account_age_days": 5,
        "type": "individual",
    }


@pytest.mark.parametrize(
    "previous,mule,score",
    [
        (0, False, 1),
        (0, True, 3),
        (1, False, 0),
        (1, True, 2),
        (10, False, 0),
        (10, True, 2),
    ],
)
def test_risk_score(
    previous,
    mule,
    score,
):

    result = assess_payee_risk(
        payload(previous, mule),
        PAYEE,
    )

    assert result.score == score
    assert result.conflict is False


@pytest.mark.parametrize(
    "previous",
    [
        None,
        -1,
        True,
        False,
        "0",
        0.0,
        [],
        {},
    ],
)
def test_invalid_payment_count(previous):

    result = assess_payee_risk(
        payload(previous=previous),
        PAYEE,
    )

    assert result.new_payee is None
    assert result.score == 0


@pytest.mark.parametrize(
    "mule",
    [
        None,
        1,
        0,
        "true",
        "false",
        [],
        {},
    ],
)
def test_invalid_mule_indicator(mule):

    result = assess_payee_risk(
        payload(previous=1, mule=mule),
        PAYEE,
    )

    assert result.mule_indicator is None
    assert result.score == 0


@pytest.mark.parametrize(
    "payee_id",
    [
        None,
        "",
        "PAYEE-002",
        "masked",
        "PAYEE***",
    ],
)
def test_payee_identity_conflict(payee_id):

    result = assess_payee_risk(
        payload(payee_id=payee_id),
        PAYEE,
    )

    assert result.conflict is True
    assert result.score == 0
    assert result.active_factors == {}


@pytest.mark.parametrize(
    "data",
    [
        None,
        [],
        {},
        "invalid",
        True,
    ],
)
def test_missing_response(data):

    result = assess_payee_risk(
        data,
        PAYEE,
    )

    assert result.new_payee is None
    assert result.mule_indicator is None
    assert result.score == 0


def test_active_factors():

    result = assess_payee_risk(
        payload(previous=0, mule=True),
        PAYEE,
    )

    assert result.active_factors == {
        "new_payee": True,
        "mule_indicator": True,
    }


def test_known_payee():

    result = assess_payee_risk(
        payload(previous=5),
        PAYEE,
    )

    assert result.new_payee is False


def test_recipient_age_not_customer_age():

    result = assess_payee_risk(
        payload(),
        PAYEE,
    )

    assert "new_account" not in (
        result.active_factors
    )


def test_missing_fields():

    result = assess_payee_risk(
        {"payee_id": PAYEE},
        PAYEE,
    )

    assert result.new_payee is None
    assert result.mule_indicator is None


def test_invalid_expected_payee():

    result = assess_payee_risk(
        payload(),
        None,
    )

    assert result.conflict is True


def test_partial_evidence():

    result = assess_payee_risk(
        {
            "payee_id": PAYEE,
            "mule_indicator": True,
        },
        PAYEE,
    )

    assert result.new_payee is None
    assert result.mule_indicator is True
    assert result.score == 2