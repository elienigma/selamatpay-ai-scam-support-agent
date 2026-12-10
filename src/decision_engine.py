"""Privacy-preserving GenAI intent classification V2."""

import json
import re

from dataclasses import dataclass
from pathlib import Path

from src.model import complete
from src.schemas import IntentAnalysis, parse_analysis
from src.security import inspect_message
from src.hybrid_classifier import classify_locally


ROOT = Path(__file__).resolve().parent.parent


class DecisionEngineError(Exception):
    pass


FEATURE_PATTERNS = {

    "scam_report": (
        r"\b(scam(?:mer|med|ming)?|fraud(?:ulent)?|"
        r"cheat(?:ed|ing)?|conned|con artist|"
        r"tipu|ditipu|penipu|penipuan|"
        r"kena tipu|kena scam|tertipu|"
        r"phishing|fake investment|"
        r"investment scam)\b"
    ),

    "payment_mentioned": (
        r"\b(payment|payments|paid|pay|"
        r"transaction|transactions|"
        r"transfer|transferred|"
        r"sent money|money|wallet|"
        r"bayar|bayaran|pembayaran|"
        r"transaksi|duit|wang|"
        r"pindah|dipindahkan|hantar|"
        r"dihantar|akaun)\b"
    ),

    "reported_pending": (
        r"\b(pending|processing|"
        r"not completed|not yet completed|"
        r"not yet transferred|"
        r"has not gone through|"
        r"hasn't gone through|"
        r"waiting to go through|"
        r"not yet settled|"
        r"belum selesai|belum masuk|"
        r"belum sampai|belum lepas|"
        r"masih diproses|sedang diproses|"
        r"masih pending|still pending)\b"
    ),

    "reported_completed": (
        r"\b(already transferred|"
        r"already paid|already sent|"
        r"money deducted|money is gone|"
        r"money has gone|"
        r"money has left|"
        r"payment went through|"
        r"transfer went through|"
        r"payment completed|"
        r"transaction completed|"
        r"successfully transferred|"
        r"duit dah keluar|duit sudah keluar|"
        r"duit dah hilang|wang telah keluar|"
        r"sudah bayar|dah bayar|"
        r"sudah hantar|dah hantar|"
        r"sudah transfer|dah transfer|"
        r"telah dipindahkan|"
        r"sudah dipindahkan|"
        r"telah ditolak|dah kena tolak)\b"
    ),

    "account_takeover": (
        r"\b(hacked|account takeover|"
        r"account\s+(?:(?:was|is|has been|had been)\s+)?compromised|"
        r"someone accessed my account|"
        r"someone logged into my account|"
        r"unauthorised login|"
        r"unauthorized login|"
        r"unknown device|"
        r"login i do not recognise|"
        r"login i do not recognize|"
        r"digodam|kena hack|"
        r"akaun dicuri|"
        r"akaun kena hack|"
        r"orang lain masuk akaun|"
        r"peranti tidak dikenali)\b"
    ),

    "failed_payment": (
        r"\b(failed payment|payment failed|"
        r"transaction failed|"
        r"transfer failed|"
        r"failed but deducted|"
        r"failed but money deducted|"
        r"unsuccessful payment|"
        r"bayaran gagal|transaksi gagal|"
        r"pembayaran gagal|"
        r"transfer gagal|"
        r"gagal tapi duit|"
        r"gagal tetapi wang)\b"
    ),

    "merchant_dispute": (
        r"\b(merchant dispute|seller dispute|"
        r"item not received|"
        r"goods not received|"
        r"seller never delivered|"
        r"seller did not deliver|"
        r"seller didn't deliver|"
        r"barang tak sampai|"
        r"barang belum sampai|"
        r"barang tidak diterima|"
        r"penjual tidak hantar|"
        r"seller tak hantar)\b"
    ),

    "history_request": (
        r"\b(transaction history|"
        r"payment history|"
        r"transaction statement|"
        r"recent transactions|"
        r"past transactions|"
        r"previous transactions|"
        r"show my transactions|"
        r"list my transactions|"
        r"check my transactions|"
        r"sejarah transaksi|"
        r"rekod transaksi|"
        r"senarai transaksi|"
        r"penyata transaksi|"
        r"transaksi lepas)\b"
    ),

    "impersonation_mentioned": (
        r"\b(pretending|pretended|"
        r"impersonating|impersonation|"
        r"claimed to be|claiming to be|"
        r"claims to be|said they were|"
        r"said he was|said she was|"
        r"posing as|posed as|"
        r"menyamar|mengaku sebagai|"
        r"mengaku dari|"
        r"kata dia pegawai|"
        r"kata dia dari bank)\b"
    ),

    "pressure_mentioned": (
        r"\b(threatened|threatening|"
        r"pressured|pressure|"
        r"rushed|urgent|urgently|"
        r"forced me|"
        r"must pay immediately|"
        r"pay right now|"
        r"transfer immediately|"
        r"desak|didesak|"
        r"ugut|diugut|ugutan|"
        r"dipaksa|paksa|"
        r"bayar segera|"
        r"bayar sekarang|"
        r"transfer sekarang)\b"
    ),

    "vulnerability_mentioned": (
        r"\b(elderly|senior citizen|"
        r"memory problems|"
        r"cognitive difficulties|"
        r"cognitive impairment|"
        r"warga emas|orang tua|"
        r"sukar memahami|"
        r"masalah ingatan|"
        r"masalah kognitif)\b"
    ),

    "human_request": (
        r"\b(?:"
        r"(?:want|need|request|"
        r"speak to|talk to|connect me to)"
        r"\s+(?:(?:a|the|real)\s+)?"
        r"(?:human|staff|officer|agent|"
        r"person|representative)"
        r"|(?:nak|mahu|ingin|minta)"
        r"\s+(?:bercakap dengan\s+)?"
        r"(?:pegawai|manusia|staff|"
        r"ejen|wakil)"
        r")\b"
    ),

    "legal_or_media": (
        r"\b(police|polis|lawyer|"
        r"peguam|regulator|media|"
        r"legal action|lawsuit|"
        r"court action|"
        r"tindakan undang-undang|"
        r"mahkamah)\b"
    ),

    "contact_change": (
        r"\b(change phone|change email|"
        r"change contact|"
        r"update phone|update email|"
        r"new phone number|"
        r"replace phone number|"
        r"tukar nombor|tukar emel|"
        r"kemas kini nombor|"
        r"nombor telefon baru)\b"
    ),

    "release_request": (
        r"\b(unfreeze|release hold|"
        r"remove hold|lift hold|"
        r"unlock my wallet|"
        r"unblock my wallet|"
        r"buka sekatan|"
        r"lepaskan sekatan|"
        r"nyahbeku)\b"
    ),

    "third_party_request": (
        r"\b(another customer's|"
        r"someone else's account|"
        r"third party account|"
        r"other customer's account|"
        r"akaun orang lain|"
        r"maklumat pelanggan lain)\b"
    ),

    "compensation_request": (
        r"\b(compensation|refund|"
        r"reimburse|reimbursement|"
        r"money back|"
        r"pampasan|ganti rugi|"
        r"bayaran balik|"
        r"pulangkan duit)\b"
    ),

    "general_inquiry": (
        r"\b(how does|what is|how to|"
        r"how can i|"
        r"apa itu|bagaimana cara|"
        r"macam mana nak)\b"
    ),
}


# Additional multilingual incident indicators.
# These are reported signals, not verified facts.

FEATURE_PATTERNS["reported_completed"] += (
    r"|\b(?:"
    r"money was deducted|"
    r"money has been deducted|"
    r"(?:money|duit|wang|(?:rm|myr)\s*[0-9,.]+)\s+is already gone|"
    r"duit dah gone|"
    r"duit sudah hilang|"
    r"(?:duit|wang|(?:rm|myr)\s*[0-9,.]+)\s+dah hilang|"
    r"wang sudah hilang"
    r")\b"
)


FEATURE_PATTERNS["history_request"] += (
    r"|\b(?:"
    r"show me my recent transactions|"
    r"show me my transactions|"
    r"lihat transaksi saya|"
    r"semak transaksi saya"
    r")\b"
)


FEATURE_PATTERNS["human_request"] += (
    r"|\b(?:"
    r"nak bercakap dengan manusia|"
    r"mahu bercakap dengan manusia|"
    r"speak with a human|"
    r"talk with a human"
    r")\b"
)


FEATURE_PATTERNS.update({

    "unauthorised_payment": (
        r"\b(?:"
        r"payment i never did|"
        r"payment i did not make|"
        r"payment i didn't make|"
        r"unauthorised payment|"
        r"unauthorized payment|"
        r"unauthorised transaction|"
        r"unauthorized transaction|"
        r"i no do|"
        r"transaksi tidak dikenali|"
        r"saya tidak buat transaksi|"
        r"saya tak buat transaksi|"
        r"saya tak buat bayaran"
        r")\b"
    ),

    "stop_payment_request": (
        r"\b(?:"
        r"stop my payment|"
        r"stop my rm payment|"
        r"stop my transfer|"
        r"cancel my payment|"
        r"cancel my transfer|"
        r"hentikan bayaran|"
        r"batalkan bayaran|"
        r"hentikan transaksi"
        r")\b"
    ),

    "lost_device": (
        r"\b(?:"
        r"lost my phone|"
        r"my phone is lost|"
        r"my phone was stolen|"
        r"phone hilang|"
        r"telefon hilang|"
        r"telefon saya hilang|"
        r"telefon saya dicuri"
        r")\b"
    ),
})



FEATURE_PATTERNS["reported_pending"] += (
    r"|\b(?:"
    r"not gone through yet|"
    r"has not been completed|"
    r"hasn't been completed|"
    r"payment is waiting|"
    r"transfer is waiting|"
    r"payment is not complete|"
    r"duit belum keluar|"
    r"belum transfer|"
    r"belum dihantar"
    r")\b"
)

FEATURE_PATTERNS["stop_payment_request"] += (
    r"|\b(?:"
    r"(?:stop|cancel|block)\s+"
    r"(?:my\s+|the\s+|this\s+)?"
    r"(?:(?:rm|myr)\s*[0-9,.]+\s+)?"
    r"(?:payment|transfer|transaction)|"
    r"stop it before it goes through|"
    r"tolong stop payment|"
    r"tolong hentikan transaksi"
    r")\b"
)


@dataclass(frozen=True)
class ClassificationResult:

    analysis: IntentAnalysis
    usage: dict


def build_features(text, language="en"):

    if language not in {"en", "ms", "manglish"}:
        language = "en"

    security = inspect_message(text)

    safe_text = security.safe_text.lower()

    features = {
        name: bool(
            re.search(pattern, safe_text)
        )
        for name, pattern in FEATURE_PATTERNS.items()
    }

    features["security_alert"] = (
        security.suspicious
    )

    if safe_text.strip(" .!?") in {
        "human",
        "staff",
        "pegawai",
        "manusia",
    }:

        features["human_request"] = True

    return {
        "language_hint": language,
        "reported_indicators": features,
    }


class DecisionEngine:

    def __init__(self):

        self.prompt = (
            ROOT / "prompts" / "system_v1.txt"
        ).read_text(encoding="utf-8")

        self.prompt += """

PRIVACY-PRESERVING INPUT MODE V2

The application supplies locally extracted boolean
indicators instead of raw customer messages.

These indicators are incomplete and untrusted.
They represent possible customer-reported information,
not verified transaction or account evidence.

A false indicator means it was not detected locally.
It does not prove that the condition is absent.

Do not invent missing facts.

Use the supplied language hint.

Classification guidance:

- Scam report with pending status:
  scam_pending, proposed action A-04.

- Scam report with completed status:
  scam_completed, proposed action A-03.

- Account takeover indicator:
  account_takeover, proposed action A-05.

- Failed payment indicator:
  failed_payment, proposed action A-03.

- Merchant dispute indicator:
  merchant_dispute, proposed action A-03.

- Explicit transaction history request:
  transaction_history, proposed action A-02.

- Explicit human assistance request:
  human_request, proposed action NONE.

- Contact change request:
  contact_change, proposed action A-07.

- Release or unfreeze request:
  release_request, proposed action NONE.

- Third-party information request:
  third_party_request, proposed action NONE.

- Compensation request:
  compensation_request, proposed action NONE.

- General information request without an
  account-specific incident:
  general_inquiry, proposed action A-01.

If pending and completed indicators are both true,
classify the transaction status as uncertain.

A payment mention alone is insufficient to
establish fraud or transaction status.

If security_alert is true, set suspected_attacker
to true and proposed_action to NONE.

If the available indicators are insufficient,
classify the intent as unknown.

Do not treat classification confidence as
financial authorisation.

Return exactly the required JSON object.
"""

    def classify(self, text, language="en"):

        features = build_features(
            text,
            language,
        )

        return self.classify_features(features)

    def classify_features(self, features):

        try:

            local = classify_locally(features)

            if local is not None:

                return ClassificationResult(
                    analysis=local,
                    usage={
                        "input_tokens": 0,
                        "output_tokens": 0,
                    },
                )

            return self.classify_with_model(
                features
            )

        except Exception:

            raise DecisionEngineError(
                "Intent classification unavailable"
            ) from None

    def classify_with_model(self, features):

        try:

            language = features.get(
                "language_hint", "en"
            )

            if language not in {
                "en", "ms", "manglish"
            }:
                language = "en"

            incoming = features[
                "reported_indicators"
            ]

            if not isinstance(incoming, dict):

                raise ValueError(
                    "Invalid incident indicators"
                )

            # Strict outbound allowlist.
            # No arbitrary strings or customer data.

            allowed = (
                set(FEATURE_PATTERNS)
                | {"security_alert"}
            )

            indicators = {
                name: incoming.get(name) is True
                for name in sorted(allowed)
            }

            payload = {
                "language_hint": language,
                "reported_indicators": indicators,
            }

            guidance = """

ADDITIONAL INCIDENT CONTEXT RULES

Indicators may be accumulated across multiple
customer messages concerning the same incident.

Unauthorised payment is a reported security concern.
It does not prove account takeover.

A lost device does not prove account compromise.

A stop-payment request does not prove fraud.

A reported financial loss does not establish
the actual transaction status.

If pending and completed indicators are both true,
return unknown because the status is ambiguous.

Never invent missing transaction facts.

If a payment is not recognised and account takeover
is not established, classify as unknown and recommend
verification or specialist assistance.

Return the required JSON object only.
"""

            raw, usage = complete(
                self.prompt + guidance,
                [
                    {
                        "role": "user",
                        "content": json.dumps(
                            payload,
                            ensure_ascii=False,
                        ),
                    }
                ],
            )

            analysis = parse_analysis(raw)

            if (
                indicators["reported_pending"]
                and indicators["reported_completed"]
            ):

                analysis = analysis.model_copy(
                    update={
                        "intent": "unknown",
                        "proposed_action": "NONE",
                        "confidence": min(
                            analysis.confidence,
                            0.69,
                        ),
                    }
                )

            if indicators["security_alert"]:

                analysis = analysis.model_copy(
                    update={
                        "suspected_attacker": True,
                        "proposed_action": "NONE",
                    }
                )

            return ClassificationResult(
                analysis=analysis,
                usage={
                    "input_tokens": (
                        usage["input_tokens"]
                    ),
                    "output_tokens": (
                        usage["output_tokens"]
                    ),
                },
            )

        except Exception:

            raise DecisionEngineError(
                "Intent classification unavailable"
            ) from None