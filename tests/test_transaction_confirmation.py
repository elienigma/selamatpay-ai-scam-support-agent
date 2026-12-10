from dataclasses import replace
from decimal import Decimal
from types import SimpleNamespace

import pytest

from src.evidence_matcher import EvidenceMatch

from src.transaction_confirmation import (
    CONFIRMATION_TTL_SECONDS,
    create_challenge,
    confirmation_prompt,
    extract_reference,
    confirm_transaction,
)


def make_session(
    verified=True,
    closed=False,
    case_id="CASE-001",
    conflict=False,
):

    return SimpleNamespace(
        verified=verified,
        closed=closed,
        case_id=case_id,
        incident_context=SimpleNamespace(
            has_conflict=conflict,
        ),
    )


def make_match(
    status="PENDING",
    currency="MYR",
    amount="450",
    conflict=False,
):

    return EvidenceMatch(
        confirmed=False,
        conflict=conflict,
        transaction={
            "txn_id": "TX-001",
            "amount": amount,
            "currency": currency,
            "status": status,
            "payee_id": "PAYEE-001",
            "time": "2026-12-10T10:00:00",
        },
        amount=Decimal(amount),
        status=status,
        reason="CANDIDATE_MATCH",
    )


def test_create_valid_challenge():

    challenge = create_challenge(
        make_session(),
        make_match(),
    )

    assert challenge is not None
    assert challenge.amount == Decimal("450")
    assert challenge.status == "PENDING"


def test_unverified_challenge_rejected():

    assert create_challenge(
        make_session(verified=False),
        make_match(),
    ) is None


def test_closed_challenge_rejected():

    assert create_challenge(
        make_session(closed=True),
        make_match(),
    ) is None


def test_conflicting_match_rejected():

    assert create_challenge(
        make_session(),
        make_match(conflict=True),
    ) is None


def test_incident_conflict_rejected():

    assert create_challenge(
        make_session(conflict=True),
        make_match(),
    ) is None


def test_non_myr_rejected():

    assert create_challenge(
        make_session(),
        make_match(currency="USD"),
    ) is None


def test_zero_amount_rejected():

    assert create_challenge(
        make_session(),
        make_match(amount="0"),
    ) is None


@pytest.mark.parametrize(
    "status",
    ["HELD", "REVERSED", "UNKNOWN"],
)
def test_unsupported_status(status):

    assert create_challenge(
        make_session(),
        make_match(status=status),
    ) is None


@pytest.mark.parametrize(
    "field_name",
    [
        "txn_id",
        "payee_id",
        "time",
        "currency",
    ],
)
def test_missing_transaction_field(field_name):

    match = make_match()

    transaction = dict(match.transaction)
    transaction.pop(field_name)

    match = replace(
        match,
        transaction=transaction,
    )

    assert create_challenge(
        make_session(),
        match,
    ) is None


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Reference: TX-001", "TX-001"),
        ("reference: TX-001", "TX-001"),
        ("Rujukan: TX-001", "TX-001"),
        ("Nombor rujukan: TX-001", "TX-001"),
        (
            "Transaction reference: TX-001",
            "TX-001",
        ),
        ("Reference:   TX-001  ", "TX-001"),
        ("Yes", None),
        ("Ya", None),
        ("TX-001", None),
        ("Reference:", None),
        ("Reference: 123456", None),
        ("OTP: 123456", None),
        ("Reference: ****", None),
        ("Reference: [REDACTED]", None),
        ("Reference: TX-001 TX-002", None),
        (None, None),
    ],
)
def test_extract_reference(text, expected):

    assert extract_reference(text) == expected


def test_successful_confirmation():

    session = make_session()

    challenge = create_challenge(
        session,
        make_match(),
    )

    result = confirm_transaction(
        session,
        challenge,
        make_match(),
        "TX-001",
    )

    assert result.confirmed is True
    assert result.conflict is False
    assert result.evidence.confirmed is True
    assert result.reason == "REFERENCE_CORROBORATED"


def test_wrong_reference():

    session = make_session()

    challenge = create_challenge(
        session,
        make_match(),
    )

    result = confirm_transaction(
        session,
        challenge,
        make_match(),
        "TX-999",
    )

    assert result.confirmed is False
    assert result.conflict is True
    assert result.reason == "REFERENCE_MISMATCH"


def test_cross_case_confirmation_rejected():

    challenge = create_challenge(
        make_session(),
        make_match(),
    )

    result = confirm_transaction(
        make_session(case_id="CASE-002"),
        challenge,
        make_match(),
        "TX-001",
    )

    assert result.confirmed is False
    assert result.reason == "CASE_MISMATCH"


def test_expired_confirmation():

    session = make_session()

    challenge = create_challenge(
        session,
        make_match(),
    )

    challenge = replace(
        challenge,
        created_at=(
            challenge.created_at
            - CONFIRMATION_TTL_SECONDS
            - 1
        ),
    )

    result = confirm_transaction(
        session,
        challenge,
        make_match(),
        "TX-001",
    )

    assert result.confirmed is False
    assert result.reason == "CHALLENGE_EXPIRED"


@pytest.mark.parametrize(
    "field_name,new_value",
    [
        ("txn_id", "TX-002"),
        ("currency", "USD"),
        ("status", "COMPLETED"),
        ("amount", "900"),
        ("payee_id", "PAYEE-002"),
        ("time", "2026-12-10T11:00:00"),
    ],
)
def test_changed_transaction_rejected(
    field_name,
    new_value,
):

    session = make_session()

    challenge = create_challenge(
        session,
        make_match(),
    )

    fresh_match = make_match()

    transaction = dict(
        fresh_match.transaction
    )

    transaction[field_name] = new_value

    fresh_match = replace(
        fresh_match,
        transaction=transaction,
    )

    result = confirm_transaction(
        session,
        challenge,
        fresh_match,
        "TX-001",
    )

    assert result.confirmed is False
    assert result.conflict is True
    assert result.reason == "TRANSACTION_CHANGED"


def test_missing_fresh_evidence():

    session = make_session()

    challenge = create_challenge(
        session,
        make_match(),
    )

    result = confirm_transaction(
        session,
        challenge,
        None,
        "TX-001",
    )

    assert result.confirmed is False
    assert result.reason == "FRESH_EVIDENCE_REQUIRED"


def test_verification_lost():

    challenge = create_challenge(
        make_session(),
        make_match(),
    )

    result = confirm_transaction(
        make_session(verified=False),
        challenge,
        make_match(),
        "TX-001",
    )

    assert result.confirmed is False
    assert result.reason == "VERIFICATION_REQUIRED"


def test_confirmation_after_case_closed():

    challenge = create_challenge(
        make_session(),
        make_match(),
    )

    result = confirm_transaction(
        make_session(closed=True),
        challenge,
        make_match(),
        "TX-001",
    )

    assert result.confirmed is False


def test_missing_challenge():

    result = confirm_transaction(
        make_session(),
        None,
        make_match(),
        "TX-001",
    )

    assert result.confirmed is False
    assert result.reason == "NO_CHALLENGE"


@pytest.mark.parametrize(
    "language",
    ["en", "ms", "manglish"],
)
def test_confirmation_prompt(language):

    prompt = confirmation_prompt(language)

    assert isinstance(prompt, str)
    assert len(prompt) > 30
    assert "TX-001" not in prompt


def test_sensitive_challenge_repr():

    challenge = create_challenge(
        make_session(),
        make_match(),
    )

    output = repr(challenge)

    assert "TX-001" not in output
    assert "PAYEE-001" not in output
    assert "CASE-001" not in output


def test_original_evidence_not_mutated():

    session = make_session()
    match = make_match()

    challenge = create_challenge(
        session,
        match,
    )

    result = confirm_transaction(
        session,
        challenge,
        match,
        "TX-001",
    )

    assert result.confirmed is True
    assert match.confirmed is False
    assert result.evidence.confirmed is True


def test_fresh_evidence_conflict():

    session = make_session()

    challenge = create_challenge(
        session,
        make_match(),
    )

    result = confirm_transaction(
        session,
        challenge,
        make_match(conflict=True),
        "TX-001",
    )

    assert result.confirmed is False
    assert result.conflict is True
    assert result.reason == "FRESH_EVIDENCE_CONFLICT"