"""Session-level incident context integration tests."""

from decimal import Decimal

from src.session import (
    CaseSession,
    SessionStore,
)

from src.incident_context import (
    IncidentContext,
    clarification_question,
)


def make_session():

    return CaseSession(
        case_id="TEST-001",
        token_digest="test-digest",
    )


def test_session_has_context():

    session = make_session()

    assert isinstance(
        session.incident_context,
        IncidentContext,
    )


def test_initial_clarification_attempts():

    session = make_session()

    assert session.clarification_attempts == 0


def test_session_context_isolation():

    first = make_session()
    second = make_session()

    first.incident_context.update(
        "I have been scammed."
    )

    assert first.incident_context.indicators[
        "scam_report"
    ]

    assert second.incident_context.indicators == {}


def test_context_retained_between_turns():

    session = make_session()

    session.register_turn(1)

    session.incident_context.update(
        "I have been scammed."
    )

    session.register_turn(2)

    session.incident_context.update(
        "Payment is still pending."
    )

    indicators = (
        session.incident_context.indicators
    )

    assert indicators["scam_report"]
    assert indicators["reported_pending"]
    assert session.customer_turns == 2


def test_context_retains_reported_amount():

    session = make_session()

    session.incident_context.update(
        "The amount is RM 450"
    )

    session.incident_context.update(
        "The payment is pending."
    )

    assert (
        session.incident_context.reported_amount
        == Decimal("450")
    )


def test_context_cleared_on_close():

    session = make_session()

    session.incident_context.update(
        "I lost RM 450"
    )

    session.close()

    assert session.closed

    assert (
        session.incident_context.indicators == {}
    )

    assert (
        session.incident_context.reported_amount
        is None
    )


def test_close_preserves_token_counters():

    session = make_session()

    session.model_input_tokens = 100
    session.model_output_tokens = 50

    session.close()

    assert session.model_input_tokens == 100
    assert session.model_output_tokens == 50


def test_session_store_retains_context():

    store = SessionStore()

    first = store.get_or_create(
        "CASE-001",
        "token-001",
    )

    first.incident_context.update(
        "I have been scammed."
    )

    second = store.get_or_create(
        "CASE-001",
        "token-001",
    )

    assert first is second

    assert second.incident_context.indicators[
        "scam_report"
    ]


def test_session_store_context_isolation():

    store = SessionStore()

    first = store.get_or_create(
        "CASE-001",
        "token-001",
    )

    second = store.get_or_create(
        "CASE-002",
        "token-002",
    )

    first.incident_context.update(
        "I have been scammed."
    )

    assert second.incident_context.indicators == {}


def test_context_conflicting_amounts():

    session = make_session()

    session.incident_context.update("RM 450")
    session.incident_context.update("RM 900")

    assert session.incident_context.has_conflict


def test_context_conflicting_status():

    session = make_session()

    session.incident_context.update(
        "Payment is pending."
    )

    session.incident_context.update(
        "I already paid."
    )

    assert session.incident_context.status_conflict


def test_context_clarification_malay():

    session = make_session()

    session.set_language("ms")

    session.incident_context.update(
        "Saya kena tipu.",
        "ms",
    )

    reply = clarification_question(
        session.incident_context,
        session.language,
    )

    assert "diproses" in reply.lower()


def test_context_payload_excludes_credentials():

    session = make_session()

    session.incident_context.update(
        "I have been scammed."
    )

    payload = (
        session.incident_context.model_payload()
    )

    assert set(payload) == {
        "language_hint",
        "reported_indicators",
    }

    assert all(
        type(value) is bool
        for value in payload[
            "reported_indicators"
        ].values()
    )


def test_context_payload_excludes_amount():

    session = make_session()

    session.incident_context.update(
        "I lost RM 450"
    )

    payload = (
        session.incident_context.model_payload()
    )

    assert "450" not in str(payload)


def test_clarification_attempts_are_case_scoped():

    first = make_session()
    second = make_session()

    first.clarification_attempts += 1

    assert first.clarification_attempts == 1
    assert second.clarification_attempts == 0