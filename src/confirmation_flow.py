"""V12 simulator-compatible transaction investigation."""

from dataclasses import dataclass, field, replace
from time import monotonic
import re

from src.transaction_confirmation import (
    create_challenge,
    ConfirmationChallenge,
    CONFIRMATION_TTL_SECONDS,
    extract_reference,
    confirm_transaction,
)

from src.incident_corroboration import (
    analyse_corroboration,
    corroboration_prompt,
)


@dataclass(frozen=True)
class ConfirmationFlowResult:

    outcome: str
    reply: str | None = None

    evidence: object = field(
        default=None,
        repr=False,
    )


class ConfirmationFlow:

    def can_start(self, session, result):

        decision = result.decision
        context = result.context

        return (
            session.verified
            and not session.closed
            and session.confirmation_attempts == 0
            and result.action in {"A-03", "A-04"}
            and decision.decision == "HANDOVER"
            and decision.reason == "Required evidence not confirmed"
            and "H-07" in decision.rules
            and not (set(decision.rules) - {"H-07", "H-01"})
            and decision.risk_band in {"low", "medium", "high"}
            and decision.amount_tier in {"T0", "T1"}
            and not context.evidence_conflict
            and not context.attacker_detected
            and not context.vulnerable
            and not context.legal_or_media
            and not context.requests_human
            and not context.model_failure
            and not context.tool_failure
            and not context.audit_failure
            and result.evidence.transaction is not None
            and not result.evidence.conflict
            and not session.requires_turn_handover()
        )

    def start(self, session, result):

        with session.lock:

            if not self.can_start(session, result):

                return ConfirmationFlowResult(
                    outcome="HANDOVER",
                )

            challenge = create_challenge(
                session,
                result.evidence,
            )

            if challenge is None:

                return ConfirmationFlowResult(
                    outcome="HANDOVER",
                )

            session.confirmation_challenge = challenge
            session.confirmation_attempts += 1
            session.state = "CONFIRMING_TRANSACTION"

            prompt = corroboration_prompt(session.language)
            session.confirmation_presented = isinstance(challenge, ConfirmationChallenge)
            if session.confirmation_presented:
                prefix = {
                    "en": "The payment we are checking is",
                    "ms": "Pembayaran yang sedang disemak ialah",
                    "manglish": "Payment yang kita check ialah",
                }
                prompt = (
                    f"{prefix.get(session.language, prefix['en'])} "
                    f"RM{challenge.amount}, {challenge.transaction_id}, "
                    f"{challenge.transaction_time}. " + prompt
                )
            return ConfirmationFlowResult(outcome="CHALLENGE_CREATED", reply=prompt)

    def receive(
        self,
        session,
        text,
        fresh_match,
    ):

        with session.lock:

            challenge = (
                session.consume_confirmation_challenge()
            )

            if challenge is None:

                return ConfirmationFlowResult(
                    outcome="HANDOVER",
                )

            if session.attacker_detected:

                return ConfirmationFlowResult(
                    outcome="SECURITY_ALERT",
                )

            corroboration = analyse_corroboration(
                text
            )

            session.corroboration_result = (
                corroboration
            )

            if re.search(
                r"\b(?:do not|don't|dont|never|jangan|tak mahu)\s+(?:stop|hold|hentikan|sekat)\b",
                text, flags=re.IGNORECASE,
            ):
                return ConfirmationFlowResult(outcome="EVIDENCE_CONFLICT")

            if corroboration.conflict:

                return ConfirmationFlowResult(
                    outcome="EVIDENCE_CONFLICT",
                )

            if corroboration.pressured is True:

                session.risk_factors[
                    "pressure"
                ] = True

            # Exact-reference confirmation remains
            # available when the customer supplies it.

            reference = extract_reference(text)

            if reference is not None:

                result = confirm_transaction(
                    session,
                    challenge,
                    fresh_match,
                    reference,
                )

                if result.conflict:

                    return ConfirmationFlowResult(
                        outcome="EVIDENCE_CONFLICT",
                    )

                if not result.confirmed:

                    return ConfirmationFlowResult(
                        outcome="UNCONFIRMED",
                    )

                session.state = "VERIFIED"

                return ConfirmationFlowResult(
                    outcome="CONFIRMED",
                    evidence=result.evidence,
                )

            disputed = (
                challenge is not None
                and isinstance(challenge, ConfirmationChallenge)
                and ((challenge.status == "PENDING" and corroboration.stop_requested)
                     or (challenge.status in {"COMPLETED", "FAILED_DEBITED"}
                         and (corroboration.authorisation_disputed
                              or corroboration.recognised_payment is False)))
            )
            if (getattr(session, "confirmation_presented", False) and disputed
                    and session.verified and not session.closed
                    and not session.incident_context.has_conflict
                    and fresh_match is not None and not fresh_match.conflict
                    and fresh_match.reason == "CANDIDATE_MATCH"
                    and monotonic() - challenge.created_at < CONFIRMATION_TTL_SECONDS):
                refreshed = create_challenge(session, fresh_match)
                if refreshed and replace(refreshed, created_at=challenge.created_at) == challenge:
                    session.confirmation_presented = False
                    session.state = "VERIFIED"
                    return ConfirmationFlowResult(
                        outcome="CONFIRMED",
                        evidence=replace(fresh_match, confirmed=True, reason="PRESENTED_TRANSACTION_CORROBORATED"),
                    )
            session.confirmation_presented = False
            return ConfirmationFlowResult(outcome="UNCONFIRMED")
