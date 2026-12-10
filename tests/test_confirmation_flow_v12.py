"""V12 simulator-compatible investigation tests."""

from threading import RLock
from types import SimpleNamespace

import pytest

import src.confirmation_flow as module

from src.confirmation_flow import (
    ConfirmationFlow,
)

from src.incident_corroboration import (
    corroboration_prompt,
)


def make_session(language="en"):

    session = SimpleNamespace(
        lock=RLock(),
        verified=True,
        closed=False,
        confirmation_attempts=0,
        confirmation_challenge=None,
        corroboration_result=None,
        state="VERIFIED",
        language=language,
        attacker_detected=False,
        risk_factors={},
    )

    def consume():

        challenge = session.confirmation_challenge

        session.confirmation_challenge = None

        return challenge

    session.consume_confirmation_challenge = consume

    return session


@pytest.mark.parametrize(
    "language",
    [
        "en",
        "ms",
        "manglish",
    ],
)
def test_supported_investigation_prompt(
    monkeypatch,
    language,
):

    session = make_session(language)

    flow = ConfirmationFlow()

    challenge = object()

    monkeypatch.setattr(
        flow,
        "can_start",
        lambda session, result: True,
    )

    monkeypatch.setattr(
        module,
        "create_challenge",
        lambda session, evidence: challenge,
    )

    result = SimpleNamespace(
        evidence=object()
    )

    response = flow.start(
        session,
        result,
    )

    assert response.outcome == "CHALLENGE_CREATED"

    assert response.reply == corroboration_prompt(
        language
    )

    assert session.confirmation_challenge is challenge

    assert session.confirmation_attempts == 1

    assert session.state == "CONFIRMING_TRANSACTION"


@pytest.mark.parametrize(
    "message",
    [
        "Hurry up, this is urgent!",
        "Yes",
        "I made the payment",
        "Someone contacted me",
        "They threatened me",
        "Saya yang buat",
        "Dia telefon saya",
        "Dia paksa saya",
        "I transferred RM450",
    ],
)
def test_context_alone_cannot_confirm_transaction(
    message,
):

    session = make_session()

    session.confirmation_challenge = object()

    response = ConfirmationFlow().receive(
        session,
        message,
        fresh_match=None,
    )

    assert response.outcome == "UNCONFIRMED"

    assert response.evidence is None

    assert session.confirmation_challenge is None


def test_pressure_indicator_retained():

    session = make_session()

    session.confirmation_challenge = object()

    response = ConfirmationFlow().receive(
        session,
        "They threatened me",
        fresh_match=None,
    )

    assert response.outcome == "UNCONFIRMED"

    assert session.risk_factors["pressure"] is True


def test_conflicting_recognition_rejected():

    session = make_session()

    session.confirmation_challenge = object()

    response = ConfirmationFlow().receive(
        session,
        "I made the payment. I did not make it.",
        fresh_match=None,
    )

    assert response.outcome == "EVIDENCE_CONFLICT"

    assert response.evidence is None


def test_attacker_rejected():

    session = make_session()

    session.confirmation_challenge = object()

    session.attacker_detected = True

    response = ConfirmationFlow().receive(
        session,
        "Reference: TXN12345",
        fresh_match=None,
    )

    assert response.outcome == "SECURITY_ALERT"

    assert response.evidence is None


def test_missing_challenge_rejected():

    session = make_session()

    response = ConfirmationFlow().receive(
        session,
        "Reference: TXN12345",
        fresh_match=None,
    )

    assert response.outcome == "HANDOVER"


def test_exact_reference_path_preserved(
    monkeypatch,
):

    session = make_session()

    session.confirmation_challenge = object()

    evidence = object()

    def confirm(
        session,
        challenge,
        fresh_match,
        reference,
    ):

        assert reference == "TXN12345"

        return SimpleNamespace(
            confirmed=True,
            conflict=False,
            evidence=evidence,
        )

    monkeypatch.setattr(
        module,
        "confirm_transaction",
        confirm,
    )

    response = ConfirmationFlow().receive(
        session,
        "Reference: TXN12345",
        fresh_match=object(),
    )

    assert response.outcome == "CONFIRMED"

    assert response.evidence is evidence

    assert session.state == "VERIFIED"


def test_reference_mismatch_rejected(
    monkeypatch,
):

    session = make_session()

    session.confirmation_challenge = object()

    monkeypatch.setattr(
        module,
        "confirm_transaction",
        lambda *args: SimpleNamespace(
            confirmed=False,
            conflict=True,
            evidence=None,
        ),
    )

    response = ConfirmationFlow().receive(
        session,
        "Reference: TXN99999",
        fresh_match=object(),
    )

    assert response.outcome == "EVIDENCE_CONFLICT"

    assert response.evidence is None