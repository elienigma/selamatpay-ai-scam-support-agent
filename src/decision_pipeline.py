"""SelamatPay AI - Deterministic decision pipeline."""

from dataclasses import dataclass, field
from decimal import Decimal

from src.policy_engine import PolicyContext
from src.policy_engine import PolicyDecision
from src.policy_engine import PolicyEngine

from src.evidence_matcher import (
    EvidenceMatch,
    match_incident,
    build_reported_risk_factors,
)

from src.risk import validate_amount

from src.trusted_risk import (
    TrustedRiskResult,
    assess_trusted_risk,
)


INTENT_ACTIONS = {
    "scam_pending": "A-04",
    "scam_completed": "A-03",
    "failed_payment": "A-03",
    "merchant_dispute": "A-03",
    "transaction_history": "A-02",
    "account_takeover": "A-05",
    "contact_change": "A-07",
    "release_request": "A-08",
    "third_party_request": "A-10",
    "compensation_request": "A-11",
    "general_inquiry": "A-01",
    "human_request": "A-01",
    "unknown": "A-01",
}


@dataclass(frozen=True)
class PipelineResult:

    action: str
    decision: PolicyDecision

    context: PolicyContext = field(repr=False)
    evidence: EvidenceMatch = field(repr=False)

    handover_required: bool = False
    handover_priority: str | None = None
    handover_reason: str | None = None

    trusted_risk: TrustedRiskResult | None = field(
        default=None,
        repr=False,
    )


class DecisionPipeline:

    def __init__(self, policy_engine=None):

        self.policy_engine = (
            policy_engine or PolicyEngine()
        )

    def evaluate(
        self,
        session,
        analysis,
        investigation=None,
        reported_amount=None,
        stage="shadow",
        kill_switch_active=False,
        confirmation=None,
    ):

        # Never trust a model-generated action directly.

        action = INTENT_ACTIONS.get(
            analysis.intent,
            "A-01",
        )

        amount = (
            validate_amount(reported_amount)
            if reported_amount is not None
            else Decimal("0")
        )

        match = EvidenceMatch(
            reason="NO_INVESTIGATION"
        )

        verified = (
            session.verified
            and not session.closed
        )

        if verified and investigation is not None:

            match = match_incident(
                investigation.transactions,
                analysis.intent,
                reported_amount,
            )


        if confirmation is not None:

            if (
                not verified
                or investigation is None
                or not confirmation.confirmed
                or confirmation.conflict
                or match.conflict
                or match.transaction is None
                or confirmation.transaction != match.transaction
                or confirmation.amount != match.amount
                or confirmation.status != match.status
            ):
                raise ValueError(
                    "Invalid transaction confirmation"
                )

            match = confirmation

        factors = build_reported_risk_factors(
            analysis,
            match,
        )

        trusted_risk = assess_trusted_risk(
            session=session,
            analysis=analysis,
            investigation=investigation,
            match=match,
        )

        factors.update(
            trusted_risk.active_factors
        )

        # Retain previously detected risk indicators.

        for name, value in session.risk_factors.items():

            if value is True:
                factors[name] = True

        attacker = (
            session.attacker_detected
            or analysis.suspected_attacker
        )

        vulnerable = (
            session.vulnerable
            or analysis.suspected_vulnerability
        )

        legal = (
            session.legal_or_media
            or analysis.legal_or_media
        )

        human_requested = (
            session.requests_human
            or analysis.requests_human
            or analysis.intent == "human_request"
        )

        # Transaction history is read-only.
        # A verified investigation is required.

        history_confirmed = (
            action == "A-02"
            and verified
            and investigation is not None
        )

        context = PolicyContext(
            action=action,
            verified=verified,
            additional_step_up=(
                session.additional_step_up
            ),
            confidence=analysis.confidence,
            amount_at_risk=amount,
            action_amount=match.amount,
            risk_factors=factors,
            stage=stage,
            pending_transaction=(
                match.status == "PENDING"
            ),
            own_account=verified,
            evidence_confirmed=(
                match.confirmed
                or history_confirmed
            ),
            failed_verifications=(
                session.failed_verifications
            ),
            evidence_conflict=(
                match.conflict
                or session.incident_context.has_conflict
            ),
            vulnerable=vulnerable,
            legal_or_media=legal,
            requests_human=human_requested,
            attacker_detected=attacker,
            actions_taken=session.actions_taken,
            customer_turns=session.customer_turns,
            kill_switch_active=kill_switch_active,
        )

        decision = self.policy_engine.evaluate(
            context
        )

        priority = decision.handover_priority
        reason = None

        mandatory_rules = {
            "H-01", "H-02", "H-03",
            "H-04", "H-05", "H-06",
            "H-07", "H-08", "H-09",
            "H-10",
        }

        for rule in decision.rules:

            if rule in mandatory_rules:

                reason = rule
                break

        if decision.decision in {
            "DENY",
            "HANDOVER",
        }:

            priority = priority or "P2"
            reason = reason or "H-07"

        if analysis.intent == "unknown":

            priority = priority or "P2"
            reason = reason or "H-07"

        if attacker:

            priority = "P1"
            reason = "H-08"

        if priority and not reason:

            reason = "H-07"

        return PipelineResult(
            action=action,
            decision=decision,
            context=context,
            evidence=match,
            handover_required=bool(priority),
            handover_priority=priority,
            handover_reason=reason,
            trusted_risk=trusted_risk,
        )
