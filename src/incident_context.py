"""Privacy-preserving incident context accumulation."""

from dataclasses import dataclass, field
from decimal import Decimal

from src.decision_engine import build_features
from src.evidence_matcher import extract_reported_amount


@dataclass
class IncidentContext:

    indicators: dict = field(default_factory=dict)

    reported_amount: Decimal | None = None

    amount_conflict: bool = False

    messages_processed: int = 0

    def update(self, text, language="en"):

        features = build_features(
            text,
            language,
        )

        incoming = features["reported_indicators"]

        for name, detected in incoming.items():

            self.indicators[name] = (
                self.indicators.get(name, False)
                or detected
            )

        amount = extract_reported_amount(text)

        if amount is not None:

            if self.reported_amount is None:

                self.reported_amount = amount

            elif self.reported_amount != amount:

                self.amount_conflict = True

        self.messages_processed += 1

        return self

    @property
    def status_conflict(self):

        return (
            self.indicators.get(
                "reported_pending", False
            )
            and self.indicators.get(
                "reported_completed", False
            )
        )

    @property
    def security_alert(self):

        return self.indicators.get(
            "security_alert", False
        )

    @property
    def has_conflict(self):

        return (
            self.amount_conflict
            or self.status_conflict
        )

    def model_payload(self, language="en"):

        if language not in {
            "en", "ms", "manglish"
        }:
            language = "en"

        return {
            "language_hint": language,
            "reported_indicators": dict(
                self.indicators
            ),
        }

    def clear(self):

        self.indicators.clear()
        self.reported_amount = None
        self.amount_conflict = False
        self.messages_processed = 0


def clarification_question(context, language="en"):

    indicators = context.indicators

    pending = indicators.get(
        "reported_pending", False
    )

    completed = indicators.get(
        "reported_completed", False
    )

    scam = indicators.get(
        "scam_report", False
    )

    payment = indicators.get(
        "payment_mentioned", False
    )

    if context.amount_conflict:

        question = "amount_conflict"

    elif context.status_conflict:

        question = "status"

    elif scam and not (pending or completed):

        question = "status"

    elif context.reported_amount is None and (
        scam or payment
    ):

        question = "amount"

    elif payment and not scam:

        question = "recognition"

    else:

        question = "incident"

    questions = {

        "amount_conflict": {
            "en": (
                "You mentioned different amounts. "
                "What is the exact amount involved "
                "in this incident?"
            ),
            "ms": (
                "Anda menyatakan jumlah yang berbeza. "
                "Berapakah jumlah sebenar yang terlibat?"
            ),
            "manglish": (
                "You mentioned different amounts. "
                "Berapa exact amount involved?"
            ),
        },

        "status": {
            "en": (
                "Is the payment still pending, "
                "or has the money already left "
                "your wallet?"
            ),
            "ms": (
                "Adakah transaksi masih diproses "
                "atau duit sudah keluar dari akaun?"
            ),
            "manglish": (
                "Payment masih pending "
                "atau duit dah keluar?"
            ),
        },

        "amount": {
            "en": (
                "How much money is involved?"
            ),
            "ms": (
                "Berapa jumlah wang yang terlibat?"
            ),
            "manglish": (
                "Berapa amount involved?"
            ),
        },

        "recognition": {
            "en": (
                "Did you make this payment yourself, "
                "or is it a transaction you do not recognise?"
            ),
            "ms": (
                "Adakah anda membuat transaksi ini sendiri "
                "atau transaksi ini tidak dikenali?"
            ),
            "manglish": (
                "You buat payment ini sendiri "
                "atau tak recognise transaction ini?"
            ),
        },

        "incident": {
            "en": (
                "Please tell me what happened "
                "and how I can help."
            ),
            "ms": (
                "Sila beritahu apa yang berlaku "
                "dan bagaimana saya boleh membantu."
            ),
            "manglish": (
                "Boleh explain apa yang berlaku "
                "dan bantuan yang diperlukan?"
            ),
        },
    }

    replies = questions[question]

    return replies.get(
        language,
        replies["en"],
    )
