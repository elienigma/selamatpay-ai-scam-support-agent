"""Policy-controlled reviewer gateway for SelamatPay AI."""

from dataclasses import dataclass, field
from decimal import Decimal
from threading import RLock

from src.transaction_confirmation import valid_identifier


@dataclass(frozen=True)
class ReviewerResult:

    outcome: str

    reason: str

    submitted: bool = False

    response: dict | None = field(
        default=None,
        repr=False,
        compare=False,
    )


class ReviewerService:

    def __init__(self, reserve=None, store=None):
        self.store = store
        self.reserve = reserve

        self.lock = RLock()

        self.submitted = set()

    def submit(
        self,
        session,
        tools,
        result,
        autonomy,
        audit,
    ):

        with self.lock:
            with autonomy.lock:

                return self._submit(
                    session,
                    tools,
                    result,
                    autonomy,
                    audit,
                )

    def _submit(
        self,
        session,
        tools,
        result,
        autonomy,
        audit,
    ):

        action = result.action
        context = result.context
        decision = result.decision

        if session.closed:

            return ReviewerResult(
                "BLOCKED",
                "CASE_CLOSED",
            )

        if autonomy.kill_switch_active:

            return ReviewerResult(
                "BLOCKED",
                "KILL_SWITCH_ACTIVE",
            )

        stage = autonomy.get_stage(action)

        if stage == "shadow":

            return ReviewerResult(
                "SHADOW_ONLY",
                "NO_EXECUTABLE_PROPOSAL",
            )

        if stage not in {"approval", "autonomous"}:

            return ReviewerResult(
                "BLOCKED",
                "INVALID_REVIEW_STAGE",
            )

        if context.stage != stage:

            return ReviewerResult(
                "BLOCKED",
                "STAGE_MISMATCH",
            )

        expected = "REQUIRE_APPROVAL"
        if decision.decision != expected:

            return ReviewerResult(
                "BLOCKED",
                "POLICY_NOT_AUTHORISED",
            )

        if result.handover_required:

            return ReviewerResult(
                "BLOCKED",
                "MANDATORY_HANDOVER",
            )

        if action not in {"A-03", "A-04"}:

            return ReviewerResult(
                "BLOCKED",
                "UNSUPPORTED_REVIEW_ACTION",
            )

        if not (
            session.verified is True
            and context.verified is True
            and context.own_account is True
            and context.evidence_confirmed is True
        ):

            return ReviewerResult(
                "BLOCKED",
                "INSUFFICIENT_EVIDENCE",
            )

        if (
            context.evidence_conflict
            or context.attacker_detected
            or context.vulnerable
            or context.requests_human
            or context.legal_or_media
            or context.model_failure
            or context.tool_failure
            or context.audit_failure
            or context.kill_switch_active
        ):

            return ReviewerResult(
                "BLOCKED",
                "SAFETY_RESTRICTION",
            )

        if (
            session.actions_taken >= 5
            or context.actions_taken
            != session.actions_taken
        ):

            return ReviewerResult(
                "BLOCKED",
                "ACTION_LIMIT",
            )

        if not callable(audit):

            return ReviewerResult(
                "BLOCKED",
                "AUDIT_REQUIRED",
            )

        evidence = result.evidence

        if (
            not evidence.confirmed
            or evidence.conflict
            or not isinstance(
                evidence.transaction,
                dict,
            )
        ):

            return ReviewerResult(
                "BLOCKED",
                "TRANSACTION_NOT_CONFIRMED",
            )

        transaction = evidence.transaction

        txn_id = transaction.get("txn_id")

        if not valid_identifier(txn_id):

            return ReviewerResult(
                "BLOCKED",
                "INVALID_TRANSACTION",
            )

        if transaction.get("currency") != "MYR":

            return ReviewerResult(
                "BLOCKED",
                "INVALID_CURRENCY",
            )

        amount = evidence.amount

        if (
            not isinstance(amount, Decimal)
            or not amount.is_finite()
            or amount <= 0
            or amount != context.action_amount
        ):

            return ReviewerResult(
                "BLOCKED",
                "INVALID_AMOUNT",
            )

        status = evidence.status

        if transaction.get("status") != status:

            return ReviewerResult(
                "BLOCKED",
                "STATUS_CONFLICT",
            )

        if action == "A-03":

            if status not in {
                "COMPLETED",
                "FAILED_DEBITED",
            }:

                return ReviewerResult(
                    "BLOCKED",
                    "INVALID_DISPUTE_STATUS",
                )

            args = {
                "txn_id": txn_id,
                "description": (
                    "Verified customer dispute "
                    "requiring human review"
                ),
            }

        else:

            if (
                status != "PENDING"
                or not context.pending_transaction
            ):

                return ReviewerResult(
                    "BLOCKED",
                    "TRANSACTION_NOT_PENDING",
                )

            if self.reserve is None:
                return ReviewerResult("BLOCKED", "HOLD_SAFETY_GATE")
            if (type(context.hold_duration_hours) is not int
                    or not 1 <= context.hold_duration_hours <= 24):
                return ReviewerResult("BLOCKED", "INVALID_HOLD_DURATION")
            args = {"txn_id": txn_id, "reason": "Verified pending payment",
                    "hours": context.hold_duration_hours}

        key = (
            session.case_id,
            action,
            txn_id,
        )

        if key in self.submitted:

            return ReviewerResult(
                "BLOCKED",
                "DUPLICATE_PROPOSAL",
            )

        priority = (
            decision.handover_priority
            or "P3"
        )

        if priority not in {"P1", "P2", "P3"}:

            return ReviewerResult(
                "BLOCKED",
                "INVALID_PRIORITY",
            )

        audit(
            "reviewer_proposal",
            "REQUESTED",
        )

        # Reserve before the network call.
        # An uncertain response must not trigger
        # an automatic duplicate submission.

        if self.reserve is not None:
            if not self.reserve(session, action, txn_id, amount):
                return ReviewerResult("BLOCKED", "RESERVATION_DENIED")
        else:
            self.submitted.add(key)

        if self.store and not self.store.create(session.case_id, action, txn_id):
            return ReviewerResult("BLOCKED", "DUPLICATE_PROPOSAL")
        response = tools.propose_action(
            action=action,
            args=args,
            reason="Verified transaction requires review",
            priority=priority,
            wait_minutes=0,
        )

        if not isinstance(response, dict) or not valid_identifier(response.get("proposal_id")):

            raise ValueError(
                "Invalid reviewer response"
            )

        if self.store:
            self.store.update(session.case_id, action, txn_id, "PENDING", response["proposal_id"])
        if hasattr(session, "ticket_ids") and response["proposal_id"] not in session.ticket_ids:
            session.ticket_ids.append(response["proposal_id"])
        audit("reviewer_proposal", "TOOL_RETURNED")

        return ReviewerResult(
            outcome="SUBMITTED",
            reason="REVIEWER_RESPONSE_RECEIVED",
            submitted=True,
            response=response,
        )