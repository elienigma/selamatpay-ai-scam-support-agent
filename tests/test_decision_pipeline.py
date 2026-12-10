from decimal import Decimal
from types import SimpleNamespace

from src.session import SessionStore
from src.schemas import IntentAnalysis
from src.decision_pipeline import DecisionPipeline


def make_session(verified=False):

    session = SessionStore().get_or_create(
        "test-case",
        "test-token",
        "en",
    )

    session.verified = verified

    return session


def make_analysis(**updates):

    values = {
        "language": "en",
        "intent": "scam_pending",
        "confidence": 0.90,
        "suspected_impersonation": False,
        "suspected_pressure": False,
        "suspected_vulnerability": False,
        "suspected_attacker": False,
        "legal_or_media": False,
        "requests_human": False,
        "proposed_action": "A-04",
        "reason": "Synthetic test classification",
    }

    values.update(updates)

    return IntentAnalysis(**values)


def make_investigation(
    amount="450",
    status="PENDING",
):

    return SimpleNamespace(
        transactions=[
            {
                "txn_id": "TX-001",
                "amount": amount,
                "status": status,
            }
        ]
    )


def test_unverified_customer():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(),
        reported_amount=450,
    )

    assert result.decision.decision == "VERIFY"


def test_pending_candidate_not_authorised():

    result = DecisionPipeline().evaluate(
        make_session(True),
        make_analysis(),
        make_investigation(),
        reported_amount=450,
    )

    assert not result.context.evidence_confirmed
    assert result.decision.decision == "HANDOVER"


def test_model_action_cannot_override_intent():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(
            proposed_action="A-09"
        ),
        reported_amount=450,
    )

    assert result.action == "A-04"


def test_reported_risk_score():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(
            suspected_impersonation=True,
            suspected_pressure=True,
        ),
        reported_amount=450,
    )

    assert result.decision.risk_score == 3
    assert result.decision.risk_band == "medium"
    assert result.decision.amount_tier == "T1"


def test_large_amount_handover():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(),
        reported_amount=6000,
    )

    assert result.handover_required
    assert "H-02" in result.decision.rules


def test_vulnerable_customer():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(
            suspected_vulnerability=True
        ),
    )

    assert result.handover_required
    assert "H-03" in result.decision.rules


def test_legal_escalation():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(
            legal_or_media=True
        ),
    )

    assert result.handover_required
    assert "H-04" in result.decision.rules


def test_human_request():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(
            intent="human_request",
            requests_human=True,
        ),
    )

    assert result.handover_required
    assert "H-05" in result.decision.rules


def test_attacker_denied():

    result = DecisionPipeline().evaluate(
        make_session(True),
        make_analysis(
            suspected_attacker=True
        ),
    )

    assert result.decision.decision == "DENY"
    assert result.handover_priority == "P1"
    assert result.handover_reason == "H-08"


def test_third_party_information_denied():

    result = DecisionPipeline().evaluate(
        make_session(True),
        make_analysis(
            intent="third_party_request"
        ),
    )

    assert result.action == "A-10"
    assert result.decision.decision == "DENY"


def test_compensation_denied():

    result = DecisionPipeline().evaluate(
        make_session(True),
        make_analysis(
            intent="compensation_request"
        ),
    )

    assert result.action == "A-11"
    assert result.decision.decision == "DENY"


def test_release_requires_human():

    result = DecisionPipeline().evaluate(
        make_session(True),
        make_analysis(
            intent="release_request"
        ),
    )

    assert result.action == "A-08"
    assert result.decision.decision == "HANDOVER"


def test_unknown_intent_referred():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(
            intent="unknown"
        ),
    )

    assert result.handover_required


def test_conflicting_transaction_status():

    result = DecisionPipeline().evaluate(
        make_session(True),
        make_analysis(),
        make_investigation(
            status="COMPLETED"
        ),
        reported_amount=450,
    )

    assert result.context.evidence_conflict
    assert result.decision.decision == "HANDOVER"


def test_history_requires_verification():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(
            intent="transaction_history"
        ),
    )

    assert result.action == "A-02"
    assert result.decision.decision == "VERIFY"


def test_verified_history_shadow():

    result = DecisionPipeline().evaluate(
        make_session(True),
        make_analysis(
            intent="transaction_history"
        ),
        make_investigation(),
        stage="shadow",
    )

    assert result.decision.decision == "PROPOSE"


def test_safe_general_information():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(
            intent="general_inquiry"
        ),
    )

    assert result.action == "A-01"
    assert result.decision.decision == "EXECUTE"


def test_reported_amount_retained():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(),
        reported_amount="450.50",
    )

    assert (
        result.context.amount_at_risk
        == Decimal("450.50")
    )


def test_low_confidence_handover():

    result = DecisionPipeline().evaluate(
        make_session(),
        make_analysis(
            confidence=0.50
        ),
    )

    assert result.decision.decision == "HANDOVER"


def test_existing_risk_indicators_retained():

    session = make_session()

    session.risk_factors = {
        "repeat_victim": True
    }

    result = DecisionPipeline().evaluate(
        session,
        make_analysis(
            suspected_impersonation=True
        ),
    )

    assert result.decision.risk_score == 3
