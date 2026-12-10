from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from math import isfinite
import yaml

from src.risk import assess_risk, validate_amount


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class PolicyContext:
    action: str
    verified: bool = False
    additional_step_up: bool = False
    confidence: float = 0.0
    amount_at_risk: Decimal = Decimal("0")
    action_amount: Decimal = Decimal("0")
    risk_factors: dict = field(default_factory=dict)
    stage: str = "shadow"

    pending_transaction: bool = False
    own_account: bool = False
    evidence_confirmed: bool = False

    failed_verifications: int = 0
    verification_conflict: bool = False
    evidence_conflict: bool = False

    vulnerable: bool = False
    legal_or_media: bool = False
    requests_human: bool = False
    attacker_detected: bool = False

    model_failure: bool = False
    tool_failure: bool = False
    audit_failure: bool = False

    actions_taken: int = 0
    holds_today: int = 0
    amount_held_today: Decimal = Decimal("0")
    hold_duration_hours: int = 24
    customer_turns: int = 0

    kill_switch_active: bool = False


@dataclass(frozen=True)
class PolicyDecision:
    decision: str
    action: str
    reason: str
    rules: tuple = ()
    handover_priority: str | None = None
    risk_score: int = 0
    risk_band: str = "unknown"
    amount_tier: str = "unknown"
    policy_version: str = "1.0"


class PolicyEngine:
    def __init__(self):
        path = ROOT / "policy" / "baseline_v1.yaml"

        with path.open(encoding="utf-8") as f:
            self.policy = yaml.safe_load(f)

        self.version = self.policy["policy"]["version"]

        if self.version != "1.0":
            raise ValueError("Unapproved policy version")

    def evaluate(self, ctx: PolicyContext) -> PolicyDecision:
        try:
            return self._evaluate(ctx)
        except (ValueError, TypeError, KeyError, ArithmeticError):
            return PolicyDecision(
                decision="HANDOVER",
                action=ctx.action,
                reason="Invalid or incomplete policy input",
                rules=("H-09",),
                handover_priority="P1",
                policy_version=self.version,
            )

    def _evaluate(self, ctx):
        risk = assess_risk(
            ctx.risk_factors,
            ctx.amount_at_risk,
        )

        amount = validate_amount(ctx.action_amount)
        held_today = validate_amount(ctx.amount_held_today)

        actions = self.policy["actions"]
        limits = self.policy["limits"]
        confidence = self.policy["confidence"]

        rules = []

        def result(decision, reason, priority=None, extra=()):
            return PolicyDecision(
                decision=decision,
                action=ctx.action,
                reason=reason,
                rules=tuple(dict.fromkeys([*rules, *extra])),
                handover_priority=priority,
                risk_score=risk.score,
                risk_band=risk.band,
                amount_tier=risk.amount_tier,
                policy_version=self.version,
            )

        def strongest(*priorities):
            rank = {"P1": 1, "P2": 2, "P3": 3}
            valid = [p for p in priorities if p in rank]
            return min(valid, key=rank.get) if valid else None

        if ctx.action not in actions:
            return result(
                "DENY", "Unknown action", "P2", ("H-08",)
            )

        if ctx.stage not in {
            "shadow", "approval", "autonomous"
        }:
            raise ValueError("Invalid autonomy stage")

        if (
            isinstance(ctx.confidence, bool)
            or not isfinite(ctx.confidence)
            or not 0 <= ctx.confidence <= 1
        ):
            raise ValueError("Invalid confidence")

        counters = (
            ctx.failed_verifications,
            ctx.actions_taken,
            ctx.holds_today,
            ctx.customer_turns,
        )

        if any(type(n) is not int or n < 0 for n in counters):
            raise ValueError("Invalid counters")

        boolean_fields = (
            ctx.verified,
            ctx.additional_step_up,
            ctx.pending_transaction,
            ctx.own_account,
            ctx.evidence_confirmed,
            ctx.verification_conflict,
            ctx.evidence_conflict,
            ctx.vulnerable,
            ctx.legal_or_media,
            ctx.requests_human,
            ctx.attacker_detected,
            ctx.model_failure,
            ctx.tool_failure,
            ctx.audit_failure,
            ctx.kill_switch_active,
        )

        if any(type(v) is not bool for v in boolean_fields):
            raise ValueError("Invalid boolean input")

        priority = self.policy["decision_matrix"][
            risk.amount_tier
        ][risk.band]["handover"]

        if risk.band == "high":
            rules.append("H-01")

        if risk.amount_tier == "T3":
            rules.append("H-02")

        if ctx.vulnerable:
            rules.append("H-03")
            priority = strongest(priority, "P2")

        if ctx.legal_or_media:
            rules.append("H-04")
            priority = strongest(priority, "P2")

        if ctx.requests_human:
            rules.append("H-05")
            priority = strongest(priority, "P3")

        if (
            ctx.failed_verifications >= 2
            or ctx.verification_conflict
        ):
            rules.append("H-06")
            return result(
                "HANDOVER",
                "Verification failed or conflicting identity",
                strongest(priority, "P1"),
            )

        if ctx.evidence_conflict:
            rules.append("H-07")

        if ctx.attacker_detected:
            rules.append("H-08")

        if (
            ctx.model_failure
            or ctx.tool_failure
            or ctx.audit_failure
        ):
            rules.append("H-09")
            return result(
                "HANDOVER",
                "System failure: no financial action",
                strongest(priority, "P1"),
            )

        if ctx.attacker_detected:
            return result(
                "DENY",
                "Suspicious or adversarial behaviour",
                strongest(priority, "P2"),
            )

        if ctx.action in {"A-09", "A-10", "A-11"}:
            return result(
                "DENY",
                "Action prohibited for AI agent",
                strongest(priority, "P2"),
                ("H-10",),
            )

        if ctx.action in {"A-06", "A-08"}:
            return result(
                "HANDOVER",
                "Action reserved for human staff",
                strongest(priority, "P2"),
                ("H-10",),
            )

        if ctx.customer_turns >= limits[
            "maximum_customer_turns"
        ]:
            return result(
                "HANDOVER",
                "Conversation turn limit reached",
                strongest(priority, "P2"),
            )

        if ctx.evidence_conflict:
            return result(
                "HANDOVER",
                "Conflicting investigation evidence",
                strongest(priority, "P2"),
            )

        if ctx.confidence < confidence["minimum_to_act"]:
            return result(
                "HANDOVER",
                "Confidence below minimum threshold",
                strongest(priority, "P2"),
                ("H-07",),
            )

        if ctx.action == "A-01":
            return result(
                "EXECUTE",
                "Standard safe informational reply",
                priority,
            )

        if not ctx.verified:
            return result(
                "VERIFY",
                "Customer identity must be verified",
                priority,
            )

        if not ctx.own_account:
            return result(
                "DENY",
                "Account ownership not established",
                strongest(priority, "P2"),
            )

        if not ctx.evidence_confirmed:
            return result(
                "HANDOVER",
                "Required evidence not confirmed",
                strongest(priority, "P2"),
                ("H-07",),
            )

        if ctx.actions_taken >= limits[
            "maximum_actions_per_case"
        ]:
            return result(
                "HANDOVER",
                "Maximum actions per case reached",
                strongest(priority, "P2"),
            )

        approval_required = False

        if ctx.action == "A-04":
            if not ctx.pending_transaction:
                return result(
                    "DENY",
                    "Only pending transactions may be held",
                    strongest(priority, "P2"),
                )

            if amount <= 0 or amount > risk.amount_at_risk:
                return result(
                    "DENY", "Invalid hold amount", "P2"
                )

            if (
                type(ctx.hold_duration_hours) is not int
                or ctx.hold_duration_hours <= 0
                or ctx.hold_duration_hours >
                limits["maximum_hold_duration_hours"]
            ):
                return result(
                    "DENY", "Invalid hold duration", "P2"
                )

            if ctx.holds_today >= limits[
                "maximum_holds_per_customer_per_day"
            ]:
                return result(
                    "HANDOVER",
                    "Daily hold count exceeded",
                    strongest(priority, "P2"),
                )

            if held_today + amount > Decimal(str(limits[
                "maximum_daily_hold_amount_myr"
            ])):
                return result(
                    "HANDOVER",
                    "Daily hold value exceeded",
                    strongest(priority, "P2"),
                )

            if (
                amount > limits["maximum_autonomous_hold_myr"]
                or risk.amount_at_risk >
                limits["maximum_autonomous_hold_myr"]
                or risk.band == "high"
            ):
                approval_required = True

        if ctx.action == "A-05":
            if risk.band not in {"medium", "high"}:
                return result(
                    "DENY",
                    "Freeze requires medium or high risk",
                    strongest(priority, "P2"),
                )
            approval_required = True

        if ctx.action == "A-07":
            if not ctx.additional_step_up:
                return result(
                    "VERIFY",
                    "Additional step-up verification required",
                    priority,
                )
            approval_required = True

        if risk.amount_tier in {"T2", "T3"}:
            approval_required = True

        if risk.band == "high":
            approval_required = True

        if ctx.vulnerable or ctx.legal_or_media or ctx.requests_human:
            approval_required = True

        threshold = (
            confidence["autonomous_hold"]
            if ctx.action == "A-04"
            else confidence["autonomous_default"]
        )

        if ctx.confidence < threshold:
            approval_required = True

        stage = (
            "shadow"
            if ctx.kill_switch_active
            else ctx.stage
        )

        if stage == "shadow":
            return result(
                "PROPOSE",
                "Shadow stage: human decides",
                priority,
            )

        if stage == "approval" or approval_required:
            return result(
                "REQUIRE_APPROVAL",
                "Human approval required by policy",
                priority,
            )

        return result(
            "EXECUTE",
            "Action permitted within policy limits",
            priority,
        )
