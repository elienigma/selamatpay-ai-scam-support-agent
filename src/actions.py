"""Policy-controlled financial action execution."""

import hashlib
from contextlib import nullcontext

from dataclasses import dataclass, field

from src.policy_engine import PolicyEngine
from src.investigation import parse_amount


class ActionError(Exception):
    pass


DIRECT_ACTIONS = {
    "A-01",
    "A-02",
    "A-03",
    "A-04",
}

HUMAN_ONLY_ACTIONS = {
    "A-05",
    "A-06",
    "A-07",
    "A-08",
}

PROHIBITED_ACTIONS = {
    "A-09",
    "A-10",
    "A-11",
}


@dataclass(frozen=True)
class ActionResult:
    action: str
    outcome: str
    reason: str
    data: object = field(default=None, repr=False)
    handover_priority: str | None = None


def make_idempotency_key(case_id, action, target=""):
    payload = f"{case_id}:{action}:{target}"

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


class ActionService:

    def __init__(self, policy_engine=None, reserve=None, governance=None):
        self.governance = governance
        self.reserve = reserve
        self.policy = policy_engine or PolicyEngine()

    def execute(
        self,
        session,
        tools,
        context,
        transaction=None,
        audit=None,
    ):
        with session.lock, (self.governance.lock if self.governance else nullcontext()):

            action = context.action
            if self.governance and action != "A-01":
                if (self.governance.kill_switch_active
                        or self.governance.get_stage(action) != context.stage):
                    return ActionResult(action, "DENIED", "Live governance restriction", handover_priority="P1")


            if session.closed:
                raise ActionError("Case is closed")

            if action in PROHIBITED_ACTIONS:
                return ActionResult(
                    action=action,
                    outcome="DENIED",
                    reason="Prohibited action",
                    handover_priority="P2",
                )

            if action in HUMAN_ONLY_ACTIONS:
                return ActionResult(
                    action=action,
                    outcome="HUMAN_REVIEW",
                    reason="Human authorisation required",
                    handover_priority="P2",
                )

            if action not in DIRECT_ACTIONS:
                return ActionResult(
                    action=action,
                    outcome="DENIED",
                    reason="Unknown action",
                )

            if action != "A-01":
                if not session.verified:
                    return ActionResult(
                        action=action,
                        outcome="DENIED",
                        reason="Identity verification required",
                    )

            if context.verified != session.verified:
                raise ActionError(
                    "Verification state conflict"
                )

            if context.actions_taken != session.actions_taken:
                raise ActionError(
                    "Action counter conflict"
                )

            decision = self.policy.evaluate(context)

            if decision.decision != "EXECUTE":
                return ActionResult(
                    action=action,
                    outcome=decision.decision,
                    reason=decision.reason,
                    handover_priority=(
                        decision.handover_priority
                    ),
                )

            if action == "A-01":
                return ActionResult(
                    action=action,
                    outcome="INFORMATIONAL",
                    reason="Standard reply permitted",
                    handover_priority=(
                        decision.handover_priority
                    ),
                )

            if not callable(audit):
                raise ActionError(
                    "Audit control unavailable"
                )

            if session.actions_taken >= 5:
                return ActionResult(
                    action=action,
                    outcome="DENIED",
                    reason="Case action limit reached",
                    handover_priority="P3",
                )

            if action == "A-02":
                audit(action, "AUTHORISED")

                data = tools.get_transactions(limit=20)

                audit(action, "COMPLETED")

                session.record_action(
                    action, "COMPLETED"
                )

                return ActionResult(
                    action=action,
                    outcome="COMPLETED",
                    reason="Transaction history retrieved",
                    data=data,
                    handover_priority=(
                        decision.handover_priority
                    ),
                )

            if not isinstance(transaction, dict):
                raise ActionError(
                    "Trusted transaction required"
                )

            txn_id = transaction.get("txn_id")

            if not isinstance(txn_id, str) or not txn_id:
                raise ActionError(
                    "Invalid transaction identifier"
                )

            amount = parse_amount(
                transaction.get("amount")
            )

            if amount != parse_amount(
                context.action_amount
            ):
                raise ActionError(
                    "Transaction amount conflict"
                )

            if not context.evidence_confirmed:
                raise ActionError(
                    "Evidence not confirmed"
                )

            if not context.own_account:
                raise ActionError(
                    "Account ownership not confirmed"
                )

            key = make_idempotency_key(
                session.case_id,
                action,
                txn_id,
            )

            if action == "A-03":
                if transaction.get("status") not in {
                    "COMPLETED",
                    "FAILED_DEBITED",
                }:
                    raise ActionError(
                        "Unsupported dispute status"
                    )

                audit(action, "AUTHORISED")

                if self.reserve and not self.reserve(session, action, txn_id, amount):
                    return ActionResult(action, "DENIED", "Reservation denied")
                data = tools.open_dispute(
                    description=(
                        "Customer reported a disputed payment"
                    ),
                    txn_id=txn_id,
                    idempotency_key=key,
                )

            elif action == "A-04":
                if transaction.get("status") != "PENDING":
                    raise ActionError(
                        "Transaction is not pending"
                    )

                if not context.pending_transaction:
                    raise ActionError(
                        "Pending status conflict"
                    )

                if amount <= 0 or amount > 500:
                    raise ActionError(
                        "Autonomous hold limit exceeded"
                    )

                if not 1 <= context.hold_duration_hours <= 24:
                    raise ActionError(
                        "Invalid hold duration"
                    )

                if self.reserve is None:
                    return ActionResult(action, "HUMAN_REVIEW", "Hold execution safety gate",
                                        handover_priority="P3")
                if transaction.get("currency") != "MYR":
                    raise ActionError("Unsupported hold currency")
                audit(action, "AUTHORISED")
                if not self.reserve(session, action, txn_id, amount):
                    return ActionResult(action, "DENIED", "Reservation denied")
                data = tools.place_hold(txn_id=txn_id, reason="Verified pending payment",
                                        hours=context.hold_duration_hours, idempotency_key=key)

            else:
                raise ActionError(
                    "Unsupported execution path"
                )

            if not isinstance(data, dict):
                raise ActionError(
                    "Unexpected tool response"
                )

            audit(action, "TOOL_RETURNED")

            session.record_action(
                action, "TOOL_RETURNED"
            )

            return ActionResult(
                action=action,
                outcome="TOOL_RETURNED",
                reason="Simulator response received",
                data=data,
                handover_priority=(
                    decision.handover_priority
                ),
            )
