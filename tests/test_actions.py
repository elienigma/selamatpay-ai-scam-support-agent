import pytest

from decimal import Decimal
from unittest.mock import Mock

from src.actions import (
    ActionService,
    ActionError,
    make_idempotency_key,
)

from src.session import SessionStore
from src.policy_engine import PolicyContext


@pytest.fixture
def session():
    session = SessionStore().get_or_create(
        "C001", "token1"
    )
    session.verified = True
    return session


@pytest.fixture
def tools():
    return Mock()


@pytest.fixture
def audit():
    return Mock()


@pytest.fixture
def service():
    return ActionService()


def make_context(action, **overrides):
    values = {
        "action": action,
        "verified": True,
        "confidence": 0.95,
        "stage": "autonomous",
        "own_account": True,
        "evidence_confirmed": True,
        "amount_at_risk": Decimal("450"),
        "action_amount": Decimal("450"),
        "pending_transaction": True,
    }

    values.update(overrides)

    return PolicyContext(**values)


def test_idempotency_consistency():
    first = make_idempotency_key(
        "C001", "A-04", "T001"
    )

    second = make_idempotency_key(
        "C001", "A-04", "T001"
    )

    assert first == second


def test_idempotency_case_isolation():
    assert make_idempotency_key(
        "C001", "A-04", "T001"
    ) != make_idempotency_key(
        "C002", "A-04", "T001"
    )


@pytest.mark.parametrize(
    "action", ["A-09", "A-10", "A-11"]
)
def test_prohibited_actions(
    session, tools, service, action
):
    result = service.execute(
        session,
        tools,
        make_context(action),
    )

    assert result.outcome == "DENIED"
    assert not tools.mock_calls


@pytest.mark.parametrize(
    "action",
    ["A-05", "A-06", "A-07", "A-08"],
)
def test_human_review_actions(
    session, tools, service, action
):
    result = service.execute(
        session,
        tools,
        make_context(action),
    )

    assert result.outcome == "HUMAN_REVIEW"
    assert not tools.mock_calls


def test_unverified_action(
    session, tools, service
):
    session.verified = False

    result = service.execute(
        session,
        tools,
        make_context("A-03", verified=False),
    )

    assert result.outcome == "DENIED"
    assert not tools.mock_calls


def test_closed_session(
    session, tools, service
):
    session.close()

    with pytest.raises(ActionError):
        service.execute(
            session,
            tools,
            make_context("A-03"),
        )


def test_verification_conflict(
    session, tools, service
):
    with pytest.raises(ActionError):
        service.execute(
            session,
            tools,
            make_context("A-03", verified=False),
        )


def test_action_counter_conflict(
    session, tools, service
):
    with pytest.raises(ActionError):
        service.execute(
            session,
            tools,
            make_context("A-03", actions_taken=1),
        )


def test_shadow_stage_no_execution(
    session, tools, service
):
    result = service.execute(
        session,
        tools,
        make_context("A-03", stage="shadow"),
    )

    assert result.outcome != "COMPLETED"
    assert result.outcome != "TOOL_RETURNED"
    assert not tools.mock_calls


def test_missing_audit(
    session, tools, service
):
    with pytest.raises(ActionError):
        service.execute(
            session,
            tools,
            make_context("A-03"),
        )

    assert not tools.mock_calls


def test_audit_failure_blocks_action(
    session, tools, service, audit
):
    audit.side_effect = RuntimeError(
        "Audit unavailable"
    )

    with pytest.raises(RuntimeError):
        service.execute(
            session,
            tools,
            make_context("A-02"),
            audit=audit,
        )

    assert not tools.mock_calls


def test_transaction_history(
    session, tools, service, audit
):
    tools.get_transactions.return_value = {
        "transactions": []
    }

    result = service.execute(
        session,
        tools,
        make_context("A-02"),
        audit=audit,
    )

    assert result.outcome == "COMPLETED"
    assert session.actions_taken == 1

    tools.get_transactions.assert_called_once_with(
        limit=20
    )


def test_open_dispute(
    session, tools, service, audit
):
    tools.open_dispute.return_value = {
        "dispute_id": "D001"
    }

    result = service.execute(
        session,
        tools,
        make_context("A-03"),
        transaction={
            "txn_id": "T001",
            "amount": 450,
            "status": "COMPLETED",
        },
        audit=audit,
    )

    assert result.outcome == "TOOL_RETURNED"
    assert session.actions_taken == 1

    tools.open_dispute.assert_called_once()


def test_hold_safety_gate(
    session, tools, service, audit
):
    result = service.execute(
        session,
        tools,
        make_context("A-04"),
        transaction={
            "txn_id": "T001",
            "amount": 450,
            "status": "PENDING",
        },
        audit=audit,
    )

    assert result.outcome == "HUMAN_REVIEW"

    tools.place_hold.assert_not_called()


def test_transaction_amount_conflict(
    session, tools, service, audit
):
    with pytest.raises(ActionError):
        service.execute(
            session,
            tools,
            make_context("A-03"),
            transaction={
                "txn_id": "T001",
                "amount": 900,
                "status": "COMPLETED",
            },
            audit=audit,
        )

    assert not tools.mock_calls


def test_invalid_dispute_status(
    session, tools, service, audit
):
    with pytest.raises(ActionError):
        service.execute(
            session,
            tools,
            make_context("A-03"),
            transaction={
                "txn_id": "T001",
                "amount": 450,
                "status": "PENDING",
            },
            audit=audit,
        )

    assert not tools.mock_calls


def test_unknown_action(
    session, tools, service
):
    result = service.execute(
        session,
        tools,
        make_context("A-99"),
    )

    assert result.outcome == "DENIED"
    assert not tools.mock_calls
