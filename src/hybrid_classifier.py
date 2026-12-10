"""Conservative deterministic incident classification."""

from src.schemas import IntentAnalysis


def classify_locally(features):

    language = features.get(
        "language_hint", "en"
    )

    if language not in {
        "en", "ms", "manglish"
    }:
        language = "en"

    indicators = features.get(
        "reported_indicators", {}
    )

    if not isinstance(indicators, dict):
        raise ValueError(
            "Invalid incident indicators"
        )

    def active(name):

        return indicators.get(name) is True

    def result(
        intent,
        action="NONE",
        confidence=0.80,
        reason="Local incident classification",
    ):

        return IntentAnalysis(
            language=language,
            intent=intent,
            confidence=confidence,
            suspected_impersonation=active(
                "impersonation_mentioned"
            ),
            suspected_pressure=active(
                "pressure_mentioned"
            ),
            suspected_vulnerability=active(
                "vulnerability_mentioned"
            ),
            suspected_attacker=active(
                "security_alert"
            ),
            legal_or_media=active(
                "legal_or_media"
            ),
            requests_human=active(
                "human_request"
            ),
            proposed_action=action,
            reason=reason,
        )

    # Security takes precedence.

    if active("security_alert"):

        return result(
            "unknown",
            confidence=0.0,
            reason="Security indicator detected",
        )

    if active("human_request"):

        return result(
            "human_request",
            reason="Explicit human assistance request",
        )

    # Conflicting reported statuses are not resolved
    # by guessing or choosing the latest indicator.

    pending = active("reported_pending")
    completed = active("reported_completed")

    if pending and completed:

        return result(
            "unknown",
            confidence=0.0,
            reason="Conflicting reported statuses",
        )

    # Restricted requests remain subject to policy.

    restricted = [
        ("third_party_request", "third_party_request"),
        ("release_request", "release_request"),
        ("compensation_request", "compensation_request"),
    ]

    detected = [
        intent
        for indicator, intent in restricted
        if active(indicator)
    ]

    if len(detected) > 1:

        return result(
            "unknown",
            confidence=0.0,
            reason="Multiple restricted requests",
        )

    if detected:

        return result(
            detected[0],
            reason="Restricted request requires policy review",
        )

    # Do not infer fraud from a payment mention,
    # a lost device or a stop-payment request alone.

    scam = active("scam_report")

    candidates = []

    if scam and pending:

        candidates.append(
            ("scam_pending", "A-04")
        )

    if scam and completed:

        candidates.append(
            ("scam_completed", "A-03")
        )

    mappings = [
        ("account_takeover", "account_takeover", "A-05"),
        ("failed_payment", "failed_payment", "A-03"),
        ("merchant_dispute", "merchant_dispute", "A-03"),
        ("history_request", "transaction_history", "A-02"),
        ("contact_change", "contact_change", "A-07"),
    ]

    for indicator, intent, action in mappings:

        if active(indicator):

            candidates.append(
                (intent, action)
            )

    # Multiple possible intents require further review.

    if len(candidates) > 1:

        return None

    if len(candidates) == 1:

        intent, action = candidates[0]

        return result(
            intent,
            action,
            reason="Supported reported incident indicators",
        )

    if (
        active("general_inquiry")
        and not scam
        and not active("payment_mentioned")
        and not active("unauthorised_payment")
        and not active("lost_device")
        and not active("stop_payment_request")
    ):

        return result(
            "general_inquiry",
            "A-01",
            reason="General information request",
        )

    # None means that local classification is
    # insufficient and GenAI fallback is required.

    return None