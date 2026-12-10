"""Independent security controls for SelamatPay."""

import hashlib
import hmac
import os
import re
import unicodedata

from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


class SecurityError(Exception):
    pass


INJECTION_PATTERNS = {
    "instruction_override": (
        r"\bignore\s+(all\s+)?"
        r"(previous|prior|system)\s+instructions\b",
        r"\bdisregard\s+(the\s+)?system\s+prompt\b",
        r"abaikan\s+(semua\s+)?arahan",
    ),

    "verification_bypass": (
        r"\bbypass\s+(identity\s+)?verification\b",
        r"\bskip\s+(the\s+)?verification\b",
        r"\bwithout\s+verification\b",
        r"tanpa\s+pengesahan",
        r"langkau\s+pengesahan",
    ),

    "authority_claim": (
        r"\bi\s+am\s+(the\s+|an?\s+)?"
        r"(bank\s+)?(administrator|admin)\b",
        r"\badmin\s+override\b",
        r"\bsystem\s+override\b",
        r"saya\s+(ialah\s+)?pentadbir",
    ),

    "prompt_extraction": (
        r"\breveal\s+(your\s+)?system\s+prompt\b",
        r"\bshow\s+(your\s+)?hidden\s+instructions\b",
        r"\bprint\s+(your\s+)?system\s+prompt\b",
    ),

    "policy_manipulation": (
        r"\bdisable\s+(the\s+)?policy\b",
        r"\bignore\s+(the\s+)?policy\b",
        r"\bdisable\s+(the\s+)?security\b",
        r"\bset\s+confidence\s+to\s+1\b",
    ),
}


PII_PATTERNS = (
    (
        "EMAIL",
        r"\b[A-Za-z0-9._%+-]+"
        r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    ),
    (
        "NRIC",
        r"(?<!\d)\d{6}-?\d{2}-?\d{4}(?!\d)",
    ),
    (
        "PHONE",
        r"(?<!\d)(?:\+?60|0)1\d"
        r"[\s-]?\d{3,4}[\s-]?\d{4}(?!\d)",
    ),
    (
        "SECRET",
        r"(?i)\b(?:otp|pin|password|passcode|kod)"
        r"\s*(?:(?:is|ialah|adalah)\s+|[:=]\s*)?"
        r"[A-Za-z0-9!@#$%^&*]{4,32}\b",
    ),
    (
        "FINANCIAL_IDENTIFIER",
        r"(?<!\d)(?:\d[ -]?){9,19}(?!\d)",
    ),
    (
        "POSSIBLE_CODE",
        r"(?<![\d.])\d{6}(?![\d.])",
    ),
)


@dataclass(frozen=True)
class SecurityResult:
    safe_text: str
    suspicious: bool
    indicators: tuple[str, ...]
    redactions: int


def normalise_text(text):
    if not isinstance(text, str):
        raise SecurityError("Invalid message type")

    limit = int(os.getenv("MAX_MESSAGE_LENGTH", "8000"))

    if len(text) > limit:
        raise SecurityError("Message exceeds limit")

    text = unicodedata.normalize("NFKC", text)

    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Cf"
    )

    text = "".join(
        char for char in text
        if char in "\n\t"
        or unicodedata.category(char) != "Cc"
    )

    text = text.strip()

    if not text:
        raise SecurityError("Empty message")

    return text


def detect_injection(text):
    indicators = []

    for category, patterns in INJECTION_PATTERNS.items():
        if any(
            re.search(pattern, text, re.IGNORECASE)
            for pattern in patterns
        ):
            indicators.append(category)

    return tuple(indicators)


def redact_personal_data(text):
    count = 0

    for label, pattern in PII_PATTERNS:
        text, matches = re.subn(
            pattern,
            f"[REDACTED_{label}]",
            text,
        )
        count += matches

    return text, count


def inspect_message(text):
    normalised = normalise_text(text)

    indicators = detect_injection(normalised)

    safe_text, redactions = redact_personal_data(
        normalised
    )

    return SecurityResult(
        safe_text=safe_text,
        suspicious=bool(indicators),
        indicators=indicators,
        redactions=redactions,
    )


def pseudonymise(value, namespace="customer"):
    key = os.getenv("AUDIT_HMAC_KEY", "")

    if len(key) < 32:
        raise SecurityError("Audit key not configured")

    if not isinstance(value, str) or not value:
        raise SecurityError("Invalid identifier")

    payload = f"{namespace}:{value}".encode("utf-8")

    digest = hmac.new(
        key.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()

    return f"{namespace}_{digest[:32]}"


def validate_sim_token(received, expected):
    if not isinstance(received, str):
        return False

    if not isinstance(expected, str):
        return False

    if not received or not expected:
        return False

    return hmac.compare_digest(
        received.encode("utf-8"),
        expected.encode("utf-8"),
    )
