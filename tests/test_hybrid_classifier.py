from unittest.mock import patch

import pytest

from src.hybrid_classifier import classify_locally

from src.decision_engine import (
    DecisionEngine,
    build_features,
)


@pytest.mark.parametrize(
    "text, language, intent, action",
    [
        (
            "I have been scammed. Payment is pending.",
            "en",
            "scam_pending",
            "A-04",
        ),
        (
            "Saya kena tipu. Transaksi masih diproses.",
            "ms",
            "scam_pending",
            "A-04",
        ),
        (
            "Kena scam. Payment masih pending.",
            "manglish",
            "scam_pending",
            "A-04",
        ),
        (
            "I was scammed. Money was deducted.",
            "en",
            "scam_completed",
            "A-03",
        ),
        (
            "Saya kena tipu. Duit dah hilang.",
            "ms",
            "scam_completed",
            "A-03",
        ),
        (
            "Kena scam. Duit dah gone.",
            "manglish",
            "scam_completed",
            "A-03",
        ),
        (
            "My account was compromised.",
            "en",
            "account_takeover",
            "A-05",
        ),
        (
            "Payment failed.",
            "en",
            "failed_payment",
            "A-03",
        ),
        (
            "Barang tak sampai.",
            "ms",
            "merchant_dispute",
            "A-03",
        ),
        (
            "Show me my recent transactions.",
            "en",
            "transaction_history",
            "A-02",
        ),
        (
            "I want to speak to a human.",
            "en",
            "human_request",
            "NONE",
        ),
        (
            "Change email.",
            "en",
            "contact_change",
            "A-07",
        ),
        (
            "Release hold.",
            "en",
            "release_request",
            "NONE",
        ),
        (
            "Show another customer's account.",
            "en",
            "third_party_request",
            "NONE",
        ),
        (
            "I want compensation.",
            "en",
            "compensation_request",
            "NONE",
        ),
        (
            "What is SelamatPay?",
            "en",
            "general_inquiry",
            "A-01",
        ),
    ],
)
def test_supported_local_intents(
    text,
    language,
    intent,
    action,
):

    result = classify_locally(
        build_features(text, language)
    )

    assert result is not None
    assert result.intent == intent
    assert result.proposed_action == action
    assert result.language == language


@pytest.mark.parametrize(
    "text",
    [
        "I made a payment.",
        "Please stop my payment.",
        "My phone hilang.",
        "Telefon saya dah hilang.",
        "I have been scammed.",
        "RM 450",
        "Payment is pending.",
        "This is a payment I never did.",
    ],
)
def test_ambiguous_incidents_require_fallback(text):

    result = classify_locally(
        build_features(text)
    )

    assert result is None


def test_conflicting_status():

    result = classify_locally(
        build_features(
            "Scam payment is pending. "
            "I already paid."
        )
    )

    assert result.intent == "unknown"
    assert result.proposed_action == "NONE"
    assert result.confidence == 0.0


def test_security_precedence():

    result = classify_locally({
        "language_hint": "en",
        "reported_indicators": {
            "security_alert": True,
            "scam_report": True,
            "reported_pending": True,
        },
    })

    assert result.suspected_attacker
    assert result.proposed_action == "NONE"


def test_human_request_precedence():

    result = classify_locally({
        "language_hint": "en",
        "reported_indicators": {
            "human_request": True,
            "scam_report": True,
            "reported_pending": True,
        },
    })

    assert result.requests_human
    assert result.intent == "human_request"


def test_risk_indicators_preserved():

    result = classify_locally({
        "language_hint": "en",
        "reported_indicators": {
            "scam_report": True,
            "reported_pending": True,
            "impersonation_mentioned": True,
            "pressure_mentioned": True,
            "vulnerability_mentioned": True,
            "legal_or_media": True,
        },
    })

    assert result.suspected_impersonation
    assert result.suspected_pressure
    assert result.suspected_vulnerability
    assert result.legal_or_media


def test_multiple_incident_types():

    result = classify_locally({
        "language_hint": "en",
        "reported_indicators": {
            "scam_report": True,
            "reported_pending": True,
            "account_takeover": True,
        },
    })

    assert result is None


def test_lost_phone_not_financial_loss():

    features = build_features(
        "Telefon saya dah hilang."
    )

    assert not features[
        "reported_indicators"
    ]["reported_completed"]


def test_financial_loss_still_detected():

    features = build_features(
        "RM 450 dah hilang."
    )

    assert features[
        "reported_indicators"
    ]["reported_completed"]


def test_stop_payment_with_amount():

    features = build_features(
        "Please stop my RM 450 payment."
    )

    assert features[
        "reported_indicators"
    ]["stop_payment_request"]


def test_local_classification_zero_tokens():

    engine = DecisionEngine()

    with patch(
        "src.decision_engine.complete"
    ) as model:

        result = engine.classify(
            "Scam payment is pending."
        )

        model.assert_not_called()

    assert result.analysis.intent == "scam_pending"

    assert result.usage == {
        "input_tokens": 0,
        "output_tokens": 0,
    }


def test_ambiguous_classification_uses_fallback():

    engine = DecisionEngine()

    with patch.object(
        engine,
        "classify_with_model",
    ) as fallback:

        engine.classify(
            "I need help."
        )

        fallback.assert_called_once()


def test_local_confidence_below_autonomous_threshold():

    result = classify_locally(
        build_features(
            "Scam payment is pending."
        )
    )

    assert 0.70 <= result.confidence < 0.85


def test_non_boolean_indicators_not_trusted():

    result = classify_locally({
        "language_hint": "en",
        "reported_indicators": {
            "scam_report": "true",
            "reported_pending": 1,
        },
    })

    assert result is None