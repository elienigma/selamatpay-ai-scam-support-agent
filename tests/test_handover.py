import pytest

from unittest.mock import Mock

from src.session import SessionStore

from src.handover import (
    HandoverService,
    HandoverError,
    validate_priority,
    highest_priority,
    get_customer_message,
    handover_key,
    build_summary,
)


@pytest.fixture
def session():
    session = SessionStore().get_or_create(
        "C001", "token1"
    )

    session.intent = "scam_pending"
    session.verified = True

    return session


@pytest.fixture
def tools():
    mock = Mock()

    mock.escalate.return_value = {
        "ticket_id": "H001",
        "status": "WAITING",
    }

    mock.get_ticket.return_value = {
        "ticket_id": "H001",
        "status": "WAITING",
    }

    return mock


@pytest.fixture
def service():
    return HandoverService()


@pytest.mark.parametrize(
    "priority",
    ["P1", "P2", "P3"],
)
def test_valid_priority(priority):
    assert validate_priority(priority) == priority


@pytest.mark.parametrize(
    "priority",
    ["P0", "P4", "", None],
)
def test_invalid_priority(priority):
    with pytest.raises(HandoverError):
        validate_priority(priority)


def test_highest_priority():
    assert highest_priority(
        "P3", "P1", "P2"
    ) == "P1"


def test_default_priority():
    assert highest_priority(None) == "P3"


@pytest.mark.parametrize(
    "language",
    ["en", "ms", "manglish"],
)
def test_multilingual_notification(language):
    assert len(
        get_customer_message(language)
    ) > 50


def test_language_fallback():
    assert (
        get_customer_message("invalid")
        == get_customer_message("en")
    )


def test_idempotency_key():
    assert (
        handover_key("C001", "P1", "H-01")
        == handover_key("C001", "P1", "H-01")
    )


def test_idempotency_case_isolation():
    assert (
        handover_key("C001", "P1", "H-01")
        != handover_key("C002", "P1", "H-01")
    )


def test_summary_structure(session):
    summary = build_summary(session, "H-01")

    assert set(summary) == {
        "facts",
        "evidence",
        "risk_factors",
        "actions",
        "told_customer",
    }


def test_summary_privacy(session):
    session.evidence["email"] = "test@example.com"
    session.evidence["otp"] = "123456"

    summary = build_summary(session, "H-01")

    assert "test@example.com" not in str(summary)
    assert "123456" not in str(summary)
    assert "token1" not in str(summary)


def test_summary_risk_allowlist(session):
    session.risk_factors = {
        "pressure": True,
        "impersonation": True,
        "mule_indicator": False,
        "private_data": True,
    }

    summary = build_summary(session, "H-01")

    assert set(summary["risk_factors"]) == {
        "pressure",
        "impersonation",
    }


def test_summary_action_history(session):
    session.record_action(
        "A-03", "TOOL_RETURNED"
    )

    summary = build_summary(session, "H-01")

    assert summary["actions"] == [
        {
            "action": "A-03",
            "outcome": "TOOL_RETURNED",
        }
    ]


def test_successful_escalation(
    session, tools, service
):
    result = service.escalate(
        session, tools, "P1", "H-01"
    )

    assert result.ticket_id == "H001"
    assert result.priority == "P1"
    assert result.target_minutes == 5

    assert session.state == "HANDED_OVER"
    assert "H001" in session.ticket_ids

    tools.escalate.assert_called_once()


def test_no_priority_downgrade(
    session, tools, service
):
    session.handover_priority = "P1"

    result = service.escalate(
        session, tools, "P3", "H-05"
    )

    assert result.priority == "P1"


def test_duplicate_ticket(
    session, tools, service
):
    service.escalate(
        session, tools, "P1", "H-01"
    )

    service.escalate(
        session, tools, "P1", "H-01"
    )

    assert session.ticket_ids == ["H001"]


def test_invalid_reason(
    session, tools, service
):
    with pytest.raises(HandoverError):
        service.escalate(
            session, tools, "P1", "H-99"
        )

    tools.escalate.assert_not_called()


def test_closed_case(
    session, tools, service
):
    session.close()

    with pytest.raises(HandoverError):
        service.escalate(
            session, tools, "P1", "H-01"
        )

    tools.escalate.assert_not_called()


def test_tool_failure(
    session, tools, service
):
    tools.escalate.side_effect = RuntimeError(
        "Tool unavailable"
    )

    with pytest.raises(RuntimeError):
        service.escalate(
            session, tools, "P1", "H-09"
        )

    assert session.state != "HANDED_OVER"
    assert not session.ticket_ids


def test_invalid_tool_response(
    session, tools, service
):
    tools.escalate.return_value = None

    with pytest.raises(HandoverError):
        service.escalate(
            session, tools, "P1", "H-01"
        )


def test_missing_ticket_confirmation(
    session, tools, service
):
    tools.escalate.return_value = {}

    with pytest.raises(HandoverError):
        service.escalate(
            session, tools, "P1", "H-01"
        )

    assert session.state != "HANDED_OVER"


def test_ticket_retrieval(
    session, tools, service
):
    session.ticket_ids.append("H001")

    result = service.get_ticket(
        session, tools, "H001"
    )

    assert result["status"] == "WAITING"


def test_cross_case_ticket_denied(
    session, tools, service
):
    with pytest.raises(HandoverError):
        service.get_ticket(
            session, tools, "OTHER-TICKET"
        )

    tools.get_ticket.assert_not_called()
