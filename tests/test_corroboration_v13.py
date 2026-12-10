"""V13 customer corroboration regression tests."""

import pytest

from src.incident_corroboration import (
    analyse_corroboration,
)


def test_actual_simulator_response():

    result = analyse_corroboration(
        "No, I did not agree to that. "
        "Please stop it. Nobody called me. "
        "I found the seller online by myself. "
        "No, nobody rushed me."
    )

    assert result.authorisation_disputed is True
    assert result.stop_requested is True
    assert result.contacted is False
    assert result.pressured is False
    assert result.recognised_payment is None
    assert result.conflict is False


@pytest.mark.parametrize(
    "message",
    [
        "I did not agree to that",
        "I didn't agree",
        "I didn\u2019t agree",
        "I never agreed",
        "I did not consent",
        "Saya tidak bersetuju",
        "Saya tak setuju",
        "Saya tak benarkan",
        "I never agree",
    ],
)
def test_authorisation_disputed(message):

    result = analyse_corroboration(message)

    assert result.authorisation_disputed is True


@pytest.mark.parametrize(
    "message",
    [
        "Please stop it",
        "Please stop my payment",
        "Please stop this transfer",
        "Stop the transaction",
        "Please cancel it",
        "Tolong hentikan",
        "Tolong batalkan",
        "Stop payment",
        "Stop transfer",
    ],
)
def test_stop_requested(message):

    result = analyse_corroboration(message)

    assert result.stop_requested is True


@pytest.mark.parametrize(
    "message",
    [
        "Nobody rushed me",
        "No one rushed me",
        "They did not rush me",
        "They didn't rush me",
        "Nobody threatened me",
        "Tiada siapa desak saya",
        "Tak ada orang paksa saya",
    ],
)
def test_negative_pressure(message):

    result = analyse_corroboration(message)

    assert result.pressured is False


@pytest.mark.parametrize(
    "message",
    [
        "Nobody called me",
        "Nobody contacted me",
        "No one messaged me",
        "Nobody messaged me",
    ],
)
def test_negative_contact(message):

    result = analyse_corroboration(message)

    assert result.contacted is False


def test_disputed_consent_not_recognition():

    result = analyse_corroboration(
        "I did not agree to that"
    )

    assert result.authorisation_disputed is True
    assert result.recognised_payment is None


def test_stop_request_not_pressure():

    result = analyse_corroboration(
        "Please stop it"
    )

    assert result.stop_requested is True
    assert result.pressured is None


def test_urgency_not_coercion():

    result = analyse_corroboration(
        "Hurry up, this is urgent!"
    )

    assert result.pressured is None
    assert result.conflict is False


def test_conflicting_pressure():

    result = analyse_corroboration(
        "They rushed me. Nobody rushed me."
    )

    assert result.conflict is True
    assert result.pressured is None


def test_conflicting_contact():

    result = analyse_corroboration(
        "Someone called me. Nobody called me."
    )

    assert result.conflict is True
    assert result.contacted is None


def test_no_invented_indicators():

    result = analyse_corroboration(
        "Thank you for your help"
    )

    assert result.authorisation_disputed is False
    assert result.stop_requested is False
    assert result.recognised_payment is None
    assert result.contacted is None
    assert result.pressured is None
    assert result.conflict is False