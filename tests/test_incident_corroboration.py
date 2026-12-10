import pytest

from src.incident_corroboration import (
    analyse_corroboration,
    corroboration_prompt,
)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("I made the payment", True),
        ("I sent the money", True),
        ("I recognise the payment", True),
        ("Saya yang buat", True),
        ("Saya sendiri yang transfer", True),
        ("Aku yang transfer", True),
        ("I did not make this payment", False),
        ("I never made this transfer", False),
        ("I don't recognise it", False),
        ("Not my payment", False),
        ("Bukan saya", False),
        ("Saya tak buat", False),
        ("I no do", False),
        ("Yes", None),
        ("No", None),
        ("Ya", None),
        ("RM450", None),
    ],
)
def test_recognition(text, expected):

    result = analyse_corroboration(text)

    assert result.recognised_payment is expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Someone contacted me", True),
        ("They called me", True),
        ("Someone messaged me", True),
        ("Dia telefon saya", True),
        ("Dia call saya", True),
        ("Nobody contacted me", False),
        ("No one called me", False),
        ("Tak ada orang call", False),
        ("Hello", None),
    ],
)
def test_contact(text, expected):

    result = analyse_corroboration(text)

    assert result.contacted is expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("They rushed me", True),
        ("They threatened me", True),
        ("They pressured me", True),
        ("Dia ugut saya", True),
        ("Dia paksa saya", True),
        ("They rush me", True),
        ("They did not pressure me", False),
        ("Nobody pressured me", False),
        ("Saya tidak diugut", False),
        ("Saya tak kena paksa", False),
        ("Hello", None),
    ],
)
def test_pressure(text, expected):

    result = analyse_corroboration(text)

    assert result.pressured is expected


def test_multiple_indicators():

    result = analyse_corroboration(
        "I made the payment. "
        "They called me. "
        "They threatened me."
    )

    assert result.recognised_payment is True
    assert result.contacted is True
    assert result.pressured is True
    assert result.conflict is False


def test_recognition_conflict():

    result = analyse_corroboration(
        "I made the payment. "
        "I did not make this payment."
    )

    assert result.conflict is True
    assert result.recognised_payment is None


def test_contact_conflict():

    result = analyse_corroboration(
        "They called me. "
        "Nobody called me."
    )

    assert result.conflict is True


def test_pressure_conflict():

    result = analyse_corroboration(
        "They pressured me. "
        "Nobody pressured me."
    )

    assert result.conflict is True


def test_invalid_input():

    result = analyse_corroboration(None)

    assert result.recognised_payment is None
    assert result.contacted is None
    assert result.pressured is None


def test_oversized_input():

    result = analyse_corroboration(
        "x" * 8001
    )

    assert result.conflict is True


def test_no_transaction_confirmation():

    result = analyse_corroboration(
        "I made the payment. "
        "They threatened me."
    )

    assert not hasattr(result, "confirmed")
    assert not hasattr(result, "transaction_id")


@pytest.mark.parametrize(
    "language",
    ["en", "ms", "manglish"],
)
def test_prompt(language):

    prompt = corroboration_prompt(language)

    assert isinstance(prompt, str)
    assert len(prompt) > 30


def test_english_documented_triggers():

    prompt = corroboration_prompt("en").lower()

    assert "did you make this yourself" in prompt
    assert "did anyone contact you" in prompt
    assert "did they rush or threaten you" in prompt


def test_malay_documented_triggers():

    prompt = corroboration_prompt("ms").lower()

    assert "adakah anda" in prompt
    assert "siapa yang suruh" in prompt
    assert "desak" in prompt
    assert "ugut" in prompt


def test_unknown_language_fallback():

    assert (
        corroboration_prompt("unknown")
        == corroboration_prompt("en")
    )