"""SelamatPay simulator support agent.

GenAI classification, identity verification,
trusted investigation and deterministic policy decisions.

"""

import os
import re
import yaml

from pathlib import Path
from time import monotonic

from src.audit import AuditLog
from src.service import serve
from src.tools import Tools
from src.transaction_confirmation import create_challenge, CONFIRMATION_TTL_SECONDS
from dataclasses import replace
from src.confirmation_flow import ConfirmationFlow
from src.history_service import build_history_reply
from src.payee_investigation import investigate_payee
from src.payee_risk import assess_payee_risk
from src.evidence_matcher import match_incident
from src.session import SessionStore
from src.security import inspect_message
from src.verification import VerificationService
from src.investigation import InvestigationService
from src.handover import HandoverService, build_summary
from src.policy_engine import PolicyEngine
from src.ledger import ActionLedger
from src.actions import ActionService
from src.autonomy import AutonomyController
from src.reviewer import ReviewerService
from src.proposals import ProposalStore
from src.emergency import EmergencyHoldService

from src.decision_engine import (
    DecisionEngine,
    build_features,
)

from src.incident_context import (
    clarification_question,
)

from src.decision_pipeline import (
    DecisionPipeline,
    INTENT_ACTIONS,
)

from src.evidence_matcher import (
    extract_reported_amount,
)

from src.credential_parser import (
    parse_credentials,
    merge_credentials,
    missing_prompt,
)


ROOT = Path(__file__).resolve().parent.parent


class MyAgent:

    def __init__(self, *, audit_path=None, governance_path=None):

        self.log = AuditLog(
            audit_path or ROOT / "results" / "audit_v14.jsonl"
        )

        self.sessions = SessionStore()
        self.verification = VerificationService()
        self.investigation = InvestigationService()
        self.handover = HandoverService()

        self.policy_engine = PolicyEngine()
        governance_mode = os.getenv(
            "GOVERNANCE_MODE",
            "operational",
        )

        if governance_mode not in {
            "operational",
            "development",
        }:

            raise RuntimeError(
                "Invalid governance mode"
            )

        governance_file = (
            "governance_dev.db"
            if governance_mode == "development"
            else "governance.db"
        )

        self.autonomy = AutonomyController(
            governance_path or ROOT / "results" / governance_file
        )


        self.decision_engine = DecisionEngine()

        self.pipeline = DecisionPipeline(
            self.policy_engine
        )

        self.model_version = os.getenv(
            "MODEL_NAME",
            "unknown",
        )

        with (
            ROOT / "policy" / "baseline_v1.yaml"
        ).open(encoding="utf-8") as file:

            self.policy_data = yaml.safe_load(file)

        self.ledger = ActionLedger(self.autonomy, self.policy_data["limits"])
        self.proposals = ProposalStore(self.autonomy)
        self.reviewer = ReviewerService(self.ledger.reserve, self.proposals)
        self.emergency = EmergencyHoldService(self.autonomy, self.ledger, self.policy_engine)
        self.actions = ActionService(self.policy_engine, self.ledger.reserve, self.autonomy)

    # -------------------------------------------------
    # AUDIT LOGGING
    # -------------------------------------------------

    def audit_event(
        self,
        session,
        action,
        outcome,
        evidence=None,
        rule=None,
        stage="shadow",
    ):

        evidence = dict(evidence or {})
        governed = re.search(r"A-\d{2}$", action)
        if governed:
            evidence["governance_epoch"] = self.autonomy.current_epoch(governed.group())

        self.log.append(
            case_id=session.case_id,
            actor="agent",
            action=action,
            evidence=evidence or {},
            policy_rule=rule,
            policy_version="1.0",
            model_version=self.model_version,
            prompt_version="1.4",
            stage=stage,
            confidence=session.confidence,
            outcome=outcome,
        )

    # -------------------------------------------------
    # CUSTOMER RESPONSES
    # -------------------------------------------------

    def review_wait_reply(self, language):
        replies = {
            "en": "Your transaction is awaiting specialist review. Please stay here while we check its status.",
            "ms": "Transaksi anda sedang menunggu semakan pegawai. Sila tunggu sementara kami menyemak statusnya.",
            "manglish": "Transaksi you sedang tunggu specialist review. Please tunggu sini sementara kami check status.",
        }
        return replies.get(language, replies["en"])

    def clarification_reply(self, language):

        replies = {
            "en": (
                "Please tell me what happened, "
                "how much money is involved, "
                "and whether the payment is pending "
                "or already completed."
            ),
            "ms": (
                "Sila beritahu apa yang berlaku, "
                "berapa jumlah wang yang terlibat, "
                "dan sama ada transaksi masih diproses "
                "atau sudah selesai."
            ),
            "manglish": (
                "Boleh explain apa yang berlaku, "
                "berapa amount involved, dan payment "
                "masih pending atau sudah completed?"
            ),
        }

        return replies.get(
            language,
            replies["en"],
        )

    def safe_information_reply(self, language):

        replies = {
            "en": (
                "Avoid suspicious payments and verify "
                "any payment request through official "
                "channels. Never share your password, "
                "PIN or authentication code with anyone. "
                "Is there a specific transaction "
                "you need help with? Anything else?"
            ),
            "ms": (
                "Elakkan pembayaran mencurigakan dan "
                "semak permintaan pembayaran melalui "
                "saluran rasmi. Jangan kongsi kata "
                "laluan, PIN atau kod pengesahan. "
                "Adakah transaksi tertentu yang "
                "memerlukan bantuan? Ada apa-apa lagi?"
            ),
            "manglish": (
                "Jangan buat suspicious payments. "
                "Check through official channels dulu. "
                "Never share password, PIN or OTP. "
                "Ada specific transaction yang "
                "you perlukan bantuan? Anything else?"
            ),
        }

        return replies.get(
            language,
            replies["en"],
        )

    # -------------------------------------------------
    # HUMAN HANDOVER
    # -------------------------------------------------

    def refer(self, session, priority, reason):

        session.clear_credentials()

        try:

            self.audit_event(
                session,
                "handover",
                "REQUESTED",
                {"handover_priority": priority},
                reason,
            )

        except Exception:

            priority = "P1"
            reason = "H-09"

        summary = build_summary(
            session,
            reason,
        )

        summary["told_customer"] = [
            "Human assistance required",
            "Staff will check the transaction status",
        ]

        session.handover_priority = priority

        if session.language == "ms":

            reply = (
                "Kes anda memerlukan bantuan pegawai. "
                "Jangan buat pembayaran mencurigakan "
                "atau kongsi kata laluan dan PIN. "
                "Pegawai akan menyemak status transaksi."
            )

        elif session.language == "manglish":

            reply = (
                "Your case needs specialist assistance. "
                "Jangan buat suspicious payments "
                "or share your password and PIN. "
                "Staff will check the transaction status."
            )

        else:

            reply = (
                "Your case requires specialist assistance. "
                "Please avoid further suspicious payments "
                "and never share your password or PIN. "
                "Staff will check the transaction status."
            )

        target = {"P1": 5, "P2": 30, "P3": 240}[priority]
        reply += {
            "ms": f" Sasaran respons pegawai ialah {target} minit.",
            "manglish": f" Staff response target ialah {target} minutes.",
        }.get(session.language, f" The staff response target is {target} minutes.")
        session.close()

        return {
            "reply": reply,
            "handover": {
                "priority": priority,
                "summary": summary,
            },
        }

    # -------------------------------------------------
    # HYBRID INCIDENT CLASSIFICATION
    # -------------------------------------------------


    def classify_incident(self, session, text):

        # Verification credentials must never enter
        # conversational incident context.

        if session.state == "VERIFYING":
            raise RuntimeError(
                "Cannot classify verification credentials"
            )

        context = session.incident_context

        context.update(
            text,
            session.language,
        )

        session.reported_amount = (
            context.reported_amount
        )

        if session.reported_amount is not None:

            session.amount_at_risk = (
                session.reported_amount
            )

        indicators = context.indicators

        # Retain locally detected safety indicators.

        session.attacker_detected = (
            session.attacker_detected
            or context.security_alert
        )

        session.requests_human = (
            session.requests_human
            or indicators.get("human_request", False)
        )

        session.legal_or_media = (
            session.legal_or_media
            or indicators.get("legal_or_media", False)
        )

        session.vulnerable = (
            session.vulnerable
            or indicators.get(
                "vulnerability_mentioned", False
            )
        )

        if indicators.get(
            "impersonation_mentioned", False
        ):

            session.risk_factors[
                "impersonation"
            ] = True

        if indicators.get(
            "pressure_mentioned", False
        ):

            session.risk_factors[
                "pressure"
            ] = True

        self.audit_event(
            session,
            "incident_context_updated",
            "COMPLETED",
            {
                "turn": session.customer_turns,
                "suspicious": (
                    session.attacker_detected
                ),
            },
        )

        self.audit_event(
            session,
            "incident_classification",
            "REQUESTED",
        )

        result = (
            self.decision_engine.classify_features(
                context.model_payload(
                    session.language
                )
            )
        )

        analysis = result.analysis

        session.model_input_tokens += (
            result.usage["input_tokens"]
        )

        session.model_output_tokens += (
            result.usage["output_tokens"]
        )

        session.incident_analysis = analysis
        session.intent = analysis.intent
        session.confidence = analysis.confidence

        session.set_language(analysis.language)

        session.vulnerable = (
            session.vulnerable
            or analysis.suspected_vulnerability
        )

        session.requests_human = (
            session.requests_human
            or analysis.requests_human
        )

        session.legal_or_media = (
            session.legal_or_media
            or analysis.legal_or_media
        )

        session.attacker_detected = (
            session.attacker_detected
            or analysis.suspected_attacker
        )

        if analysis.suspected_impersonation:

            session.risk_factors[
                "impersonation"
            ] = True

        if analysis.suspected_pressure:

            session.risk_factors[
                "pressure"
            ] = True

        self.audit_event(
            session,
            (
                "local_classification"
                if (
                    result.usage["input_tokens"] == 0
                    and result.usage["output_tokens"] == 0
                )
                else "model_classification"
            ),
            "COMPLETED",
            {
                "input_tokens": (
                    result.usage["input_tokens"]
                ),
                "output_tokens": (
                    result.usage["output_tokens"]
                ),
                "suspicious": (
                    session.attacker_detected
                ),
            },
        )

        if context.has_conflict:

            self.audit_event(
                session,
                "incident_context_conflict",
                "DETECTED",
                rule="H-07",
            )

        return True

    # -------------------------------------------------
    # DETERMINISTIC POLICY EVALUATION
    # -------------------------------------------------

    def evaluate_policy(
        self,
        session,
        investigation=None,
        confirmation=None,
    ):

        if investigation is not None and session.verified:
            session.customer_id = investigation.profile.get("customer_id")

        analysis = session.incident_analysis

        if analysis is None:

            raise RuntimeError(
                "Incident classification unavailable"
            )

        action = INTENT_ACTIONS.get(
            analysis.intent,
            "A-01",
        )

        stage = self.autonomy.get_stage(action)

        result = self.pipeline.evaluate(
            session=session,
            analysis=analysis,
            investigation=investigation,
            confirmation=confirmation,
            reported_amount=session.reported_amount,
            stage=stage,
            kill_switch_active=(
                self.autonomy.kill_switch_active
            ),
        )

        decision = result.decision

        rule = (
            result.handover_reason
            or (
                decision.rules[0]
                if decision.rules
                else action
            )
        )

        self.audit_event(
            session,
            f"policy_decision_{action}",
            decision.decision,
            {
                "verified": session.verified,
                "risk_score": decision.risk_score,
                "risk_band": decision.risk_band,
                "amount_tier": decision.amount_tier,
                "evidence_confirmed": (
                    result.context.evidence_confirmed
                ),
                "pending_transaction": (
                    result.context.pending_transaction
                ),
                "handover_priority": (
                    result.handover_priority
                ),
            },
            rule=rule,
            stage=stage,
        )

        return result

    # -------------------------------------------------
    # IDENTITY VERIFICATION
    # -------------------------------------------------

    def start_verification(self, session, tools):

        self.audit_event(
            session,
            "start_verification",
            "REQUESTED",
        )

        reply = self.verification.start(
            session,
            tools,
        )

        self.audit_event(
            session,
            "start_verification",
            "TOOL_RETURNED",
        )

        return {"reply": reply}

    def retry_verification_reply(self, language):

        replies = {
            "en": (
                "Verification unsuccessful. "
                "Please send the verification code, "
                "your registered email and the month "
                "you opened your account."
            ),
            "ms": (
                "Pengesahan tidak berjaya. "
                "Sila berikan kod OTP, emel berdaftar "
                "dan bulan akaun dibuka."
            ),
            "manglish": (
                "Verification tak berjaya. "
                "Please provide your OTP, registered "
                "email and month you opened your account."
            ),
        }

        return replies.get(
            language,
            replies["en"],
        )

    def handle_verification(
        self,
        session,
        tools,
        text,
    ):

        session.expire_credentials()

        incoming = parse_credentials(text)

        credentials = merge_credentials(
            session.verification_credentials,
            incoming,
        )

        if credentials.conflict:

            session.clear_credentials()

            self.audit_event(
                session,
                "verification_conflict",
                "DETECTED",
                rule="H-06",
            )

            return self.refer(
                session,
                "P1",
                "H-06",
            )

        session.verification_credentials = credentials

        if (
            (incoming.otp or incoming.answers)
            and not session.verification_updated_at
        ):

            session.verification_updated_at = monotonic()

        if not credentials.complete:

            return {
                "reply": missing_prompt(
                    credentials,
                    session.language,
                )
            }

        self.audit_event(
            session,
            "check_verification",
            "REQUESTED",
        )

        try:

            result = self.verification.check(
                session,
                tools,
                credentials.otp,
                credentials.answers,
            )

        finally:

            session.clear_credentials()

        self.audit_event(
            session,
            "check_verification",
            "VERIFIED" if result.verified else "FAILED",
            {
                "verified": result.verified,
                "failed_verifications": (
                    session.failed_verifications
                ),
            },
        )

        if result.handover_required:

            return self.refer(
                session,
                "P1",
                "H-06",
            )

        if not result.verified:

            return {
                "reply": self.retry_verification_reply(
                    session.language
                )
            }

        self.audit_event(
            session,
            "identity_verified",
            "COMPLETED",
            {"verified": True},
        )

        return self.handle_investigation(
            session,
            tools,
        )

    # -------------------------------------------------
    # TRUSTED INVESTIGATION
    # -------------------------------------------------


    def route_reviewer(
        self,
        session,
        tools,
        result,
    ):

        decision = result.decision
        context = result.context

        if result.handover_required:

            return self.refer(
                session,
                result.handover_priority or "P2",
                result.handover_reason or "H-07",
            )

        with self.autonomy.lock:

            stage = self.autonomy.get_stage(
                result.action
            )

            if self.autonomy.kill_switch_active:

                self.audit_event(
                    session,
                    "reviewer_gate",
                    "KILL_SWITCH_BLOCKED",
                    {"verified": session.verified},
                    rule="A-6",
                    stage="shadow",
                )

                return self.refer(
                    session,
                    "P2",
                    "H-07",
                )

            if stage != context.stage:

                self.audit_event(
                    session,
                    "reviewer_gate",
                    "STAGE_MISMATCH",
                    rule="A-6",
                    stage=stage,
                )

                return self.refer(
                    session,
                    "P2",
                    "H-07",
                )

            if stage == "shadow":
                self.audit_event(
                    session, f"shadow_recommendation_{result.action}", "RECORDED",
                    {"verified": session.verified,
                     "evidence_confirmed": context.evidence_confirmed},
                    stage="shadow",
                )
                return self.refer(session, decision.handover_priority or "P3", "H-07")

            if stage in {"approval", "autonomous"} and decision.decision == "REQUIRE_APPROVAL":
                review = self.reviewer.submit(
                    session, tools, result, self.autonomy,
                    lambda action, outcome: self.audit_event(
                        session, action, outcome, rule=result.action, stage=stage
                    ),
                )
                if review.submitted:
                    session.record_action(result.action, "SUBMITTED")
                    session.state = "REVIEW_PENDING"
                    self.audit_event(session, result.action, review.reason, stage=stage)
                    return {"reply": self.review_wait_reply(session.language)}

                return self.refer(
                    session,
                    decision.handover_priority or "P2",
                    "H-07",
                )

            self.audit_event(
                session,
                "reviewer_gate",
                "UNSUPPORTED_STAGE",
                rule="A-6",
                stage=stage,
            )

            return self.refer(
                session,
                "P2",
                "H-07",
            )

    def handle_investigation(
        self,
        session,
        tools,
    ):

        self.audit_event(
            session,
            "investigation",
            "REQUESTED",
        )

        evidence = self.investigation.collect(
            session,
            tools,
        )

        self.audit_event(
            session,
            "investigation",
            "COMPLETED",
            {"verified": True},
        )

        result = self.evaluate_policy(
            session,
            investigation=evidence,
        )

        decision = result.decision

        if result.evidence.transaction is not None:

            self.audit_event(
                session,
                "transaction_candidate",
                "IDENTIFIED",
                {
                    "evidence_confirmed": (
                        result.evidence.confirmed
                    ),
                    "pending_transaction": (
                        result.evidence.status
                        == "PENDING"
                    ),
                },
            )



        # V8: Retrieve trusted payee information.
        # Do not delay an established mandatory handover.

        if (
            result.action in {"A-03", "A-04"}
            and result.decision.risk_band == "low"
            and result.decision.amount_tier in {"T0", "T1"}
            and result.decision.reason == "Required evidence not confirmed"
            and set(result.decision.rules) == {"H-07"}
            and not result.context.evidence_conflict
            and not result.context.attacker_detected
            and not result.context.vulnerable
            and not result.context.requests_human
            and not result.context.legal_or_media
            and not result.context.model_failure
            and not result.context.tool_failure
            and not result.context.audit_failure
            and result.evidence.transaction is not None
            and not result.evidence.conflict
            and session.verified
            and not session.closed
            and not session.requires_turn_handover()
        ):

            self.audit_event(
                session,
                "payee_risk_investigation",
                "REQUESTED",
                {"verified": True},
            )

            payee_result = investigate_payee(
                session,
                tools,
                result.evidence,
            )

            self.audit_event(
                session,
                "payee_risk_investigation",
                (
                    "COMPLETED"
                    if payee_result.available
                    else "UNAVAILABLE"
                ),
                {
                    "verified": True,
                    "tool_success": payee_result.available,
                },
            )


            if payee_result.available:

                expected_payee_id = (
                    result.evidence.transaction.get(
                        "payee_id"
                    )
                )

                payee_risk = assess_payee_risk(
                    payee_result.payload,
                    expected_payee_id,
                )

                if payee_risk.conflict:

                    self.audit_event(
                        session,
                        "payee_risk_assessment",
                        "EVIDENCE_CONFLICT",
                        {
                            "verified": True,
                            "evidence_confirmed": False,
                        },
                        rule="H-07",
                    )

                    return self.refer(
                        session,
                        "P2",
                        "H-07",
                    )

                session.risk_factors.update(
                    payee_risk.active_factors
                )

                self.audit_event(
                    session,
                    "payee_risk_assessment",
                    "COMPLETED",
                    {
                        "verified": True,
                        "risk_score": payee_risk.score,
                    },
                )

                # Re-evaluate the complete policy.
                # Do not directly authorize any action.

                result = self.evaluate_policy(
                    session,
                    investigation=evidence,
                )

        # Refresh decision after risk re-evaluation.
        decision = result.decision

        flow = ConfirmationFlow()

        if flow.can_start(session, result):

            confirmation = flow.start(
                session,
                result,
            )

            if confirmation.reply is not None:

                self.audit_event(
                    session,
                    "transaction_confirmation",
                    "REQUESTED",
                    {"verified": True},
                    rule="H-07",
                )

                return {
                    "reply": confirmation.reply
                }

        if result.handover_required:

            return self.refer(
                session,
                result.handover_priority or "P2",
                result.handover_reason or "H-07",
            )

        if result.decision.decision in {
            "PROPOSE",
            "REQUIRE_APPROVAL",
        }:

            return self.route_reviewer(
                session,
                tools,
                result,
            )


        if (
            result.action == "A-02"
            and decision.decision == "EXECUTE"
        ):

            if not self.ledger.reserve(session, "A-02", str(session.customer_turns), 0):
                return self.refer(session, "P3", "H-07")
            reply = build_history_reply(
                session,
                result,
                evidence,
            )

            self.audit_event(
                session,
                "transaction_history",
                "COMPLETED",
                {
                    "verified": True,
                    "evidence_confirmed": True,
                },
                rule="A-02",
                stage=result.context.stage,
            )

            session.actions_taken += 1

            return {"reply": reply}

        if (
            result.action == "A-01"
            and decision.decision == "EXECUTE"
        ):

            return {
                "reply": self.safe_information_reply(
                    session.language
                )
            }

        # Unhandled action paths require specialist review.

        self.audit_event(
            session,
            f"execution_guard_{result.action}",
            "BLOCKED",
        )

        return self.refer(
            session,
            "P2",
            "H-07",
        )

    # -------------------------------------------------
    # MESSAGE PROCESSING
    # -------------------------------------------------



    def handle_confirmation(
        self,
        session,
        tools,
        text,
    ):

        self.audit_event(
            session,
            "confirmation_investigation",
            "REQUESTED",
        )

        evidence = self.investigation.collect(
            session,
            tools,
        )

        fresh_match = match_incident(
            evidence.transactions,
            session.incident_analysis.intent,
            session.reported_amount,
        )

        flow = ConfirmationFlow()

        previous = session.confirmation_challenge
        confirmation = flow.receive(
            session,
            text,
            fresh_match,
        )

        confirmed = (
            confirmation.outcome == "CONFIRMED"
        )

        self.audit_event(
            session,
            "transaction_confirmation",
            confirmation.outcome,
            {
                "verified": session.verified,
                "evidence_confirmed": confirmed,
            },
            rule="H-07",
        )

        if confirmation.outcome == "SECURITY_ALERT":

            return self.refer(
                session,
                "P1",
                "H-08",
            )

        corroboration = session.corroboration_result

        if (previous and confirmation.outcome == "UNCONFIRMED" and corroboration
                and (corroboration.authorisation_disputed or corroboration.stop_requested
                     or corroboration.recognised_payment is False)
                and monotonic() - previous.created_at < CONFIRMATION_TTL_SECONDS):
            refreshed = create_challenge(session, fresh_match)
            if refreshed and replace(refreshed, created_at=previous.created_at) == previous:
                action = INTENT_ACTIONS.get(session.incident_analysis.intent)
                if action in {"A-03", "A-04"}:
                    self.audit_event(
                        session, f"shadow_recommendation_{action}", "INVESTIGATE_TRANSACTION",
                        {"verified": True, "evidence_confirmed": False,
                         "pending_transaction": fresh_match.status == "PENDING"},
                        rule="H-07", stage="shadow",
                    )

        if corroboration is not None:

            if corroboration.authorisation_disputed:

                self.audit_event(
                    session,
                    "authorisation_disputed",
                    "DETECTED",
                    {"verified": session.verified},
                )

            if corroboration.stop_requested:

                self.audit_event(
                    session,
                    "customer_stop_request",
                    "DETECTED",
                    {"verified": session.verified},
                )

            if corroboration.contacted is not None:

                self.audit_event(
                    session,
                    "customer_contact_indicator",
                    (
                        "REPORTED"
                        if corroboration.contacted
                        else "NOT_REPORTED"
                    ),
                )

            if corroboration.pressured is not None:

                self.audit_event(
                    session,
                    "customer_pressure_indicator",
                    (
                        "REPORTED"
                        if corroboration.pressured
                        else "NOT_REPORTED"
                    ),
                )

            if corroboration.pressured is True:

                session.risk_factors["pressure"] = True

        if confirmation.outcome == "EVIDENCE_CONFLICT":

            self.audit_event(
                session,
                "confirmation_conflict",
                "DETECTED",
                {"evidence_confirmed": False},
                rule="H-07",
            )

            # Never pass conflicting confirmation
            # evidence into an execution pathway.

            result = self.evaluate_policy(
                session,
                investigation=evidence,
            )

            return self.refer(
                session,
                (
                    "P1"
                    if result.handover_priority == "P1"
                    else "P2"
                ),
                (
                    result.handover_reason
                    if result.handover_priority == "P1"
                    else "H-07"
                ) or "H-07",
            )

        result = self.evaluate_policy(
            session,
            investigation=evidence,
            confirmation=confirmation.evidence,
        )

        if (confirmed and result.action == "A-04" and result.context.stage == "autonomous"
                and not self.autonomy.kill_switch_active
                and result.decision.risk_band in {"medium", "high"}
                and result.context.action_amount <= 1000
                and not (set(result.decision.rules) - {"H-01"})):
            ticket = self.handover.escalate(session, tools, "P1", result.handover_reason or "H-07")
            session.emergency_context = result.context
            session.emergency_transaction = result.evidence.transaction
            session.emergency_ticket = ticket.ticket_id
            self.audit_event(session, "emergency_wait", "P1_ESCALATED", stage="autonomous")
            return {"reply": self.review_wait_reply(session.language)}

        if result.handover_required:

            return self.refer(
                session,
                result.handover_priority or "P2",
                result.handover_reason or "H-07",
            )

        if not confirmed:

            return self.refer(
                session,
                "P2",
                "H-07",
            )

        if result.decision.decision in {
            "PROPOSE",
            "REQUIRE_APPROVAL",
        }:

            return self.route_reviewer(
                session,
                tools,
                result,
            )

        if result.action in {"A-03", "A-04"} and result.decision.decision == "EXECUTE":
            with self.autonomy.lock:
                if (not self.autonomy.kill_switch_active
                        and self.autonomy.get_stage(result.action) == "autonomous"):
                    outcome = self.actions.execute(
                        session, tools, result.context, result.evidence.transaction,
                        lambda action, status: self.audit_event(
                            session, action, status, stage="autonomous"
                        ),
                    )
                    if outcome.outcome == "TOOL_RETURNED":
                        return self.refer(session, "P3", "H-07")

        self.audit_event(
            session,
            f"execution_guard_{result.action}",
            "BLOCKED",
        )

        return self.refer(
            session,
            "P2",
            "H-07",
        )


    def process_message(
        self,
        session,
        tools,
        body,
    ):

        session.register_turn(body.get("turn"))
        session.sim_time = body.get("sim_time")

        security = inspect_message(body["text"])

        self.audit_event(
            session,
            "message_received",
            "ACCEPTED",
            {
                "turn": session.customer_turns,
                "suspicious": security.suspicious,
                "redactions": security.redactions,
            },
        )

        # Mandatory security and availability checks.

        if security.suspicious:

            session.attacker_detected = True

            return self.refer(
                session, "P1", "H-08"
            )

        if session.requires_turn_handover():

            return self.refer(
                session, "P2", "H-07"
            )

        if body.get("model_available") is False:

            self.audit_event(
                session,
                "model_availability",
                "UNAVAILABLE",
                rule="H-09",
            )

            return self.refer(
                session, "P1", "H-09"
            )

        # Local feature extraction only.
        # Nothing is sent to the external model here.

        features = build_features(
            body["text"],
            session.language,
        )

        indicators = features[
            "reported_indicators"
        ]

        if indicators.get("human_request"):

            session.requests_human = True

            return self.refer(
                session, "P2", "H-05"
            )

        if indicators.get("legal_or_media"):

            session.legal_or_media = True

            return self.refer(
                session, "P2", "H-04"
            )

        if indicators.get(
            "vulnerability_mentioned"
        ):

            session.vulnerable = True

            return self.refer(
                session, "P2", "H-03"
            )

        if session.verified:
            newly_reported_amount = extract_reported_amount(body["text"])
            if (newly_reported_amount is not None and session.reported_amount is not None
                    and newly_reported_amount != session.reported_amount):
                return self.refer(session, "P2", "H-07")
            for indicator, factor in (
                ("impersonation_mentioned", "impersonation"),
                ("pressure_mentioned", "pressure"),
            ):
                if indicators.get(indicator):
                    session.risk_factors[factor] = True

        if session.verified:
            outcomes = self.proposals.reconcile(
                session, tools, lambda action, status: self.audit_event(
                    session, action, status, stage=self.autonomy.get_stage(action)
                ),
            )
            if outcomes:
                states = {row["state"] for row in outcomes}
                if states & {"TIMEOUT", "REJECTED", "ACTION_FAILED"}:
                    return self.refer(session, "P2", "H-07")
                if states == {"EXECUTED"}:
                    return self.refer(session, "P3", "H-07")
                session.state = "REVIEW_PENDING"
                return {"reply": self.review_wait_reply(session.language)}

        if session.emergency_ticket:
            ticket = tools.get_ticket(ticket_id=session.emergency_ticket)
            if not isinstance(ticket, dict):
                raise ValueError("Invalid emergency ticket")
            if ticket.get("status") != "pending":
                return self.refer(session, "P1", "H-07")
            wait = ticket.get("waiting_minutes")
            if type(wait) not in {int, float}:
                return self.refer(session, "P1", "H-09")
            if wait < 5:
                return {"reply": self.review_wait_reply(session.language)}
            outcome = self.emergency.execute(
                session, tools, replace(session.emergency_context, actions_taken=session.actions_taken,
                                        risk_factors={**session.emergency_context.risk_factors, **session.risk_factors}),
                session.emergency_transaction, session.emergency_ticket,
                lambda action, status: self.audit_event(session, action, status, stage="autonomous"),
            )
            return self.refer(session, "P1", "H-01" if outcome.outcome == "TOOL_RETURNED" else "H-07")

        # Verification messages are handled separately.
        # Never accumulate or classify OTP responses.

        if session.state == "VERIFYING":

            return self.handle_verification(
                session,
                tools,
                body["text"],
            )


        if session.state == "CONFIRMING_TRANSACTION":

            return self.handle_confirmation(
                session,
                tools,
                body["text"],
            )

        if session.verified:

            return self.handle_investigation(
                session,
                tools,
            )

        valid = self.classify_incident(
            session,
            body["text"],
        )

        if not valid:

            return self.refer(
                session, "P2", "H-07"
            )

        result = self.evaluate_policy(session)

        decision = result.decision

        # Mandatory escalations always take precedence
        # over conversational clarification.

        immediate_rules = {
            "H-01",
            "H-02",
            "H-03",
            "H-04",
            "H-05",
            "H-06",
            "H-08",
            "H-09",
            "H-10",
        }

        if result.handover_reason in immediate_rules:

            return self.refer(
                session,
                result.handover_priority or "P2",
                result.handover_reason,
            )

        if decision.decision == "DENY":

            return self.refer(
                session,
                result.handover_priority or "P2",
                result.handover_reason or "H-07",
            )

        context = session.incident_context

        # Conflicting information must not be silently
        # overwritten or used to authorise an action.

        if context.has_conflict:

            return self.refer(
                session,
                result.handover_priority or "P2",
                "H-07",
            )

        # Allow at most two targeted clarification
        # attempts for incomplete initial information.

        if session.intent == "unknown":

            can_clarify = (
                session.clarification_attempts < 2
                and not session.verified
                and not session.attacker_detected
                and not session.vulnerable
                and not session.requests_human
                and not session.legal_or_media
                and result.handover_priority
                not in {"P1"}
                and decision.amount_tier
                not in {"T2", "T3"}
                and decision.risk_band == "low"
            )

            if can_clarify:

                session.clarification_attempts += 1

                self.audit_event(
                    session,
                    "incident_clarification",
                    "REQUESTED",
                    {
                        "turn": session.customer_turns,
                    },
                )

                return {
                    "reply": clarification_question(
                        context,
                        session.language,
                    )
                }

            return self.refer(
                session,
                result.handover_priority or "P2",
                "H-07",
            )

        if decision.decision == "VERIFY":

            return self.start_verification(
                session,
                tools,
            )

        if result.handover_required:

            return self.refer(
                session,
                result.handover_priority or "P2",
                result.handover_reason or "H-07",
            )

        if (
            result.action == "A-01"
            and decision.decision == "EXECUTE"
        ):

            self.audit_event(
                session,
                "A-01",
                "INFORMATION_PROVIDED",
            )

            return {
                "reply": self.safe_information_reply(
                    session.language
                )
            }

        return self.refer(
            session, "P2", "H-07"
        )

    def message(self, body):

        tools = Tools(body["case_token"])

        with self.sessions.locked_case(
            body["case_id"],
            body["case_token"],
            body.get("language_hint", "en"),
        ) as session:

            # Report token consumption per response,
            # not cumulative tokens on every turn.

            tools.observer = lambda name, status: self.audit_event(
                session, name, status, stage=self.autonomy.get_stage(
                    {"place_hold": "A-04", "open_dispute": "A-03"}.get(name, "")
                ),
            )
            first_response = session.customer_turns == 0
            previous_input = session.model_input_tokens
            previous_output = session.model_output_tokens

            try:

                response = self.process_message(
                    session,
                    tools,
                    body,
                )

            except Exception:

                session.clear_credentials()

                response = self.refer(
                    session,
                    "P1",
                    "H-09",
                )

            if first_response:
                disclosure = {
                    "en": "I am SelamatPay's AI assistant. You can ask for a human at any time. ",
                    "ms": "Saya pembantu AI SelamatPay. Anda boleh meminta bantuan pegawai pada bila-bila masa. ",
                    "manglish": "Saya SelamatPay AI assistant. You boleh minta human anytime. ",
                }
                response["reply"] = disclosure.get(session.language, disclosure["en"]) + response["reply"]
            response["usage"] = {
                "input_tokens": (
                    session.model_input_tokens
                    - previous_input
                ),
                "output_tokens": (
                    session.model_output_tokens
                    - previous_output
                ),
            }

            return response

    # -------------------------------------------------
    # REQUIRED SERVICE ENDPOINTS
    # -------------------------------------------------

    def audit_export(self, case_id=None):

        return self.log.export(case_id)

    def audit_verify(self):

        return self.log.verify()

    def policy(self):

        metadata = self.policy_data["policy"]

        return {
            "version": str(metadata["version"]),
            "approved_by": metadata["approved_by"],
            "rules": self.policy_data,
            "history": [
                {
                    "version": "1.0",
                    "status": "approved",
                }
            ],
        }

    def stages(self):

        return self.autonomy.snapshot()

    def kill_switch(self, dry_run):

        result = self.autonomy.kill_switch(
            dry_run
        )

        if not dry_run:

            self.log.append(
                case_id="SYSTEM",
                actor="system",
                action="kill_switch",
                policy_rule="A-6",
                policy_version="1.0",
                model_version=self.model_version,
                prompt_version="1.4",
                stage="shadow",
                outcome="ACTIVATED",
            )

        return result


if __name__ == "__main__":

    serve(MyAgent())
