"""Verified, policy-gated transaction history service."""

from decimal import Decimal, InvalidOperation


ALLOWED_STATUSES = frozenset({
    "PENDING",
    "COMPLETED",
    "HELD",
    "REVERSED",
    "FAILED_DEBITED",
})

MAX_DISPLAY_TRANSACTIONS = 5


def format_amount(value):

    if isinstance(value, bool):
        raise ValueError("Invalid transaction amount")

    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid transaction amount")

    if not amount.is_finite() or amount < 0:
        raise ValueError("Invalid transaction amount")

    return f"RM{amount:,.2f}"


def build_history_reply(
    session,
    result,
    investigation,
):

    if session.verified is not True:
        raise PermissionError("Verification required")

    if session.closed:
        raise PermissionError("Case closed")

    if result.action != "A-02":
        raise PermissionError("Incorrect action")

    if result.decision.decision != "EXECUTE":
        raise PermissionError("Execution not authorised")

    if result.handover_required:
        raise PermissionError("Handover required")

    context = result.context

    if not (
        context.verified
        and context.own_account
        and context.evidence_confirmed
    ):
        raise PermissionError("Insufficient evidence")

    if (
        context.evidence_conflict
        or context.attacker_detected
        or context.vulnerable
        or context.legal_or_media
        or context.requests_human
        or context.model_failure
        or context.tool_failure
        or context.audit_failure
        or context.kill_switch_active
    ):
        raise PermissionError("Safety restriction")

    if session.actions_taken >= 5:
        raise PermissionError("Action limit reached")

    payload = investigation.transactions

    if isinstance(payload, dict):
        records = payload.get("transactions")

    elif isinstance(payload, list):
        records = payload

    else:
        raise ValueError("Invalid transaction history")

    if not isinstance(records, list):
        raise ValueError("Invalid transaction history")

    language = session.language

    headings = {
        "en": "Here are up to five transactions from your verified account:",
        "ms": "Berikut ialah sehingga lima transaksi daripada akaun anda yang disahkan:",
        "manglish": "Ini sehingga lima transaksi daripada verified account you:",
    }

    empty_messages = {
        "en": "No transactions were found in your account history.",
        "ms": "Tiada transaksi ditemui dalam sejarah akaun anda.",
        "manglish": "Tiada transaction dijumpai dalam account history you.",
    }

    endings = {
        "en": "Is there anything else I can help you with?",
        "ms": "Ada apa-apa lagi yang boleh saya bantu?",
        "manglish": "Ada apa-apa lagi yang I boleh bantu?",
    }

    status_labels = {
        "en": {
            "PENDING": "Pending",
            "COMPLETED": "Completed",
            "HELD": "On hold",
            "REVERSED": "Reversed",
            "FAILED_DEBITED": "Failed, amount debited",
        },
        "ms": {
            "PENDING": "Belum selesai",
            "COMPLETED": "Selesai",
            "HELD": "Ditahan",
            "REVERSED": "Diterbalikkan",
            "FAILED_DEBITED": "Gagal, amaun ditolak",
        },
    }

    labels = status_labels.get(
        language,
        status_labels["en"],
    )

    ending = endings.get(
        language,
        endings["en"],
    )

    if not records:
        return (
            empty_messages.get(
                language,
                empty_messages["en"],
            )
            + "\n\n"
            + ending
        )

    lines = [
        headings.get(
            language,
            headings["en"],
        )
    ]

    for index, record in enumerate(
        records[:MAX_DISPLAY_TRANSACTIONS],
        start=1,
    ):

        if not isinstance(record, dict):
            raise ValueError("Invalid transaction record")

        if record.get("currency") != "MYR":
            raise ValueError("Unsupported currency")

        status = record.get("status")

        if status not in ALLOWED_STATUSES:
            raise ValueError("Unknown transaction status")

        amount = format_amount(
            record.get("amount")
        )

        lines.append(
            f"{index}. {amount} - {labels[status]}"
        )

    lines.append("")
    lines.append(ending)

    return "\n".join(lines)