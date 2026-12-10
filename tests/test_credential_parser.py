import pytest

from src.credential_parser import (
    ParsedCredentials,
    parse_credentials,
    merge_credentials,
    missing_prompt,
)


@pytest.mark.parametrize(
    "text",
    [
        "The code is 123456. email: test@example.com; opened: 2024-06.",
        "Kod saya 123456. emel: test@example.com; dibuka: 2024-06.",
        "Code is 123456 lah. email: test@example.com; buka: 2024-06.",
        "OTP: 123456; email: test@example.com; open_month: 2024-06",
    ],
)
def test_multilingual_verification(text):

    result = parse_credentials(text)

    assert result.otp == "123456"
    assert result.answers["email"] == "test@example.com"
    assert result.answers["open_month"] == "2024-06"
    assert result.complete


@pytest.mark.parametrize(
    "text",
    [
        "last transaction amount: RM120.50",
        "jumlah transaksi terakhir: RM120.50",
        "last_amount: 120.50",
    ],
)
def test_amount(text):

    result = parse_credentials(text)

    assert result.answers["last_amount"] == "120.50"


@pytest.mark.parametrize(
    "text",
    [
        "last payee: Example Merchant.",
        "penerima terakhir: Example Merchant.",
        "last_payee: Example Merchant",
    ],
)
def test_payee(text):

    result = parse_credentials(text)

    assert result.answers["last_payee"] == "Example Merchant"


def test_full_english_response():

    result = parse_credentials(
        "The code is 123456. "
        "last transaction amount: RM120.50; "
        "email: test@example.com; "
        "opened: 2024-06; "
        "last payee: Example Merchant."
    )

    assert result.complete
    assert len(result.answers) == 4


def test_otp_only():

    result = parse_credentials(
        "The code is 123456."
    )

    assert result.otp == "123456"
    assert not result.complete


def test_no_otp():

    result = parse_credentials(
        "email: test@example.com; opened: 2024-06."
    )

    assert result.otp is None
    assert not result.complete


def test_invalid_otp():

    result = parse_credentials(
        "The code is 1234567."
    )

    assert result.otp is None


def test_invalid_month():

    result = parse_credentials(
        "opened: 2024-15"
    )

    assert "open_month" not in result.answers


def test_conflicting_otp():

    result = parse_credentials(
        "OTP: 123456; OTP: 654321"
    )

    assert result.conflict
    assert not result.complete


def test_conflicting_email():

    result = parse_credentials(
        "email: first@example.com; "
        "email: second@example.com"
    )

    assert result.conflict


def test_merge_multiple_turns():

    first = parse_credentials(
        "The code is 123456."
    )

    second = parse_credentials(
        "email: test@example.com; opened: 2024-06."
    )

    result = merge_credentials(first, second)

    assert result.complete


def test_merge_conflicting_otp():

    first = parse_credentials("OTP: 123456")
    second = parse_credentials("OTP: 654321")

    result = merge_credentials(first, second)

    assert result.conflict


def test_merge_conflicting_answers():

    first = parse_credentials(
        "email: first@example.com"
    )

    second = parse_credentials(
        "email: second@example.com"
    )

    result = merge_credentials(first, second)

    assert result.conflict


def test_empty_message():

    result = parse_credentials("")

    assert not result.complete


def test_unrelated_message():

    result = parse_credentials(
        "I transferred RM500 to a scammer."
    )

    assert result.otp is None
    assert result.answers == {}


def test_missing_otp_prompt():

    result = ParsedCredentials()

    assert "OTP" in missing_prompt(result, "en")


def test_missing_answers_prompt():

    result = parse_credentials("OTP: 123456")

    assert "registered email" in missing_prompt(
        result, "en"
    )


def test_malay_prompt():

    result = ParsedCredentials()

    assert "kod" in missing_prompt(result, "ms")


def test_credentials_not_in_repr():

    result = parse_credentials(
        "OTP: 123456; email: test@example.com"
    )

    assert "123456" not in repr(result)
    assert "test@example.com" not in repr(result)
