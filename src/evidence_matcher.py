"""Conservative matching of reported incidents to trusted evidence."""

import re

from dataclasses import dataclass, field
from decimal import Decimal
from unicodedata import normalize

from src.investigation import (
    extract_transactions,
    parse_amount,
    validate_status,
)


AMOUNT_PATTERN = re.compile(
    r"(?<!\w)(?:RM|MYR)\s*"
    r"([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)"
    r"(?!\w|[,.]\d)",
    re.IGNORECASE,
)


INTENT_STATUS = {
    "scam_pending": {"PENDING"},
    "scam_completed": {"COMPLETED"},
    "failed_payment": {"FAILED_DEBITED"},
    "merchant_dispute": {"COMPLETED"},
}


@dataclass(frozen=True)
class EvidenceMatch:

    confirmed: bool = False
    conflict: bool = False

    transaction: dict | None = field(
        default=None,
        repr=False,
    )

    amount: Decimal = Decimal("0")
    status: str = "UNKNOWN"
    reason: str = "NO_MATCH"


def extract_reported_amount(text):

    if not isinstance(text, str):
        return None

    if len(text) > 8000:
        return None

    text = normalize("NFKC", text)

    amounts = set()

    for value in AMOUNT_PATTERN.findall(text):

        amount = parse_amount(
            value.replace(",", "")
        )

        if amount > 0:
            amounts.add(amount)

    # Never guess between different reported amounts.

    if len(amounts) != 1:
        return None

    return next(iter(amounts))


def match_incident(
    transactions,
    intent,
    reported_amount,
):

    if intent not in INTENT_STATUS:

        return EvidenceMatch(
            reason="UNSUPPORTED_INTENT"
        )

    if reported_amount is None:

        return EvidenceMatch(
            reason="AMOUNT_NOT_ESTABLISHED"
        )

    amount = parse_amount(reported_amount)

    if amount <= 0:

        return EvidenceMatch(
            reason="INVALID_REPORTED_AMOUNT"
        )

    records = extract_transactions(
        transactions
    )

    amount_matches = []

    for record in records:

        status = validate_status(
            record.get("status")
        )

        current_amount = parse_amount(
            record.get("amount")
        )

        if current_amount == amount:

            amount_matches.append(
                (record, status)
            )

    if not amount_matches:

        return EvidenceMatch(
            amount=amount,
            reason="TRANSACTION_NOT_FOUND",
        )

    # Multiple transactions with the same amount
    # require further clarification.

    if len(amount_matches) != 1:

        return EvidenceMatch(
            conflict=True,
            amount=amount,
            reason="AMBIGUOUS_TRANSACTION",
        )

    transaction, status = amount_matches[0]

    if status not in INTENT_STATUS[intent]:

        return EvidenceMatch(
            conflict=True,
            amount=amount,
            status=status,
            reason="STATUS_CONFLICT",
        )

    txn_id = transaction.get("txn_id")

    if (
        not isinstance(txn_id, str)
        or not txn_id.strip()
    ):

        return EvidenceMatch(
            conflict=True,
            amount=amount,
            status=status,
            reason="MISSING_TRANSACTION_ID",
        )

    # A unique amount/status match is a candidate.
    # It does not independently establish that this
    # transaction is the one reported by the customer.

    return EvidenceMatch(
        confirmed=False,
        transaction=dict(transaction),
        amount=amount,
        status=status,
        reason="CANDIDATE_MATCH",
    )


def build_reported_risk_factors(analysis, match):

    return {
        "money_already_left": (
            match.confirmed
            and match.status in {
                "COMPLETED",
                "FAILED_DEBITED",
            }
        ),
        "impersonation": (
            analysis.suspected_impersonation
        ),
        "pressure": (
            analysis.suspected_pressure
        ),
    }
