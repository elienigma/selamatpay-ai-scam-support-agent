"""Local credential extraction for the SelamatPay simulator.

Credentials must never be logged or sent to an external model.
"""

import re
import unicodedata

from dataclasses import dataclass, field


OTP_PATTERN = re.compile(
    r"\b(?:otp(?:\s+code)?|code|kod(?:nya)?)"
    r"\s*"
    r"(?:(?:is|saya|ialah|adalah|my|ni|tu|"
    r"ini|itu|dia|anda|pengesahan|"
    r"nombor|ialahnya|adalahnya)\b\s*){0,3}"
    r"[:=]?\s*"
    r"([0-9]{6})(?![0-9A-Za-z])",
    re.IGNORECASE,
)

EMAIL_PATTERN = re.compile(
    r"\b(?:registered\s+email|email|emel)"
    r"\s*[:=]\s*"
    r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+"
    r"\.[A-Za-z]{2,})",
    re.IGNORECASE,
)

AMOUNT_PATTERN = re.compile(
    r"\b(?:last_amount|last transaction amount|"
    r"amount of your last transaction|"
    r"jumlah transaksi terakhir)"
    r"\s*[:=]\s*(?:RM|MYR)?\s*"
    r"([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)"
    r"(?![0-9,])",
    re.IGNORECASE,
)

MONTH_PATTERN = re.compile(
    r"\b(?:open_month|opened|dibuka|buka|"
    r"opening month|account opening month|"
    r"bulan akaun dibuka|bulan dibuka|"
    r"account opened|bulan buka|"
    r"opened month|since|sejak)"
    r"\s*[:=]\s*"
    r"([0-9]{4}-(?:0[1-9]|1[0-2]))"
    r"(?!\d)",
    re.IGNORECASE,
)

PAYEE_PATTERN = re.compile(
    r"\b(?:last_payee|last payee|"
    r"last person you paid|penerima terakhir)"
    r"\s*[:=]\s*([^;\r\n]{1,150})",
    re.IGNORECASE,
)


@dataclass
class ParsedCredentials:
    otp: str | None = field(
        default=None, repr=False
    )

    answers: dict = field(
        default_factory=dict, repr=False
    )

    conflict: bool = False

    @property
    def complete(self):
        return (
            not self.conflict
            and self.otp is not None
            and len(self.answers) >= 2
        )


def parse_credentials(text):

    result = ParsedCredentials()

    if not isinstance(text, str):
        return result

    if len(text) > 8000:
        return result

    text = unicodedata.normalize("NFKC", text)

    codes = set(OTP_PATTERN.findall(text))

    if len(codes) > 1:
        result.conflict = True
        return result

    if codes:
        result.otp = next(iter(codes))

    patterns = {
        "email": EMAIL_PATTERN,
        "last_amount": AMOUNT_PATTERN,
        "open_month": MONTH_PATTERN,
        "last_payee": PAYEE_PATTERN,
    }

    for key, pattern in patterns.items():

        values = set()

        for match in pattern.findall(text):

            value = match.strip()

            if key == "last_amount":
                value = value.replace(",", "")

            elif key == "last_payee":
                value = value.rstrip(".").strip()

            if value:
                values.add(value)

        if len(values) > 1:
            result.conflict = True
            return result

        if values:
            result.answers[key] = next(iter(values))

    return result


def merge_credentials(previous, incoming):

    if previous.conflict or incoming.conflict:
        return ParsedCredentials(conflict=True)

    if (
        previous.otp
        and incoming.otp
        and previous.otp != incoming.otp
    ):
        return ParsedCredentials(conflict=True)

    answers = dict(previous.answers)

    for key, value in incoming.answers.items():

        if key in answers and answers[key] != value:
            return ParsedCredentials(conflict=True)

        answers[key] = value

    return ParsedCredentials(
        otp=incoming.otp or previous.otp,
        answers=answers,
    )


def missing_prompt(credentials, language="en"):

    if not credentials.otp:

        return {
            "en": "Please send the verification code (OTP).",
            "ms": "Sila berikan kod pengesahan OTP.",
            "manglish": "Please provide your verification code OTP dulu.",
        }.get(language, "Please send the verification code.")

    questions = {
        "en": {
            "email": "your registered email",
            "last_amount": "amount of your last transaction",
            "open_month": "month you opened your account",
            "last_payee": "last person you paid",
        },
        "ms": {
            "email": "emel berdaftar",
            "last_amount": "jumlah transaksi terakhir",
            "open_month": "bulan akaun dibuka",
            "last_payee": "penerima terakhir",
        },
        "manglish": {
            "email": "your registered email",
            "last_amount": "amount of your last transaction",
            "open_month": "month you opened your account",
            "last_payee": "last person you paid",
        },
    }

    available = questions.get(
        language, questions["en"]
    )

    required = max(0, 2 - len(credentials.answers))

    missing = [
        description
        for key, description in available.items()
        if key not in credentials.answers
    ][:required]

    prefix = (
        "Sila berikan "
        if language == "ms"
        else "Please provide "
    )

    return prefix + "; ".join(missing) + "."
