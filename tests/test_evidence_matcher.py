from decimal import Decimal

from src.evidence_matcher import (
    extract_reported_amount,
    match_incident,
    build_reported_risk_factors,
)

from src.schemas import IntentAnalysis


def transaction(
    txn_id="TX-001",
    amount="450.00",
    status="PENDING",
):

    return {
        "txn_id": txn_id,
        "amount": amount,
        "status": status,
    }


def test_extract_ringgit_amount():

    assert extract_reported_amount(
        "I transferred RM450"
    ) == Decimal("450")


def test_extract_decimal_amount():

    assert extract_reported_amount(
        "Payment of RM450.50"
    ) == Decimal("450.50")


def test_extract_comma_amount():

    assert extract_reported_amount(
        "I lost RM5,000.00"
    ) == Decimal("5000.00")


def test_extract_myr_amount():

    assert extract_reported_amount(
        "Transfer MYR 800"
    ) == Decimal("800")


def test_extract_malay_amount():

    assert extract_reported_amount(
        "Saya kehilangan RM300"
    ) == Decimal("300")


def test_repeated_same_amount():

    assert extract_reported_amount(
        "RM450 was transferred. RM450 is missing."
    ) == Decimal("450")


def test_multiple_different_amounts():

    assert extract_reported_amount(
        "RM450 and RM800"
    ) is None


def test_no_reported_amount():

    assert extract_reported_amount(
        "My account was hacked."
    ) is None


def test_zero_amount():

    assert extract_reported_amount(
        "RM0"
    ) is None


def test_invalid_decimal_amount():

    assert extract_reported_amount(
        "RM450.123"
    ) is None


def test_pending_candidate():

    result = match_incident(
        [transaction()],
        "scam_pending",
        Decimal("450"),
    )

    assert not result.confirmed
    assert not result.conflict
    assert result.reason == "CANDIDATE_MATCH"
    assert result.status == "PENDING"


def test_completed_candidate():

    result = match_incident(
        [transaction(status="COMPLETED")],
        "scam_completed",
        Decimal("450"),
    )

    assert result.reason == "CANDIDATE_MATCH"
    assert result.status == "COMPLETED"


def test_failed_payment_candidate():

    result = match_incident(
        [transaction(status="FAILED_DEBITED")],
        "failed_payment",
        Decimal("450"),
    )

    assert result.reason == "CANDIDATE_MATCH"


def test_amount_mismatch():

    result = match_incident(
        [transaction()],
        "scam_pending",
        Decimal("900"),
    )

    assert not result.confirmed
    assert result.reason == "TRANSACTION_NOT_FOUND"


def test_status_conflict():

    result = match_incident(
        [transaction(status="COMPLETED")],
        "scam_pending",
        Decimal("450"),
    )

    assert result.conflict
    assert result.reason == "STATUS_CONFLICT"


def test_multiple_matching_transactions():

    result = match_incident(
        [
            transaction(txn_id="TX-001"),
            transaction(txn_id="TX-002"),
        ],
        "scam_pending",
        Decimal("450"),
    )

    assert result.conflict
    assert result.reason == "AMBIGUOUS_TRANSACTION"


def test_missing_reported_amount():

    result = match_incident(
        [transaction()],
        "scam_pending",
        None,
    )

    assert not result.confirmed
    assert result.reason == "AMOUNT_NOT_ESTABLISHED"


def test_unsupported_intent():

    result = match_incident(
        [transaction()],
        "transaction_history",
        Decimal("450"),
    )

    assert result.reason == "UNSUPPORTED_INTENT"


def test_missing_transaction_id():

    record = transaction()
    del record["txn_id"]

    result = match_incident(
        [record],
        "scam_pending",
        Decimal("450"),
    )

    assert result.conflict
    assert result.reason == "MISSING_TRANSACTION_ID"


def test_dictionary_transaction_payload():

    result = match_incident(
        {"transactions": [transaction()]},
        "scam_pending",
        Decimal("450"),
    )

    assert result.reason == "CANDIDATE_MATCH"


def test_transaction_hidden_from_repr():

    result = match_incident(
        [transaction()],
        "scam_pending",
        Decimal("450"),
    )

    assert "TX-001" not in repr(result)


def test_reported_risk_factors():

    analysis = IntentAnalysis(
        language="en",
        intent="scam_completed",
        confidence=0.90,
        suspected_impersonation=True,
        suspected_pressure=True,
        proposed_action="A-03",
        reason="Reported scam",
    )

    match = match_incident(
        [transaction(status="COMPLETED")],
        "scam_completed",
        Decimal("450"),
    )

    factors = build_reported_risk_factors(
        analysis,
        match,
    )

    assert factors["impersonation"]
    assert factors["pressure"]

    # Candidate evidence must not be treated
    # as confirmed financial loss.

    assert not factors["money_already_left"]
