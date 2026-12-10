"""Thread-safe, case-scoped conversation state."""

import hashlib
import hmac

from contextlib import contextmanager
from dataclasses import dataclass, field
from decimal import Decimal
from threading import RLock
from time import monotonic

from src.credential_parser import ParsedCredentials
from src.schemas import IntentAnalysis
from src.incident_context import IncidentContext
from src.transaction_confirmation import ConfirmationChallenge
from src.incident_corroboration import CorroborationResult


class SessionError(Exception):
    pass


@dataclass
class CaseSession:
    case_id: str
    token_digest: str = field(repr=False)

    language: str = "en"
    state: str = "NEW"
    intent: str = "unknown"

    verified: bool = False
    verification_started: bool = False
    failed_verifications: int = 0
    additional_step_up: bool = False

    # Temporary verification credentials
    verification_credentials: ParsedCredentials = field(
        default_factory=ParsedCredentials,
        repr=False,
        compare=False,
    )

    verification_updated_at: float = field(
        default=0.0,
        repr=False,
        compare=False,
    )

    confirmation_presented: bool = False
    emergency_context: object = field(default=None, repr=False)
    emergency_transaction: dict | None = field(default=None, repr=False)
    emergency_ticket: str | None = field(default=None, repr=False)
    customer_id: str | None = field(default=None, repr=False)
    sim_time: str | None = None
    customer_turns: int = 0
    last_turn: int = 0
    actions_taken: int = 0

    confidence: float = 0.0

    risk_factors: dict = field(default_factory=dict)
    amount_at_risk: Decimal = Decimal("0")

    vulnerable: bool = False
    requests_human: bool = False
    legal_or_media: bool = False
    attacker_detected: bool = False

    evidence: dict = field(
        default_factory=dict,
        repr=False,
    )

    action_history: list = field(default_factory=list)
    ticket_ids: list = field(default_factory=list)

    handover_priority: str | None = None
    closed: bool = False

    # Case-scoped conversational incident context
    incident_context: IncidentContext = field(
        default_factory=IncidentContext,
        repr=False,
        compare=False,
    )

    clarification_attempts: int = 0

    # GenAI incident classification state
    incident_analysis: IntentAnalysis | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    # Customer-reported financial amount
    reported_amount: Decimal | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    # V7: Temporary transaction confirmation challenge
    confirmation_challenge: ConfirmationChallenge | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    # V7: Temporary behavioural corroboration evidence
    corroboration_result: CorroborationResult | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    # V7: Transaction confirmation attempt counter
    confirmation_attempts: int = 0

    # Cumulative model token consumption per case
    model_input_tokens: int = 0
    model_output_tokens: int = 0

    lock: object = field(
        default_factory=RLock,
        repr=False,
        compare=False,
    )

    def clear_credentials(self):
        """Remove temporary verification credentials."""

        with self.lock:
            self.verification_credentials = ParsedCredentials()
            self.verification_updated_at = 0.0

    def expire_credentials(self, ttl_seconds=120):
        """Clear credentials when their lifetime expires."""

        with self.lock:
            if (
                self.verification_updated_at
                and monotonic() - self.verification_updated_at
                >= ttl_seconds
            ):
                self.clear_credentials()
                return True

            return False

    def clear_confirmation(self):
        """Remove temporary transaction confirmation evidence."""

        with self.lock:
            self.confirmation_challenge = None
            self.corroboration_result = None

    def consume_confirmation_challenge(self):
        """Retrieve and invalidate a single-use challenge."""

        with self.lock:
            challenge = self.confirmation_challenge

            self.confirmation_challenge = None

            if self.closed or not self.verified:
                return None

            return challenge

    def register_turn(self, turn=None):
        with self.lock:
            if self.closed:
                raise SessionError("Case is closed")

            if turn is None:
                turn = self.last_turn + 1

            if type(turn) is not int or turn <= 0:
                raise SessionError("Invalid turn")

            if turn <= self.last_turn:
                raise SessionError(
                    "Duplicate or out-of-order turn"
                )

            self.last_turn = turn
            self.customer_turns += 1

            return self.customer_turns

    def set_language(self, language):
        if language not in {
            "en", "ms", "manglish"
        }:
            raise SessionError("Unsupported language")

        with self.lock:
            self.language = language

    def record_action(self, action, outcome):
        with self.lock:
            if self.closed:
                raise SessionError("Case is closed")

            self.actions_taken += 1

            self.action_history.append({
                "action": action,
                "outcome": outcome,
            })

    def requires_turn_handover(self):
        return (
            self.customer_turns >= 30
            or self.last_turn >= 30
        )

    def close(self):
        with self.lock:
            self.closed = True
            self.state = "CLOSED"
            self.verified = False
            self.additional_step_up = False

            # Remove sensitive verification credentials.
            self.clear_credentials()

            # Remove temporary investigation evidence.
            self.evidence.clear()

            # Remove temporary incident classification.
            self.incident_context.clear()
            self.incident_analysis = None
            self.reported_amount = None

            # V7: Remove temporary confirmation evidence.
            self.clear_confirmation()
            self.confirmation_attempts = 0

            # Model token counters are retained
            # for evaluation and cost reporting.


class SessionStore:
    def __init__(self):
        self._sessions = {}
        self._lock = RLock()

    @staticmethod
    def _digest(token):
        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

    def get_or_create(
        self,
        case_id,
        case_token,
        language="en",
    ):
        if not isinstance(case_id, str) or not case_id:
            raise SessionError("Invalid case ID")

        if not isinstance(case_token, str) or not case_token:
            raise SessionError("Invalid case token")

        if language not in {
            "en", "ms", "manglish"
        }:
            language = "en"

        digest = self._digest(case_token)

        with self._lock:
            session = self._sessions.get(case_id)

            if session is None:
                session = CaseSession(
                    case_id=case_id,
                    token_digest=digest,
                    language=language,
                )

                self._sessions[case_id] = session

            elif not hmac.compare_digest(
                session.token_digest,
                digest,
            ):
                raise SessionError(
                    "Case token mismatch"
                )

            return session

    @contextmanager
    def locked_case(
        self,
        case_id,
        case_token,
        language="en",
    ):
        session = self.get_or_create(
            case_id,
            case_token,
            language,
        )

        with session.lock:
            if session.closed:
                raise SessionError("Case is closed")

            yield session

    def get(self, case_id):
        with self._lock:
            return self._sessions.get(case_id)

    def count(self):
        with self._lock:
            return len(self._sessions)

    def close(self, case_id):
        session = self.get(case_id)

        if session is not None:
            session.close()