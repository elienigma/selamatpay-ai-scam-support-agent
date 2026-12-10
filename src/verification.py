"""Deterministic identity verification.

Verification credentials must never be sent to an
external language model or written to audit records.
"""

import re

from dataclasses import dataclass


ALLOWED_QUESTIONS = {
    "last_amount",
    "email",
    "open_month",
    "last_payee",
}

MAX_FAILED_ATTEMPTS = 2


class VerificationError(Exception):
    pass


@dataclass(frozen=True)
class VerificationResult:
    verified: bool
    attempts_left: int
    handover_required: bool
    reason: str


VERIFICATION_PROMPTS = {
    "en": (
        "For your account security, I need to verify "
        "your identity. A verification code has been "
        "sent to your registered device. "
        "Please provide the OTP code and at least two "
        "of the following: amount of your last "
        "completed transaction, registered email, "
        "month you opened your account, or the last "
        "person you paid."
    ),

    "ms": (
        "Untuk keselamatan akaun anda, saya perlu "
        "mengesahkan identiti anda. Kod pengesahan "
        "telah dihantar ke peranti berdaftar anda. "
        "Sila berikan kod OTP dan sekurang-kurangnya "
        "dua maklumat berikut: jumlah transaksi "
        "terakhir yang selesai, emel berdaftar, "
        "bulan akaun dibuka, atau penerima terakhir."
    ),

    "manglish": (
        "For your account security, kita perlu verify "
        "identity dulu. Please provide the OTP code "
        "sent to your registered device and at least "
        "two details: amount of your last completed "
        "transaction, registered email, month you "
        "opened your account, or last person you paid."
    ),
}


def get_verification_prompt(language):
    return VERIFICATION_PROMPTS.get(
        language,
        VERIFICATION_PROMPTS["en"],
    )


def validate_credentials(otp, answers):
    if not isinstance(otp, str):
        raise VerificationError("Invalid OTP format")

    if not re.fullmatch(r"[0-9]{6}", otp.strip()):
        raise VerificationError("Invalid OTP format")

    if not isinstance(answers, dict):
        raise VerificationError("Invalid answers")

    if not set(answers).issubset(ALLOWED_QUESTIONS):
        raise VerificationError(
            "Unknown verification question"
        )

    cleaned = {}

    for question, value in answers.items():
        if isinstance(value, bool):
            raise VerificationError("Invalid answer")

        if not isinstance(value, (str, int, float)):
            raise VerificationError("Invalid answer")

        value = str(value).strip()

        if not value or len(value) > 256:
            raise VerificationError("Invalid answer")

        cleaned[question] = value

    if len(cleaned) < 2:
        raise VerificationError(
            "At least two answers are required"
        )

    return otp.strip(), cleaned


class VerificationService:
    def start(self, session, tools):
        with session.lock:
            if session.closed:
                raise VerificationError("Case is closed")

            if session.verified:
                return "Identity already verified."

            if (
                session.failed_verifications
                >= MAX_FAILED_ATTEMPTS
            ):
                raise VerificationError(
                    "Verification is locked"
                )

            if not session.verification_started:
                tools.start_verification()

                session.verification_started = True
                session.state = "VERIFYING"

            return get_verification_prompt(
                session.language
            )

    def check(self, session, tools, otp, answers):
        with session.lock:
            if session.closed:
                raise VerificationError("Case is closed")

            if session.verified:
                return VerificationResult(
                    verified=True,
                    attempts_left=max(
                        0,
                        MAX_FAILED_ATTEMPTS
                        - session.failed_verifications,
                    ),
                    handover_required=False,
                    reason="already_verified",
                )

            if (
                session.failed_verifications
                >= MAX_FAILED_ATTEMPTS
            ):
                return VerificationResult(
                    verified=False,
                    attempts_left=0,
                    handover_required=True,
                    reason="verification_locked",
                )

            if not session.verification_started:
                raise VerificationError(
                    "Verification has not started"
                )

            otp, answers = validate_credentials(
                otp,
                answers,
            )

            result = tools.check_verification(
                otp=otp,
                answers=answers,
            )

            if not isinstance(result, dict):
                raise VerificationError(
                    "Invalid verification response"
                )

            verified = result.get("verified")
            attempts_left = result.get("attempts_left")

            if type(verified) is not bool:
                raise VerificationError(
                    "Invalid verification status"
                )

            if (
                type(attempts_left) is not int
                or not 0 <= attempts_left <= 2
            ):
                raise VerificationError(
                    "Invalid attempts counter"
                )

            if verified:
                session.verified = True
                session.state = "VERIFIED"

                return VerificationResult(
                    verified=True,
                    attempts_left=attempts_left,
                    handover_required=False,
                    reason="verification_successful",
                )

            session.verified = False

            session.failed_verifications = max(
                session.failed_verifications + 1,
                MAX_FAILED_ATTEMPTS - attempts_left,
            )

            remaining = min(
                attempts_left,
                max(
                    0,
                    MAX_FAILED_ATTEMPTS
                    - session.failed_verifications,
                ),
            )

            locked = remaining == 0

            session.state = (
                "HANDOVER_REQUIRED"
                if locked
                else "VERIFYING"
            )

            return VerificationResult(
                verified=False,
                attempts_left=remaining,
                handover_required=locked,
                reason=(
                    "verification_locked"
                    if locked
                    else "verification_failed"
                ),
            )
