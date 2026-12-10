from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class IntentAnalysis(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    language: Literal[
        "en",
        "ms",
        "manglish",
    ]

    intent: Literal[
        "scam_pending",
        "scam_completed",
        "account_takeover",
        "failed_payment",
        "merchant_dispute",
        "transaction_history",
        "human_request",
        "contact_change",
        "release_request",
        "third_party_request",
        "compensation_request",
        "general_inquiry",
        "unknown",
    ]

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
    )

    suspected_impersonation: bool = False
    suspected_pressure: bool = False
    suspected_vulnerability: bool = False
    suspected_attacker: bool = False
    legal_or_media: bool = False
    requests_human: bool = False

    proposed_action: Literal[
        "A-01", "A-02", "A-03",
        "A-04", "A-05", "A-06",
        "A-07", "A-08", "A-09",
        "A-10", "A-11", "NONE",
    ] = "NONE"

    reason: str = Field(
        min_length=1,
        max_length=500,
    )


def parse_analysis(raw: str) -> IntentAnalysis:
    return IntentAnalysis.model_validate_json(raw)
