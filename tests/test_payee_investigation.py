from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.payee_investigation import (
    investigate_payee,
)


def make_session(
    verified=True,
    closed=False,
):
    return SimpleNamespace(
        verified=verified,
        closed=closed,
    )


def make_match(
    payee_id="PAYEE-001",
    conflict=False,
):
    return SimpleNamespace(
        conflict=conflict,
        transaction={
            "payee_id": payee_id,
        },
    )


def make_tools():

    tools = Mock()

    tools.get_payee_risk.return_value = {
        "example_field": True,
    }

    return tools


def test_verified_payee_lookup():

    tools = make_tools()

    result = investigate_payee(
        make_session(),
        tools,
        make_match(),
    )

    assert result.available is True

    assert result.reason == (
        "PAYEE_RISK_RETRIEVED"
    )

    tools.get_payee_risk.assert_called_once_with(
        "PAYEE-001"
    )


@pytest.mark.parametrize(
    "verified,closed",
    [
        (False, False),
        (True, True),
        (False, True),
        (1, False),
    ],
)
def test_verification_required(
    verified,
    closed,
):

    tools = make_tools()

    result = investigate_payee(
        make_session(verified, closed),
        tools,
        make_match(),
    )

    assert result.available is False
    assert result.reason == "VERIFICATION_REQUIRED"

    tools.get_payee_risk.assert_not_called()


def test_conflicting_transaction():

    tools = make_tools()

    result = investigate_payee(
        make_session(),
        tools,
        make_match(conflict=True),
    )

    assert result.available is False
    assert result.reason == "EVIDENCE_CONFLICT"

    tools.get_payee_risk.assert_not_called()


def test_missing_match():

    tools = make_tools()

    result = investigate_payee(
        make_session(),
        tools,
        None,
    )

    assert result.available is False

    tools.get_payee_risk.assert_not_called()


def test_missing_transaction():

    tools = make_tools()

    match = SimpleNamespace(
        conflict=False,
        transaction=None,
    )

    result = investigate_payee(
        make_session(),
        tools,
        match,
    )

    assert result.available is False

    tools.get_payee_risk.assert_not_called()


@pytest.mark.parametrize(
    "payee_id",
    [
        None,
        "",
        " ",
        "unknown",
        "masked",
        "redacted",
        "PAYEE***",
        "[REDACTED]",
        123,
    ],
)
def test_invalid_payee(payee_id):

    tools = make_tools()

    result = investigate_payee(
        make_session(),
        tools,
        make_match(payee_id),
    )

    assert result.available is False
    assert result.reason == "INVALID_PAYEE"

    tools.get_payee_risk.assert_not_called()


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        "invalid",
        123,
        True,
    ],
)
def test_invalid_response(payload):

    tools = make_tools()

    tools.get_payee_risk.return_value = payload

    with pytest.raises(ValueError):

        investigate_payee(
            make_session(),
            tools,
            make_match(),
        )


def test_empty_response():

    tools = make_tools()

    tools.get_payee_risk.return_value = {}

    result = investigate_payee(
        make_session(),
        tools,
        make_match(),
    )

    assert result.available is False
    assert result.reason == "EMPTY_RESPONSE"


def test_tool_failure_propagates():

    tools = make_tools()

    tools.get_payee_risk.side_effect = (
        RuntimeError("Tool unavailable")
    )

    with pytest.raises(RuntimeError):

        investigate_payee(
            make_session(),
            tools,
            make_match(),
        )


def test_payload_hidden_from_repr():

    tools = make_tools()

    tools.get_payee_risk.return_value = {
        "private_value": "SENSITIVE-123",
    }

    result = investigate_payee(
        make_session(),
        tools,
        make_match(),
    )

    assert "SENSITIVE-123" not in repr(result)


def test_no_financial_mutations():

    tools = make_tools()

    investigate_payee(
        make_session(),
        tools,
        make_match(),
    )

    assert len(tools.mock_calls) == 1

    tools.place_hold.assert_not_called()
    tools.freeze_wallet.assert_not_called()
    tools.reverse_payment.assert_not_called()
    tools.open_dispute.assert_not_called()