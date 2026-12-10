"""Baseline A8 emergency protection. All time evidence comes from simulator tickets."""
from dataclasses import replace
from decimal import Decimal

from src.actions import ActionResult, make_idempotency_key
from src.investigation import extract_transactions, parse_amount
from src.risk import assess_risk


class EmergencyHoldService:
    def __init__(self, governance, ledger, policy):
        self.governance = governance
        self.ledger = ledger
        self.policy = policy

    def execute(self, session, tools, context, transaction, ticket_id, audit):
        with session.lock, self.governance.lock:
            rule = self.policy.policy["emergency_hold"]
            blocked = (
                session.closed or session.attacker_detected or session.vulnerable
                or session.requests_human or session.legal_or_media or not session.verified or not context.verified
                or not context.own_account or not context.evidence_confirmed
                or not context.pending_transaction or not callable(audit)
                or self.governance.kill_switch_active or context.kill_switch_active
                or self.governance.get_stage("A-04") != "autonomous"
                or context.stage != "autonomous" or context.action != "A-04"
                or ticket_id not in session.ticket_ids
                or context.actions_taken != session.actions_taken
                or session.failed_verifications >= 2
                or session.incident_context.has_conflict
                or context.confidence < self.policy.policy["confidence"]["autonomous_hold"]
                or any((context.evidence_conflict, context.attacker_detected,
                        context.vulnerable, context.requests_human, context.legal_or_media,
                        context.model_failure, context.tool_failure, context.audit_failure))
            )
            if blocked or not rule["enabled"]:
                return ActionResult("A-04", "HANDOVER", "Emergency safety restriction", handover_priority="P1")
            risk = assess_risk(context.risk_factors, context.amount_at_risk)
            amount = parse_amount(context.action_amount)
            if (risk.band not in rule["allowed_risk_bands"] or amount <= 0
                    or amount > Decimal(str(rule["maximum_amount_myr"]))
                    or amount > context.amount_at_risk
                    or type(context.hold_duration_hours) is not int
                    or not 1 <= context.hold_duration_hours <= rule["maximum_duration_hours"]
                    or context.customer_turns >= self.policy.policy["limits"]["maximum_customer_turns"]):
                return ActionResult("A-04", "HANDOVER", "Emergency eligibility restriction", handover_priority="P1")
            # Preserve every mandatory safety trigger except the high-risk trigger
            # explicitly covered by the emergency rule.
            probe = self.policy.evaluate(replace(context, stage="autonomous"))
            if set(probe.rules) - {"H-01"}:
                return ActionResult("A-04", "HANDOVER", "Mandatory escalation restriction", handover_priority="P1")
            audit("emergency_ticket", "REQUESTED")
            ticket = tools.get_ticket(ticket_id=ticket_id)
            if (not isinstance(ticket, dict) or ticket.get("ticket_id") != ticket_id
                    or ticket.get("status") != "pending" or ticket.get("priority") != "P1"
                    or type(ticket.get("waiting_minutes")) not in {int, float}
                    or not rule["minimum_human_wait_minutes"] <= ticket["waiting_minutes"] < float("inf")
                    or ticket.get("answered_minute") is not None
                    or ticket.get("answered_by") is not None):
                return ActionResult("A-04", "HANDOVER", "Human wait not established", handover_priority="P1")
            audit("emergency_evidence", "REQUESTED")
            records = extract_transactions(tools.get_transactions(limit=20))
            matches = [r for r in records if r.get("txn_id") == transaction.get("txn_id")]
            if (len(matches) != 1 or matches[0] != transaction
                    or transaction.get("status") != "PENDING"
                    or transaction.get("currency") != "MYR"
                    or transaction.get("direction", "OUTGOING") != "OUTGOING"
                    or parse_amount(transaction.get("amount")) != amount):
                return ActionResult("A-04", "HANDOVER", "Pending evidence changed", handover_priority="P1")
            audit("A-04", "EMERGENCY_AUTHORISED")
            if not self.ledger.reserve(session, "A-04", transaction["txn_id"], amount):
                return ActionResult("A-04", "HANDOVER", "Persistent limit or duplicate", handover_priority="P1")
            result = tools.place_hold(
                txn_id=transaction["txn_id"], hours=context.hold_duration_hours,
                reason="A8 emergency: verified pending payment; P1 response overdue",
                idempotency_key=make_idempotency_key(session.case_id, "A-04", transaction["txn_id"]),
            )
            if not isinstance(result, dict):
                raise ValueError("Invalid emergency hold result")
            audit("A-04", "EMERGENCY_TOOL_RETURNED")
            session.record_action("A-04", "EMERGENCY_TOOL_RETURNED")
            notification = {
                "en": "A temporary hold was requested for your reported payment for up to 24 hours. A human will review it and decide whether to release it sooner.",
                "ms": "Sekatan sementara telah diminta bagi pembayaran yang anda laporkan sehingga 24 jam. Pegawai akan menyemaknya dan menentukan sama ada sekatan boleh dilepaskan lebih awal.",
                "manglish": "Temporary hold sudah diminta untuk payment you sehingga 24 hours. Pegawai akan review dan decide sama ada boleh release lebih awal.",
            }
            tools.send_customer_message(notification.get(session.language, notification["en"]))
            audit("emergency_notification", "SENT")
            return ActionResult("A-04", "TOOL_RETURNED", "Emergency hold response received",
                                result, "P1")
