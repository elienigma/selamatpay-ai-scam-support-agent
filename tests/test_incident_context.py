import pytest

from decimal import Decimal

from src.incident_context import (
    IncidentContext,
    clarification_question,
)

from src.decision_engine import build_features


def test_initial_context():

    context = IncidentContext()

    assert context.indicators == {}
    assert context.reported_amount is None
    assert context.messages_processed == 0
    assert not context.has_conflict


def test_accumulate_scam_and_pending():

    context = IncidentContext()

    context.update("I have been scammed.")
    context.update("The payment is still pending.")

    assert context.indicators["scam_report"]
    assert context.indicators["reported_pending"]


def test_accumulate_amount():

    context = IncidentContext()

    context.update("I have been scammed.")
    context.update("The amount is RM 450")

    assert context.reported_amount == Decimal("450")


def test_same_amount_not_conflicting():

    context = IncidentContext()

    context.update("RM 450")
    context.update("RM 450")

    assert not context.amount_conflict


def test_different_amount_conflict():

    context = IncidentContext()

    context.update("RM 450")
    context.update("RM 900")

    assert context.amount_conflict
    assert context.has_conflict


def test_pending_completed_conflict():

    context = IncidentContext()

    context.update("Payment is pending.")
    context.update("I already paid.")

    assert context.status_conflict
    assert context.has_conflict


def test_risk_indicator_retained():

    context = IncidentContext()

    context.update("Someone threatened me.")
    context.update("The payment is pending.")

    assert context.indicators["pressure_mentioned"]


def test_context_message_count():

    context = IncidentContext()

    context.update("Help me.")
    context.update("I have been scammed.")

    assert context.messages_processed == 2


def test_payload_contains_no_email():

    context = IncidentContext()

    context.update(
        "My email is demo@example.com. "
        "I have been scammed."
    )

    assert "demo@example.com" not in str(
        context.model_payload()
    )


def test_payload_excludes_amount():

    context = IncidentContext()

    context.update("I lost RM 450")

    assert "450" not in str(
        context.model_payload()
    )


def test_context_isolation():

    first = IncidentContext()
    second = IncidentContext()

    first.update("I have been scammed.")

    assert second.indicators == {}


def test_context_clear():

    context = IncidentContext()

    context.update("I lost RM 450")
    context.clear()

    assert context.indicators == {}
    assert context.reported_amount is None
    assert context.messages_processed == 0
    assert not context.has_conflict


@pytest.mark.parametrize(
    "text,language,feature",
    [
        (
            "RM 450 is already gone.",
            "en",
            "reported_completed",
        ),
        (
            "RM 450 dah hilang.",
            "ms",
            "reported_completed",
        ),
        (
            "Duit dah gone.",
            "manglish",
            "reported_completed",
        ),
        (
            "The money was deducted.",
            "en",
            "reported_completed",
        ),
        (
            "This is a payment I never did.",
            "en",
            "unauthorised_payment",
        ),
        (
            "Saya tak buat bayaran.",
            "ms",
            "unauthorised_payment",
        ),
        (
            "Please stop my payment.",
            "en",
            "stop_payment_request",
        ),
        (
            "My phone hilang.",
            "manglish",
            "lost_device",
        ),
        (
            "Telefon saya hilang.",
            "ms",
            "lost_device",
        ),
        (
            "Show me my recent transactions.",
            "en",
            "history_request",
        ),
        (
            "Saya nak bercakap dengan manusia.",
            "ms",
            "human_request",
        ),
    ],
)
def test_additional_features(
    text,
    language,
    feature,
):

    result = build_features(
        text,
        language,
    )

    assert result[
        "reported_indicators"
    ][feature]


def test_lost_device_not_confirmed_takeover():

    indicators = build_features(
        "My phone hilang."
    )["reported_indicators"]

    assert indicators["lost_device"]
    assert not indicators["account_takeover"]


def test_stop_payment_not_confirmed_scam():

    indicators = build_features(
        "Please stop my payment."
    )["reported_indicators"]

    assert indicators["stop_payment_request"]
    assert not indicators["scam_report"]


def test_status_clarification():

    context = IncidentContext()

    context.update("I have been scammed.")

    reply = clarification_question(context)

    assert "pending" in reply.lower()


def test_amount_clarification():

    context = IncidentContext()

    context.update(
        "I have been scammed. Payment pending."
    )

    reply = clarification_question(context)

    assert "how much" in reply.lower()


def test_recognition_clarification():

    context = IncidentContext()

    context.update("I made a payment of RM 450")

    reply = clarification_question(context)

    assert "recognise" in reply.lower()


def test_malay_clarification():

    context = IncidentContext()

    context.update("Saya kena tipu.", "ms")

    reply = clarification_question(
        context,
        "ms",
    )

    assert "diproses" in reply.lower()


def test_manglish_clarification():

    context = IncidentContext()

    context.update(
        "I kena scam lah.",
        "manglish",
    )

    reply = clarification_question(
        context,
        "manglish",
    )

    assert "duit dah keluar" in reply.lower()
