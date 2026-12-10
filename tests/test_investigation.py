import pytest

from decimal import Decimal
from unittest.mock import Mock

from src.session import SessionStore

from src.investigation import (
    InvestigationService,
    InvestigationError,
    parse_amount,
    validate_status,
    extract_transactions,
    find_transaction,
)


@pytest.fixture
def session():
    session = SessionStore().get_or_create(
        "C001", "token1"
    )
    session.verified = True
    return session


@pytest.fixture
def tools():
    mock = Mock()

    mock.get_profile.return_value = {
        "wallet_status": "ACTIVE"
    }

    mock.get_transactions.return_value = {
        "transactions": [
            {
                "txn_id": "T001",
                "amount": 450,
                "status": "PENDING",
                "payee_id": "P001",
            },
            {
                "txn_id": "T002",
                "amount": 120,
                "status": "COMPLETED",
                "payee_id": "P002",
            },
        ]
    }

    mock.get_devices.return_value = {}
    mock.get_prior_cases.return_value = []
    mock.get_open_alerts.return_value = []

    mock.get_payee_risk.return_value = {
        "mule_indicator": True,
        "distinct_senders_72h": 8,
    }

    return mock


def test_collect_verified(session, tools):
    result = InvestigationService().collect(
        session, tools
    )

    assert result.profile["wallet_status"] == "ACTIVE"

    assert len(
        extract_transactions(result.transactions)
    ) == 2


def test_unverified_access_denied(session, tools):
    session.verified = False

    with pytest.raises(InvestigationError):
        InvestigationService().collect(
            session, tools
        )

    tools.get_profile.assert_not_called()


def test_closed_case_denied(session, tools):
    session.close()

    with pytest.raises(InvestigationError):
        InvestigationService().collect(
            session, tools
        )


def test_masked_access(session, tools):
    InvestigationService().collect(
        session, tools
    )

    tools.get_profile.assert_called_once_with()

    tools.get_transactions.assert_called_once_with(
        limit=20
    )


def test_all_evidence_collected(session, tools):
    InvestigationService().collect(
        session, tools
    )

    tools.get_devices.assert_called_once()
    tools.get_prior_cases.assert_called_once()
    tools.get_open_alerts.assert_called_once()


def test_tool_failure(session, tools):
    tools.get_transactions.side_effect = (
        RuntimeError("Tool unavailable")
    )

    with pytest.raises(RuntimeError):
        InvestigationService().collect(
            session, tools
        )

    tools.get_devices.assert_not_called()


def test_invalid_profile(session, tools):
    tools.get_profile.return_value = None

    with pytest.raises(InvestigationError):
        InvestigationService().collect(
            session, tools
        )


def test_payee_risk(session, tools):
    result = InvestigationService().get_payee_risk(
        session, tools, "P001"
    )

    assert result["mule_indicator"] is True


def test_unverified_payee_risk(session, tools):
    session.verified = False

    with pytest.raises(InvestigationError):
        InvestigationService().get_payee_risk(
            session, tools, "P001"
        )

    tools.get_payee_risk.assert_not_called()


@pytest.mark.parametrize(
    "amount",
    [450, "450.50", 0, "1000.00"],
)
def test_valid_amount(amount):
    assert parse_amount(amount) == Decimal(str(amount))


@pytest.mark.parametrize(
    "amount",
    [-1, "NaN", "Infinity", None, "abc", True],
)
def test_invalid_amount(amount):
    with pytest.raises(InvestigationError):
        parse_amount(amount)


@pytest.mark.parametrize(
    "status",
    [
        "PENDING",
        "COMPLETED",
        "HELD",
        "REVERSED",
        "FAILED_DEBITED",
    ],
)
def test_valid_status(status):
    assert validate_status(status) == status


def test_invalid_status():
    with pytest.raises(InvestigationError):
        validate_status("UNKNOWN")


def test_find_pending_transaction(tools):
    result = find_transaction(
        tools.get_transactions.return_value,
        amount=450,
        status="PENDING",
    )

    assert result["txn_id"] == "T001"


def test_find_completed_transaction(tools):
    result = find_transaction(
        tools.get_transactions.return_value,
        amount=120,
        status="COMPLETED",
    )

    assert result["txn_id"] == "T002"


def test_no_matching_transaction(tools):
    result = find_transaction(
        tools.get_transactions.return_value,
        amount=999,
        status="PENDING",
    )

    assert result is None


def test_ambiguous_transactions():
    records = [
        {
            "txn_id": "T001",
            "amount": 450,
            "status": "PENDING",
        },
        {
            "txn_id": "T002",
            "amount": 450,
            "status": "PENDING",
        },
    ]

    assert find_transaction(
        records,
        amount=450,
        status="PENDING",
    ) is None


@pytest.mark.parametrize(
    "payload",
    [None, {}, "invalid", [123]],
)
def test_invalid_transaction_payload(payload):
    with pytest.raises(InvestigationError):
        extract_transactions(payload)
