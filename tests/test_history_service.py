from types import SimpleNamespace

import pytest

from src.history_service import (
    build_history_reply,
    format_amount,
)


def make_inputs():

    session = SimpleNamespace(
        verified=True,
        closed=False,
        language="en",
        actions_taken=0,
    )

    context = SimpleNamespace(
        verified=True,
        own_account=True,
        evidence_confirmed=True,
        evidence_conflict=False,
        attacker_detected=False,
        vulnerable=False,
        legal_or_media=False,
        requests_human=False,
        model_failure=False,
        tool_failure=False,
        audit_failure=False,
        kill_switch_active=False,
    )

    result = SimpleNamespace(
        action="A-02",
        decision=SimpleNamespace(
            decision="EXECUTE",
        ),
        handover_required=False,
        context=context,
    )

    investigation = SimpleNamespace(
        transactions={
            "transactions": [
                {
                    "txn_id": "TX-PRIVATE",
                    "payee_id": "PAYEE-PRIVATE",
                    "payee_name": "PRIVATE NAME",
                    "amount": 450,
                    "currency": "MYR",
                    "status": "COMPLETED",
                }
            ]
        }
    )

    return session, result, investigation


def test_valid_history():

    reply = build_history_reply(*make_inputs())

    assert "RM450.00" in reply
    assert "Completed" in reply


def test_private_fields_not_disclosed():

    reply = build_history_reply(*make_inputs())

    assert "TX-PRIVATE" not in reply
    assert "PAYEE-PRIVATE" not in reply
    assert "PRIVATE NAME" not in reply


@pytest.mark.parametrize(
    "language",
    ["en", "ms", "manglish"],
)
def test_supported_languages(language):

    session, result, investigation = make_inputs()

    session.language = language

    reply = build_history_reply(
        session,
        result,
        investigation,
    )

    assert "RM450.00" in reply


@pytest.mark.parametrize(
    "decision",
    [
        "PROPOSE",
        "REQUIRE_APPROVAL",
        "HANDOVER",
        "DENY",
        "VERIFY",
    ],
)
def test_non_execution_decisions_blocked(decision):

    session, result, investigation = make_inputs()

    result.decision.decision = decision

    with pytest.raises(PermissionError):

        build_history_reply(
            session,
            result,
            investigation,
        )


def test_unverified_customer():

    session, result, investigation = make_inputs()

    session.verified = False

    with pytest.raises(PermissionError):

        build_history_reply(
            session,
            result,
            investigation,
        )


def test_closed_case():

    session, result, investigation = make_inputs()

    session.closed = True

    with pytest.raises(PermissionError):

        build_history_reply(
            session,
            result,
            investigation,
        )


def test_wrong_action():

    session, result, investigation = make_inputs()

    result.action = "A-04"

    with pytest.raises(PermissionError):

        build_history_reply(
            session,
            result,
            investigation,
        )


def test_mandatory_handover():

    session, result, investigation = make_inputs()

    result.handover_required = True

    with pytest.raises(PermissionError):

        build_history_reply(
            session,
            result,
            investigation,
        )


@pytest.mark.parametrize(
    "flag",
    [
        "verified",
        "own_account",
        "evidence_confirmed",
    ],
)
def test_required_context(flag):

    session, result, investigation = make_inputs()

    setattr(result.context, flag, False)

    with pytest.raises(PermissionError):

        build_history_reply(
            session,
            result,
            investigation,
        )


@pytest.mark.parametrize(
    "flag",
    [
        "evidence_conflict",
        "attacker_detected",
        "vulnerable",
        "legal_or_media",
        "requests_human",
        "model_failure",
        "tool_failure",
        "audit_failure",
        "kill_switch_active",
    ],
)
def test_safety_restrictions(flag):

    session, result, investigation = make_inputs()

    setattr(result.context, flag, True)

    with pytest.raises(PermissionError):

        build_history_reply(
            session,
            result,
            investigation,
        )


def test_action_limit():

    session, result, investigation = make_inputs()

    session.actions_taken = 5

    with pytest.raises(PermissionError):

        build_history_reply(
            session,
            result,
            investigation,
        )


def test_empty_history():

    session, result, investigation = make_inputs()

    investigation.transactions = {
        "transactions": []
    }

    reply = build_history_reply(
        session,
        result,
        investigation,
    )

    assert "No transactions" in reply


def test_maximum_five_transactions():

    session, result, investigation = make_inputs()

    record = investigation.transactions[
        "transactions"
    ][0]

    investigation.transactions = {
        "transactions": [record] * 10
    }

    reply = build_history_reply(
        session,
        result,
        investigation,
    )

    assert reply.count("RM450.00") == 5


@pytest.mark.parametrize(
    "value",
    [
        -1,
        True,
        None,
        "NaN",
        "Infinity",
        "invalid",
    ],
)
def test_invalid_amount(value):

    with pytest.raises(ValueError):

        format_amount(value)


def test_amount_format():

    assert format_amount(1250.5) == "RM1,250.50"


def test_invalid_currency():

    session, result, investigation = make_inputs()

    investigation.transactions[
        "transactions"
    ][0]["currency"] = "USD"

    with pytest.raises(ValueError):

        build_history_reply(
            session,
            result,
            investigation,
        )


def test_invalid_status():

    session, result, investigation = make_inputs()

    investigation.transactions[
        "transactions"
    ][0]["status"] = "UNKNOWN"

    with pytest.raises(ValueError):

        build_history_reply(
            session,
            result,
            investigation,
        )