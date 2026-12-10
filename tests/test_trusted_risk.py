from types import SimpleNamespace

import pytest

from src.trusted_risk import (
    assess_new_account,
    assess_device_change,
    assess_money_already_left,
    assess_trusted_risk,
)


def make_session(
    verified=True,
    closed=False,
    factors=None,
):

    return SimpleNamespace(
        verified=verified,
        closed=closed,
        risk_factors=factors or {},
    )


def make_analysis(
    impersonation=False,
    pressure=False,
):

    return SimpleNamespace(
        suspected_impersonation=impersonation,
        suspected_pressure=pressure,
    )


def make_investigation(
    days=10,
    registered="DEVICE_A",
    current="DEVICE_B",
):

    return SimpleNamespace(
        profile={
            "opened_days_ago": days,
        },
        devices={
            "registered_device": registered,
            "current_session_device": current,
        },
        transactions=[],
        prior_cases={"cases": []},
        alerts={"alerts": []},
    )


@pytest.mark.parametrize(
    "days,threshold,expected",
    [
        (0, 30, True),
        (10, 30, True),
        (29, 30, True),
        (30, 30, False),
        (31, 30, False),
        (100, 30, False),
        (10, None, None),
        (-1, 30, None),
        (True, 30, None),
        ("10", 30, None),
        (None, 30, None),
    ],
)
def test_new_account(
    days,
    threshold,
    expected,
):

    assert assess_new_account(
        {"opened_days_ago": days},
        threshold,
    ) is expected


@pytest.mark.parametrize(
    "threshold",
    [0, -1, True, "30"],
)
def test_invalid_threshold(threshold):

    with pytest.raises(ValueError):

        assess_new_account(
            {"opened_days_ago": 10},
            threshold,
        )


@pytest.mark.parametrize(
    "registered,current,expected",
    [
        ("DEVICE_A", "DEVICE_B", True),
        ("DEVICE_A", "DEVICE_A", None),
        ("DEVICE_A", "", None),
        ("", "DEVICE_B", None),
        (None, "DEVICE_B", None),
        ("DEVICE_A", None, None),
        ("unknown", "DEVICE_B", None),
        ("****", "DEVICE_B", None),
        ("DEVICE_A", "[REDACTED]", None),
        (" DEVICE_A ", "DEVICE_A", None),
    ],
)
def test_device_change(
    registered,
    current,
    expected,
):

    assert assess_device_change(
        {
            "registered_device": registered,
            "current_session_device": current,
        }
    ) is expected


@pytest.mark.parametrize(
    "confirmed,conflict,status,expected",
    [
        (True, False, "COMPLETED", True),
        (True, False, "FAILED_DEBITED", True),
        (True, False, "PENDING", False),
        (False, False, "COMPLETED", None),
        (False, False, "PENDING", None),
        (True, True, "COMPLETED", None),
        (True, False, "REVERSED", None),
    ],
)
def test_money_already_left(
    confirmed,
    conflict,
    status,
    expected,
):

    match = SimpleNamespace(
        confirmed=confirmed,
        conflict=conflict,
        status=status,
    )

    assert assess_money_already_left(
        match
    ) is expected


def test_verified_device_change():

    result = assess_trusted_risk(
        make_session(),
        make_analysis(),
        make_investigation(),
    )

    assert result.active_factors == {
        "device_or_location_change": True,
    }

    assert result.minimum_score == 1


def test_unverified_evidence_not_used():

    result = assess_trusted_risk(
        make_session(verified=False),
        make_analysis(),
        make_investigation(),
    )

    assert result.active_factors == {}


def test_closed_session_evidence_not_used():

    result = assess_trusted_risk(
        make_session(closed=True),
        make_analysis(),
        make_investigation(),
    )

    assert result.active_factors == {}


def test_reported_risk_preserved():

    result = assess_trusted_risk(
        make_session(),
        make_analysis(
            impersonation=True,
            pressure=True,
        ),
        make_investigation(),
    )

    assert result.minimum_score == 4


def test_sticky_positive_risk():

    result = assess_trusted_risk(
        make_session(
            factors={"repeat_victim": True}
        ),
        make_analysis(),
    )

    assert result.active_factors == {
        "repeat_victim": True,
    }


def test_unknown_factor_not_accepted():

    result = assess_trusted_risk(
        make_session(
            factors={"invalid_factor": True}
        ),
        make_analysis(),
    )

    assert result.active_factors == {}


def test_non_boolean_not_accepted():

    result = assess_trusted_risk(
        make_session(
            factors={"repeat_victim": 1}
        ),
        make_analysis(),
    )

    assert result.active_factors == {}


def test_unknown_factors_preserved():

    result = assess_trusted_risk(
        make_session(),
        make_analysis(),
        make_investigation(),
    )

    assert "new_account" in result.unknown_factors
    assert "new_payee" in result.unknown_factors
    assert "repeat_victim" in result.unknown_factors
    assert "mule_indicator" in result.unknown_factors


def test_maximum_possible_score():

    result = assess_trusted_risk(
        make_session(),
        make_analysis(),
    )

    assert result.minimum_score == 0
    assert result.maximum_possible_score == 11


def test_configured_account_threshold():

    result = assess_trusted_risk(
        make_session(),
        make_analysis(),
        make_investigation(days=10),
        new_account_days=30,
    )

    assert result.active_factors["new_account"]
    assert result.minimum_score == 2


def test_risk_result_immutable():

    result = assess_trusted_risk(
        make_session(),
        make_analysis(),
    )

    with pytest.raises(TypeError):

        result.factors["mule_indicator"] = True


def test_no_transaction_match():

    assert assess_money_already_left(
        None
    ) is None


# =================================================
# V6 PARTIAL EVIDENCE COMPATIBILITY REGRESSION TESTS
# =================================================


def test_partial_investigation_evidence():

    investigation = SimpleNamespace(
        transactions=[]
    )

    result = assess_trusted_risk(
        make_session(),
        make_analysis(),
        investigation,
    )

    assert result.active_factors == {}

    assert result.factors["new_account"] is None

    assert result.factors[
        "device_or_location_change"
    ] is None

    assert result.minimum_score == 0

    assert result.maximum_possible_score == 11


def test_partial_evidence_preserves_known_risk():

    investigation = SimpleNamespace(
        transactions=[]
    )

    result = assess_trusted_risk(
        make_session(),
        make_analysis(
            impersonation=True,
            pressure=True,
        ),
        investigation,
    )

    assert result.active_factors == {
        "impersonation": True,
        "pressure": True,
    }

    assert result.minimum_score == 3

    assert result.factors["new_account"] is None

    assert result.factors[
        "device_or_location_change"
    ] is None