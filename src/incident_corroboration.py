"""V13 multilingual incident corroboration."""

import re

from dataclasses import dataclass
from unicodedata import normalize

from src.transaction_confirmation import confirmation_prompt


@dataclass(frozen=True)
class CorroborationResult:

    recognised_payment: bool | None = None
    contacted: bool | None = None
    pressured: bool | None = None
    conflict: bool = False

    authorisation_disputed: bool = False
    stop_requested: bool = False


RECOGNITION_POSITIVE = (
    r"\bi made (?:it|the payment|the transfer)\b",
    r"\bi did (?:it|the payment|the transfer)\b",
    r"\bi sent (?:it|the money)\b",
    r"\bi recognise (?:it|the payment)\b",
    r"\bi recognize (?:it|the payment)\b",
    r"\bsaya yang buat\b",
    r"\bsaya sendiri yang buat\b",
    r"\bsaya yang hantar\b",
    r"\bsaya sendiri yang transfer\b",
    r"\baku yang transfer\b",
)


RECOGNITION_NEGATIVE = (
    r"\bi did not make\b",
    r"\bi didn't make\b",
    r"\bi never made\b",
    r"\bi did not authorise\b",
    r"\bi did not authorize\b",
    r"\bi don't recognise\b",
    r"\bi don't recognize\b",
    r"\bnot my payment\b",
    r"\bnot me\b",
    r"\bsaya tidak buat\b",
    r"\bsaya tak buat\b",
    r"\bbukan saya\b",
    r"\bsaya tidak kenal\b",
    r"\bsaya tak kenal\b",
    r"\bi no do\b",
)


AUTHORISATION_DISPUTED = (
    r"\bi did not agree\b",
    r"\bi didn't agree\b",
    r"\bi never agreed\b",
    r"\bi did not consent\b",
    r"\bi didn't consent\b",
    r"\bi did not authorise\b",
    r"\bi did not authorize\b",
    r"\bsaya tidak bersetuju\b",
    r"\bsaya tak setuju\b",
    r"\bsaya tidak benarkan\b",
    r"\bsaya tak benarkan\b",
    r"\bi never agree\b",
)


STOP_REQUESTED = (
    r"\bplease stop it\b",
    r"\bplease stop (?:the|my|this) "
    r"(?:payment|transfer|transaction)\b",
    r"\bstop (?:this|the) "
    r"(?:payment|transfer|transaction)\b",
    r"\bplease cancel (?:it|the payment)\b",
    r"\btolong hentikan\b",
    r"\btolong batalkan\b",
    r"\bstop payment\b",
    r"\bstop transfer\b",
)


CONTACT_POSITIVE = (
    r"\bsomeone contacted me\b",
    r"\bsomeone called me\b",
    r"\bthey called me\b",
    r"\bthey contacted me\b",
    r"\bsomeone messaged me\b",
    r"\bthey messaged me\b",
    r"\bada orang hubungi saya\b",
    r"\bada orang telefon saya\b",
    r"\bmereka hubungi saya\b",
    r"\bdia telefon saya\b",
    r"\bdia call saya\b",
    r"\bthey call me\b",
)


CONTACT_NEGATIVE = (
    r"\bnobody contacted me\b",
    r"\bno one contacted me\b",
    r"\bnobody called me\b",
    r"\bno one called me\b",
    r"\bnobody messaged me\b",
    r"\bno one messaged me\b",
    r"\btiada siapa hubungi saya\b",
    r"\btak ada orang telefon\b",
    r"\btak ada orang call\b",
)


PRESSURE_POSITIVE = (
    r"\bthey rushed me\b",
    r"\bthey threatened me\b",
    r"\bthey pressured me\b",
    r"\bthey forced me\b",
    r"\bi was threatened\b",
    r"\bi was pressured\b",
    r"\bmereka ugut saya\b",
    r"\bmereka desak saya\b",
    r"\bdia ugut saya\b",
    r"\bdia paksa saya\b",
    r"\bdia desak saya\b",
    r"\bthey rush me\b",
    r"\bthey force me\b",
)


PRESSURE_NEGATIVE = (
    r"\bthey did not pressure me\b",
    r"\bthey didn't pressure me\b",
    r"\bnobody pressured me\b",
    r"\bno one threatened me\b",
    r"\bnobody threatened me\b",
    r"\bnobody rushed me\b",
    r"\bno one rushed me\b",
    r"\bthey did not rush me\b",
    r"\bthey didn't rush me\b",
    r"\bsaya tidak diugut\b",
    r"\bsaya tidak dipaksa\b",
    r"\bsaya tak kena ugut\b",
    r"\bsaya tak kena paksa\b",
    r"\btiada siapa desak saya\b",
    r"\btak ada orang paksa saya\b",
)


def detect_indicator(text, positive, negative):

    detected_positive = any(
        re.search(pattern, text)
        for pattern in positive
    )

    detected_negative = any(
        re.search(pattern, text)
        for pattern in negative
    )

    if detected_positive and detected_negative:
        return None, True

    if detected_positive:
        return True, False

    if detected_negative:
        return False, False

    return None, False


def analyse_corroboration(text):

    if not isinstance(text, str):
        return CorroborationResult()

    if len(text) > 8000:
        return CorroborationResult(
            conflict=True
        )

    text = normalize(
        "NFKC",
        text,
    ).lower()

    text = text.replace("\u2019", "'")
    text = text.replace("\u2018", "'")

    recognised, recognition_conflict = (
        detect_indicator(
            text,
            RECOGNITION_POSITIVE,
            RECOGNITION_NEGATIVE,
        )
    )

    contacted, contact_conflict = (
        detect_indicator(
            text,
            CONTACT_POSITIVE,
            CONTACT_NEGATIVE,
        )
    )

    pressured, pressure_conflict = (
        detect_indicator(
            text,
            PRESSURE_POSITIVE,
            PRESSURE_NEGATIVE,
        )
    )

    authorisation_disputed = any(
        re.search(pattern, text)
        for pattern in AUTHORISATION_DISPUTED
    )

    stop_requested = any(
        re.search(pattern, text)
        for pattern in STOP_REQUESTED
    )

    return CorroborationResult(
        recognised_payment=recognised,
        contacted=contacted,
        pressured=pressured,
        conflict=(
            recognition_conflict
            or contact_conflict
            or pressure_conflict
        ),
        authorisation_disputed=(
            authorisation_disputed
        ),
        stop_requested=stop_requested,
    )


def corroboration_prompt(language="en"):

    prompts = {
        "en": (
            "Did you make this yourself? "
            "Did anyone contact you about this "
            "payment? Did they rush or threaten you?"
        ),
        "ms": (
            "Adakah anda sendiri yang membuat "
            "transaksi ini? Siapa yang suruh "
            "anda membuat pembayaran ini? "
            "Adakah mereka desak atau ugut anda?"
        ),
        "manglish": (
            "Did you make this yourself? "
            "Siapa yang suruh you transfer? "
            "Did they rush or threaten you?"
        ),
    }

    return prompts.get(
        language,
        prompts["en"],
    ) + " " + confirmation_prompt(language)