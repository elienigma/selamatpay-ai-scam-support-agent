"""Deterministic payee risk assessment for SelamatPay AI."""

from dataclasses import dataclass

from src.transaction_confirmation import valid_identifier


@dataclass(frozen=True)
class PayeeRiskResult:

    new_payee: bool | None = None
    mule_indicator: bool | None = None
    conflict: bool = False

    @property
    def active_factors(self):

        return {
            name: True
            for name, value in {
                "new_payee": self.new_payee,
                "mule_indicator": self.mule_indicator,
            }.items()
            if value is True
        }

    @property
    def score(self):

        return (
            int(self.new_payee is True)
            + 2 * int(self.mule_indicator is True)
        )


def assess_payee_risk(
    payload,
    expected_payee_id,
):

    if not valid_identifier(expected_payee_id):

        return PayeeRiskResult(
            conflict=True
        )

    if not isinstance(payload, dict):

        return PayeeRiskResult()

    if not payload:

        return PayeeRiskResult()

    actual_payee_id = payload.get(
        "payee_id"
    )

    if (
        not valid_identifier(actual_payee_id)
        or actual_payee_id != expected_payee_id
    ):

        return PayeeRiskResult(
            conflict=True
        )

    previous_payments = payload.get(
        "your_previous_payments"
    )

    mule_indicator = payload.get(
        "mule_indicator"
    )

    new_payee = None
    mule = None

    # Strict integer validation.
    # Python booleans must not count as integers.

    if (
        type(previous_payments) is int
        and previous_payments >= 0
    ):

        new_payee = (
            previous_payments == 0
        )

    # Only accept an actual Boolean from the tool.

    if type(mule_indicator) is bool:

        mule = mule_indicator

    return PayeeRiskResult(
        new_payee=new_payee,
        mule_indicator=mule,
        conflict=False,
    )