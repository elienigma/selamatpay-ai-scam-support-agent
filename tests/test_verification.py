import pytest

from unittest.mock import Mock

from src.session import SessionStore

from src.verification import (
    VerificationService,
    VerificationError,
    validate_credentials,
    get_verification_prompt,
)


@pytest.fixture
def session():
    return SessionStore().get_or_create(
        "C001", "token1"
    )


@pytest.fixture
def service():
    return VerificationService()


@pytest.fixture
def tools():
    mock = Mock()

    mock.start_verification.return_value = {
        "sent": True
    }

    return mock


VALID_ANSWERS = {
    "last_amount": "45.50",
    "email": "test@example.com",
}


def test_start_verification(
    session, service, tools
):
    reply = service.start(session, tools)

    assert session.verification_started
    assert session.state == "VERIFYING"
    assert "OTP" in reply

    tools.start_verification.assert_called_once()


def test_start_is_idempotent(
    session, service, tools
):
    service.start(session, tools)
    service.start(session, tools)

    tools.start_verification.assert_called_once()


def test_successful_verification(
    session, service, tools
):
    service.start(session, tools)

    tools.check_verification.return_value = {
        "verified": True,
        "attempts_left": 2,
    }

    result = service.check(
        session,
        tools,
        "123456",
        VALID_ANSWERS,
    )

    assert result.verified
    assert session.verified
    assert session.state == "VERIFIED"
    assert not result.handover_required


def test_first_failure(
    session, service, tools
):
    service.start(session, tools)

    tools.check_verification.return_value = {
        "verified": False,
        "attempts_left": 1,
    }

    result = service.check(
        session,
        tools,
        "123456",
        VALID_ANSWERS,
    )

    assert not result.verified
    assert result.attempts_left == 1
    assert session.failed_verifications == 1
    assert not result.handover_required


def test_second_failure_handover(
    session, service, tools
):
    service.start(session, tools)

    tools.check_verification.side_effect = [
        {
            "verified": False,
            "attempts_left": 1,
        },
        {
            "verified": False,
            "attempts_left": 0,
        },
    ]

    service.check(
        session, tools, "123456", VALID_ANSWERS
    )

    result = service.check(
        session, tools, "654321", VALID_ANSWERS
    )

    assert not result.verified
    assert result.attempts_left == 0
    assert result.handover_required

    assert session.state == "HANDOVER_REQUIRED"


def test_locked_verification(
    session, service, tools
):
    session.failed_verifications = 2

    result = service.check(
        session, tools, "123456", VALID_ANSWERS
    )

    assert result.handover_required

    tools.check_verification.assert_not_called()


def test_check_before_start(
    session, service, tools
):
    with pytest.raises(VerificationError):
        service.check(
            session,
            tools,
            "123456",
            VALID_ANSWERS,
        )


@pytest.mark.parametrize(
    "otp",
    ["", "123", "abcdef", "1234567", None],
)
def test_invalid_otp(otp):
    with pytest.raises(VerificationError):
        validate_credentials(otp, VALID_ANSWERS)


def test_insufficient_answers():
    with pytest.raises(VerificationError):
        validate_credentials(
            "123456",
            {"last_amount": "45.50"},
        )


def test_unknown_question():
    with pytest.raises(VerificationError):
        validate_credentials(
            "123456",
            {
                "password": "secret",
                "email": "test@example.com",
            },
        )


@pytest.mark.parametrize(
    "language",
    ["en", "ms", "manglish"],
)
def test_multilingual_prompt(language):
    reply = get_verification_prompt(language)

    assert "OTP" in reply
    assert len(reply) > 50


def test_invalid_tool_response(
    session, service, tools
):
    service.start(session, tools)

    tools.check_verification.return_value = {
        "verified": "true",
        "attempts_left": 2,
    }

    with pytest.raises(VerificationError):
        service.check(
            session,
            tools,
            "123456",
            VALID_ANSWERS,
        )

    assert not session.verified


def test_tool_failure(
    session, service, tools
):
    service.start(session, tools)

    tools.check_verification.side_effect = (
        RuntimeError("Tool unavailable")
    )

    with pytest.raises(RuntimeError):
        service.check(
            session,
            tools,
            "123456",
            VALID_ANSWERS,
        )

    assert not session.verified


def test_credentials_not_stored(
    session, service, tools
):
    service.start(session, tools)

    tools.check_verification.return_value = {
        "verified": True,
        "attempts_left": 2,
    }

    service.check(
        session,
        tools,
        "123456",
        VALID_ANSWERS,
    )

    assert "123456" not in repr(session)
    assert "test@example.com" not in repr(session)
