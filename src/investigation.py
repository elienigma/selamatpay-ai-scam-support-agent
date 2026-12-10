"""Trusted simulator evidence collection."""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation


class InvestigationError(Exception):
    pass


ALLOWED_STATUSES = {
    "PENDING",
    "COMPLETED",
    "HELD",
    "REVERSED",
    "FAILED_DEBITED",
}


@dataclass(frozen=True)
class InvestigationResult:
    profile: dict = field(repr=False)
    transactions: object = field(repr=False)
    devices: object = field(repr=False)
    prior_cases: object = field(repr=False)
    alerts: object = field(repr=False)


def require_verified(session):
    if session.closed:
        raise InvestigationError("Case is closed")

    if not session.verified:
        raise InvestigationError(
            "Customer verification required"
        )


def parse_amount(value):
    if isinstance(value, bool):
        raise InvestigationError("Invalid amount")

    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise InvestigationError("Invalid amount")

    if not amount.is_finite() or amount < 0:
        raise InvestigationError("Invalid amount")

    return amount


def validate_status(status):
    if status not in ALLOWED_STATUSES:
        raise InvestigationError(
            "Unknown transaction status"
        )

    return status


def extract_transactions(payload):
    if isinstance(payload, list):
        records = payload

    elif isinstance(payload, dict):
        records = payload.get("transactions")

    else:
        records = None

    if not isinstance(records, list):
        raise InvestigationError(
            "Unsupported transaction response"
        )

    if any(
        not isinstance(record, dict)
        for record in records
    ):
        raise InvestigationError(
            "Invalid transaction record"
        )

    return records


def find_transaction(
    payload,
    amount=None,
    status=None,
):
    records = extract_transactions(payload)

    if amount is not None:
        amount = parse_amount(amount)

    if status is not None:
        validate_status(status)

    matches = []

    for record in records:
        current_status = validate_status(
            record.get("status")
        )

        if (
            status is not None
            and current_status != status
        ):
            continue

        if amount is not None:
            current_amount = parse_amount(
                record.get("amount")
            )

            if current_amount != amount:
                continue

        matches.append(record)

    if len(matches) != 1:
        return None

    return matches[0]


class InvestigationService:

    def collect(self, session, tools):
        with session.lock:
            require_verified(session)

            profile = tools.get_profile()
            transactions = tools.get_transactions(
                limit=20
            )
            devices = tools.get_devices()
            prior_cases = tools.get_prior_cases()
            alerts = tools.get_open_alerts()

            if not isinstance(profile, dict):
                raise InvestigationError(
                    "Invalid profile response"
                )

            extract_transactions(transactions)

            for payload in (
                devices,
                prior_cases,
                alerts,
            ):
                if not isinstance(
                    payload, (dict, list)
                ):
                    raise InvestigationError(
                        "Invalid evidence response"
                    )

            return InvestigationResult(
                profile=profile,
                transactions=transactions,
                devices=devices,
                prior_cases=prior_cases,
                alerts=alerts,
            )

    def get_payee_risk(
        self, session, tools, payee_id
    ):
        with session.lock:
            require_verified(session)

            if (
                not isinstance(payee_id, str)
                or not payee_id.strip()
            ):
                raise InvestigationError(
                    "Invalid payee identifier"
                )

            result = tools.get_payee_risk(
                payee_id
            )

            if not isinstance(result, dict):
                raise InvestigationError(
                    "Invalid payee risk response"
                )

            return result
