from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Mapping

RISK_WEIGHTS = {
    "money_already_left": 2,
    "new_account": 1,
    "new_payee": 1,
    "device_or_location_change": 1,
    "impersonation": 2,
    "pressure": 1,
    "repeat_victim": 1,
    "mule_indicator": 2,
}


@dataclass(frozen=True)
class RiskResult:
    score: int
    band: str
    amount_at_risk: Decimal
    amount_tier: str
    active_factors: tuple[str, ...]


def validate_amount(amount) -> Decimal:
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid monetary amount")

    if not value.is_finite() or value < 0:
        raise ValueError("Amount must be finite and non-negative")

    return value


def calculate_amount_at_risk(
    money_lost=0,
    pending_amount=0,
) -> Decimal:
    return (
        validate_amount(money_lost)
        + validate_amount(pending_amount)
    )


def calculate_risk_score(
    factors: Mapping[str, bool],
) -> int:
    unknown = set(factors) - set(RISK_WEIGHTS)

    if unknown:
        raise ValueError(f"Unknown risk factors: {unknown}")

    for name, value in factors.items():
        if type(value) is not bool:
            raise ValueError(f"{name} must be a boolean")

    return sum(
        weight
        for name, weight in RISK_WEIGHTS.items()
        if factors.get(name, False)
    )


def get_risk_band(score: int) -> str:
    if type(score) is not int or score < 0:
        raise ValueError("Invalid risk score")

    if score <= 2:
        return "low"
    if score <= 5:
        return "medium"
    return "high"


def get_amount_tier(amount) -> str:
    value = validate_amount(amount)

    if value < 100:
        return "T0"
    if value < 1000:
        return "T1"
    if value < 5000:
        return "T2"
    return "T3"


def assess_risk(
    factors: Mapping[str, bool],
    amount_at_risk,
) -> RiskResult:
    amount = validate_amount(amount_at_risk)
    score = calculate_risk_score(factors)

    return RiskResult(
        score=score,
        band=get_risk_band(score),
        amount_at_risk=amount,
        amount_tier=get_amount_tier(amount),
        active_factors=tuple(
            name for name in RISK_WEIGHTS
            if factors.get(name, False)
        ),
    )
