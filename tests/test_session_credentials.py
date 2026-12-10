from time import monotonic

from src.session import SessionStore

from src.credential_parser import (
    parse_credentials,
    merge_credentials,
)


def make_session():

    return SessionStore().get_or_create(
        "test-case",
        "test-token",
        "en",
    )


def test_initial_credentials_empty():

    session = make_session()

    assert session.verification_credentials.otp is None
    assert session.verification_credentials.answers == {}


def test_accumulate_credentials():

    session = make_session()

    first = parse_credentials(
        "The code is 123456."
    )

    second = parse_credentials(
        "email: test@example.com; opened: 2024-06."
    )

    session.verification_credentials = merge_credentials(
        first,
        second,
    )

    assert session.verification_credentials.complete


def test_clear_credentials():

    session = make_session()

    session.verification_credentials = parse_credentials(
        "OTP: 123456; email: test@example.com"
    )

    session.verification_updated_at = monotonic()

    session.clear_credentials()

    assert session.verification_credentials.otp is None
    assert session.verification_credentials.answers == {}
    assert session.verification_updated_at == 0.0


def test_close_clears_credentials():

    session = make_session()

    session.verification_credentials = parse_credentials(
        "OTP: 123456"
    )

    session.close()

    assert session.closed
    assert session.verification_credentials.otp is None


def test_expired_credentials_cleared():

    session = make_session()

    session.verification_credentials = parse_credentials(
        "OTP: 123456"
    )

    session.verification_updated_at = monotonic() - 121

    assert session.expire_credentials()
    assert session.verification_credentials.otp is None


def test_fresh_credentials_retained():

    session = make_session()

    session.verification_credentials = parse_credentials(
        "OTP: 123456"
    )

    session.verification_updated_at = monotonic()

    assert not session.expire_credentials()
    assert session.verification_credentials.otp == "123456"


def test_credentials_isolated_between_cases():

    store = SessionStore()

    first = store.get_or_create(
        "case-1", "token-1"
    )

    second = store.get_or_create(
        "case-2", "token-2"
    )

    first.verification_credentials = parse_credentials(
        "OTP: 123456"
    )

    assert second.verification_credentials.otp is None


def test_credentials_hidden_from_repr():

    session = make_session()

    session.verification_credentials = parse_credentials(
        "OTP: 123456; email: test@example.com"
    )

    assert "123456" not in repr(session)
    assert "test@example.com" not in repr(session)
