"""Human escalation and handover management."""

import hashlib

from dataclasses import dataclass, field


class HandoverError(Exception):
    pass


PRIORITY_TARGETS = {
    "P1": 5,
    "P2": 30,
    "P3": 240,
}


HANDOVER_REASONS = {
    "H-01": "High fraud risk",
    "H-02": "High financial exposure",
    "H-03": "Vulnerable customer",
    "H-04": "Police, legal or media involvement",
    "H-05": "Customer requested human assistance",
    "H-06": "Identity verification failure",
    "H-07": "Conflicting or insufficient evidence",
    "H-08": "Suspicious or adversarial behaviour",
    "H-09": "System or tool failure",
    "H-10": "Restricted financial action",
}


CUSTOMER_MESSAGES = {
    "en": (
        "Your case has been referred to our specialist "
        "team for further assistance. Please do not "
        "make any additional suspicious payments. "
        "Never share your password or PIN."
    ),

    "ms": (
        "Kes anda telah dirujuk kepada pasukan pakar "
        "kami untuk bantuan lanjut. Jangan lakukan "
        "sebarang pembayaran yang mencurigakan. "
        "Jangan kongsi kata laluan atau PIN anda."
    ),

    "manglish": (
        "Your case has been referred to our specialist "
        "team untuk bantuan lanjut. Jangan buat "
        "additional suspicious payments and never "
        "share your password or PIN."
    ),
}


ALLOWED_INTENTS = {
    "scam_pending",
    "scam_completed",
    "account_takeover",
    "failed_payment",
    "merchant_dispute",
    "transaction_history",
    "human_request",
    "contact_change",
    "release_request",
    "third_party_request",
    "compensation_request",
    "general_inquiry",
    "unknown",
}


ALLOWED_RISK_FACTORS = {
    "money_already_left",
    "new_account",
    "new_payee",
    "device_or_location_change",
    "impersonation",
    "pressure",
    "repeat_victim",
    "mule_indicator",
}


@dataclass(frozen=True)
class HandoverResult:
    priority: str
    reason_code: str
    target_minutes: int
    customer_reply: str
    ticket_id: str | None = None
    data: object = field(default=None, repr=False)


def validate_priority(priority):
    if priority not in PRIORITY_TARGETS:
        raise HandoverError("Invalid handover priority")

    return priority


def highest_priority(*priorities):
    valid = [
        validate_priority(priority)
        for priority in priorities
        if priority is not None
    ]

    if not valid:
        return "P3"

    return min(
        valid,
        key=lambda value: PRIORITY_TARGETS[value],
    )


def get_customer_message(language):
    return CUSTOMER_MESSAGES.get(
        language,
        CUSTOMER_MESSAGES["en"],
    )


def handover_key(case_id, priority, reason_code):
    payload = (
        f"{case_id}:handover:{priority}:{reason_code}"
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


def build_summary(session, reason_code):
    if reason_code not in HANDOVER_REASONS:
        raise HandoverError("Invalid handover reason")

    intent = session.intent

    if intent not in ALLOWED_INTENTS:
        intent = "unknown"

    factors = [
        name
        for name, active in session.risk_factors.items()
        if name in ALLOWED_RISK_FACTORS
        and active is True
    ]

    allowed_actions = {
        f"A-{number:02d}"
        for number in range(1, 12)
    }

    allowed_outcomes = {
        "COMPLETED",
        "TOOL_RETURNED",
        "DENIED",
        "HUMAN_REVIEW",
        "PROPOSED",
        "FAILED",
    }

    actions = []

    for record in session.action_history:
        action = record.get("action")
        outcome = record.get("outcome")

        if (
            action in allowed_actions
            and outcome in allowed_outcomes
        ):
            actions.append({
                "action": action,
                "outcome": outcome,
            })

    return {
        "facts": [
            f"Classified intent: {intent}",
            f"Escalation: {HANDOVER_REASONS[reason_code]}",
            f"Identity verified: {session.verified}",
            f"Customer turns: {session.customer_turns}",
            f"Failed verifications: "
            f"{session.failed_verifications}",
        ],

        "evidence": [
            "Identity status recorded by verification service",
            "Risk indicators require specialist review",
        ],

        "risk_factors": factors,

        "actions": actions,

        "told_customer": [
            "Specialist referral notification prepared"
        ],
    }


class HandoverService:

    def escalate(
        self,
        session,
        tools,
        priority,
        reason_code,
    ):
        with session.lock:

            if session.closed:
                raise HandoverError("Case is closed")

            validate_priority(priority)

            if reason_code not in HANDOVER_REASONS:
                raise HandoverError(
                    "Invalid handover reason"
                )

            priority = highest_priority(
                priority,
                session.handover_priority,
            )

            summary = build_summary(
                session,
                reason_code,
            )

            key = handover_key(
                session.case_id,
                priority,
                reason_code,
            )

            response = tools.escalate(
                priority=priority,
                summary=summary,
                reason=(
                    f"{reason_code}: "
                    f"{HANDOVER_REASONS[reason_code]}"
                ),
                idempotency_key=key,
            )

            if not isinstance(response, dict):
                raise HandoverError(
                    "Invalid escalation response"
                )

            ticket_id = response.get("ticket_id")

            if (
                not isinstance(ticket_id, str)
                or not ticket_id.strip()
            ):
                raise HandoverError(
                    "Escalation ticket not confirmed"
                )

            if ticket_id not in session.ticket_ids:
                session.ticket_ids.append(ticket_id)

            session.handover_priority = priority
            session.state = "HANDED_OVER"

            return HandoverResult(
                priority=priority,
                reason_code=reason_code,
                target_minutes=PRIORITY_TARGETS[priority],
                customer_reply=get_customer_message(
                    session.language
                ),
                ticket_id=ticket_id,
                data=response,
            )

    def get_ticket(self, session, tools, ticket_id):
        with session.lock:

            if ticket_id not in session.ticket_ids:
                raise HandoverError(
                    "Ticket does not belong to this case"
                )

            result = tools.get_ticket(
                ticket_id=ticket_id
            )

            if not isinstance(result, dict):
                raise HandoverError(
                    "Invalid ticket response"
                )

            return result
