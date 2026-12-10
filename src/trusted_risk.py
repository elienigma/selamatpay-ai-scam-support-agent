"""Trusted risk assessment for SelamatPay AI V6."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping

from src.risk import RISK_WEIGHTS


@dataclass(frozen=True)
class TrustedRiskResult:

    factors: Mapping[str, bool | None] = field(
        repr=False
    )

    @property
    def active_factors(self):
        return {
            name: True
            for name, value in self.factors.items()
            if value is True
        }

    @property
    def unknown_factors(self):
        return tuple(
            name
            for name, value in self.factors.items()
            if value is None
        )

    @property
    def minimum_score(self):
        return sum(
            RISK_WEIGHTS[name]
            for name, value in self.factors.items()
            if value is True
        )

    @property
    def maximum_possible_score(self):
        return sum(
            RISK_WEIGHTS[name]
            for name, value in self.factors.items()
            if value is not False
        )


def assess_new_account(profile, threshold_days=None):

    if threshold_days is None:
        return None

    if (
        type(threshold_days) is not int
        or threshold_days <= 0
    ):
        raise ValueError(
            "Invalid new account threshold"
        )

    if not isinstance(profile, dict):
        return None

    days = profile.get("opened_days_ago")

    if type(days) is not int or days < 0:
        return None

    return days < threshold_days


def assess_device_change(devices):

    if not isinstance(devices, dict):
        return None

    registered = devices.get(
        "registered_device"
    )

    current = devices.get(
        "current_session_device"
    )

    if not isinstance(registered, str):
        return None

    if not isinstance(current, str):
        return None

    registered = registered.strip()
    current = current.strip()

    invalid = {
        "",
        "unknown",
        "masked",
        "none",
        "null",
        "redacted",
    }

    if (
        registered.lower() in invalid
        or current.lower() in invalid
        or "*" in registered
        or "*" in current
        or "[" in registered
        or "[" in current
    ):
        return None

    if registered != current:
        return True

    # Matching devices do not rule out
    # a suspicious location change.

    return None


def assess_money_already_left(match):

    if match is None:
        return None

    if match.conflict:
        return None

    if not match.confirmed:
        return None

    if match.status in {
        "COMPLETED",
        "FAILED_DEBITED",
    }:
        return True

    if match.status == "PENDING":
        return False

    return None


def assess_trusted_risk(
    session,
    analysis,
    investigation=None,
    match=None,
    new_account_days=None,
):

    factors = {
        name: None
        for name in RISK_WEIGHTS
    }

    # Reported behavioural indicators.
    # Absence of a report is not proof of absence.

    if analysis.suspected_impersonation is True:
        factors["impersonation"] = True

    if analysis.suspected_pressure is True:
        factors["pressure"] = True

    verified = (
        session.verified is True
        and session.closed is False
    )

    if verified and investigation is not None:

        factors["new_account"] = (
            assess_new_account(
                getattr(investigation, "profile", None),
                new_account_days,
            )
        )

        factors["device_or_location_change"] = (
            assess_device_change(
                getattr(investigation, "devices", None)
            )
        )

        factors["money_already_left"] = (
            assess_money_already_left(match)
        )

        # These remain unknown until their
        # evidence semantics are established.
        #
        # new_payee
        # repeat_victim
        # mule_indicator

    # Retain previously established positive
    # indicators without accepting unknown keys.

    for name, value in session.risk_factors.items():

        if (
            name in RISK_WEIGHTS
            and value is True
        ):
            factors[name] = True

    return TrustedRiskResult(
        factors=MappingProxyType(factors)
    )