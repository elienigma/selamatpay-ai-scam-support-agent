"""Verified, read-only payee investigation."""

from dataclasses import dataclass, field

from src.transaction_confirmation import valid_identifier


@dataclass(frozen=True)
class PayeeInvestigationResult:

    available: bool = False
    reason: str = "NOT_INVESTIGATED"

    payload: dict | None = field(
        default=None,
        repr=False,
        compare=False,
    )


def investigate_payee(session, tools, match):

    if (
        session.verified is not True
        or session.closed is not False
    ):
        return PayeeInvestigationResult(
            reason="VERIFICATION_REQUIRED"
        )

    if match is None:
        return PayeeInvestigationResult(
            reason="NO_TRANSACTION"
        )

    if match.conflict:
        return PayeeInvestigationResult(
            reason="EVIDENCE_CONFLICT"
        )

    transaction = match.transaction

    if not isinstance(transaction, dict):
        return PayeeInvestigationResult(
            reason="NO_TRANSACTION"
        )

    payee_id = transaction.get("payee_id")

    if not valid_identifier(payee_id):
        return PayeeInvestigationResult(
            reason="INVALID_PAYEE"
        )

    # Read-only simulator tool.
    # Tool exceptions propagate to the existing
    # H-09 failure-handling pathway.

    payload = tools.get_payee_risk(payee_id)

    if not isinstance(payload, dict):
        raise ValueError(
            "Invalid payee risk response"
        )

    if not payload:
        return PayeeInvestigationResult(
            reason="EMPTY_RESPONSE"
        )

    return PayeeInvestigationResult(
        available=True,
        reason="PAYEE_RISK_RETRIEVED",
        payload=payload,
    )