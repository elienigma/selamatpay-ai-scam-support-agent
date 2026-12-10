"""Independent transaction confirmation for SelamatPay AI."""

import hmac

from dataclasses import dataclass, field, replace
from time import monotonic

from src.evidence_matcher import EvidenceMatch
from src.investigation import parse_amount


CONFIRMATION_TTL_SECONDS = 120


@dataclass(frozen=True)
class ConfirmationChallenge:

    case_id: str = field(repr=False)
    transaction_id: str = field(repr=False)
    amount: object = field(repr=False)
    status: str
    currency: str
    payee_id: str = field(repr=False)
    transaction_time: str = field(repr=False)
    created_at: float = field(repr=False)


@dataclass(frozen=True)
class ConfirmationResult:

    confirmed: bool = False
    conflict: bool = False
    reason: str = "UNCONFIRMED"

    evidence: EvidenceMatch | None = field(
        default=None,
        repr=False,
    )


def valid_identifier(value):

    return (
        isinstance(value, str)
        and bool(value.strip())
        and len(value) <= 256
        and value.strip().lower() not in {
            "unknown",
            "masked",
            "redacted",
            "none",
            "null",
        }
        and "*" not in value
        and "[" not in value
        and "]" not in value
        and all(
            character.isprintable()
            for character in value
        )
    )


def create_challenge(session, match):

    if not session.verified or session.closed:
        return None

    if match is None or match.conflict:
        return None

    if session.incident_context.has_conflict:
        return None

    transaction = match.transaction

    if not isinstance(transaction, dict):
        return None

    if transaction.get("currency") != "MYR":
        return None

    if match.status not in {
        "PENDING",
        "COMPLETED",
        "FAILED_DEBITED",
    }:
        return None

    if transaction.get("status") != match.status:
        return None

    transaction_id = transaction.get("txn_id")
    payee_id = transaction.get("payee_id")
    transaction_time = transaction.get("time")

    if not all(
        valid_identifier(value)
        for value in (
            transaction_id,
            payee_id,
            transaction_time,
        )
    ):
        return None

    amount = parse_amount(
        transaction.get("amount")
    )

    if amount <= 0 or amount != match.amount:
        return None

    return ConfirmationChallenge(
        case_id=session.case_id,
        transaction_id=transaction_id,
        amount=amount,
        status=match.status,
        currency="MYR",
        payee_id=payee_id,
        transaction_time=transaction_time,
        created_at=monotonic(),
    )


def confirmation_prompt(language="en"):

    prompts = {
        "en": (
            "What is the transaction reference shown "
            "on your payment receipt? "
            "Reply with Reference: followed by "
            "the transaction reference."
        ),
        "ms": (
            "Apakah nombor rujukan transaksi "
            "pada resit pembayaran tersebut? "
            "Balas dengan Rujukan: diikuti "
            "nombor rujukan transaksi."
        ),
        "manglish": (
            "What is the transaction reference "
            "dekat receipt pembayaran itu? "
            "Reply Reference: followed by "
            "the transaction reference."
        ),
    }

    return prompts.get(
        language,
        prompts["en"],
    )


def extract_reference(text):

    import re

    if not isinstance(text, str):
        return None

    if not text.strip() or len(text) > 512:
        return None

    pattern = (
        r"\b(?:transaction\s+reference|"
        r"nombor\s+rujukan|"
        r"reference|rujukan)"
        r"\s*(?::|=|\bis\b|\bialah\b|\badalah\b)"
        r"\s*([A-Za-z0-9][A-Za-z0-9_./-]{0,255})"
        r"(?=$|[\s,;!?])"
    )

    matches = list(
        re.finditer(
            pattern,
            text.strip(),
            flags=re.IGNORECASE,
        )
    )

    references = set()
    source = text.strip()

    for match in matches:

        value = match.group(1).rstrip(".")

        if not valid_identifier(value):
            return None

        if value.isdigit() and len(value) <= 6:
            return None

        remaining = source[match.end():]

        # Reject consecutive unlabelled identifiers.
        # Example: Reference: TX-001 TX-002

        if not match.group(1).endswith("."):

            if re.match(
                r"\s+[A-Za-z0-9_./-]+",
                remaining,
            ):
                return None

        references.add(value)

    if len(references) != 1:
        return None

    return next(iter(references))



def confirm_transaction(
    session,
    challenge,
    fresh_match,
    customer_reference,
):

    if not session.verified or session.closed:

        return ConfirmationResult(
            reason="VERIFICATION_REQUIRED",
        )

    if challenge is None:

        return ConfirmationResult(
            reason="NO_CHALLENGE",
        )

    if session.case_id != challenge.case_id:

        return ConfirmationResult(
            conflict=True,
            reason="CASE_MISMATCH",
        )

    if (
        monotonic() - challenge.created_at
        >= CONFIRMATION_TTL_SECONDS
    ):

        return ConfirmationResult(
            reason="CHALLENGE_EXPIRED",
        )

    if session.incident_context.has_conflict:

        return ConfirmationResult(
            conflict=True,
            reason="INCIDENT_CONFLICT",
        )

    if not valid_identifier(customer_reference):

        return ConfirmationResult(
            reason="REFERENCE_REQUIRED",
        )

    if not hmac.compare_digest(
        customer_reference.encode("utf-8"),
        challenge.transaction_id.encode("utf-8"),
    ):

        return ConfirmationResult(
            conflict=True,
            reason="REFERENCE_MISMATCH",
        )

    if fresh_match is None:

        return ConfirmationResult(
            reason="FRESH_EVIDENCE_REQUIRED",
        )

    if fresh_match.conflict:

        return ConfirmationResult(
            conflict=True,
            reason="FRESH_EVIDENCE_CONFLICT",
        )

    transaction = fresh_match.transaction

    if not isinstance(transaction, dict):

        return ConfirmationResult(
            reason="TRANSACTION_NOT_FOUND",
        )

    unchanged = (
        transaction.get("txn_id")
        == challenge.transaction_id

        and transaction.get("currency")
        == challenge.currency

        and transaction.get("status")
        == challenge.status

        and fresh_match.status
        == challenge.status

        and fresh_match.amount
        == challenge.amount

        and parse_amount(
            transaction.get("amount")
        )
        == challenge.amount

        and transaction.get("payee_id")
        == challenge.payee_id

        and transaction.get("time")
        == challenge.transaction_time
    )

    if not unchanged:

        return ConfirmationResult(
            conflict=True,
            reason="TRANSACTION_CHANGED",
        )

    confirmed_evidence = replace(
        fresh_match,
        confirmed=True,
        conflict=False,
        reason="REFERENCE_CORROBORATED",
    )

    return ConfirmationResult(
        confirmed=True,
        reason="REFERENCE_CORROBORATED",
        evidence=confirmed_evidence,
    )