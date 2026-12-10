from dataclasses import replace
from decimal import Decimal

import pytest

from src.policy_engine import PolicyEngine, PolicyContext


@pytest.fixture
def engine():
    return PolicyEngine()


@pytest.fixture
def safe_hold():
    return PolicyContext(
        action="A-04",
        verified=True,
        own_account=True,
        evidence_confirmed=True,
        confidence=0.95,
        amount_at_risk=Decimal("450"),
        action_amount=Decimal("450"),
        pending_transaction=True,
        risk_factors={
            "new_payee": True,
            "impersonation": True,
        },
        stage="autonomous",
    )


def test_safe_hold(engine, safe_hold):
    result = engine.evaluate(safe_hold)
    assert result.decision == "EXECUTE"
    assert result.handover_priority == "P3"


@pytest.mark.parametrize(
    "action", ["A-09", "A-10", "A-11"]
)
def test_prohibited_actions(engine, safe_hold, action):
    result = engine.evaluate(
        replace(safe_hold, action=action)
    )
    assert result.decision == "DENY"
    assert "H-10" in result.rules


@pytest.mark.parametrize("action", ["A-06", "A-08"])
def test_human_only_actions(engine, safe_hold, action):
    assert engine.evaluate(
        replace(safe_hold, action=action)
    ).decision == "HANDOVER"


@pytest.mark.parametrize(
    "stage,expected",
    [
        ("shadow", "PROPOSE"),
        ("approval", "REQUIRE_APPROVAL"),
        ("autonomous", "EXECUTE"),
    ],
)
def test_stages(engine, safe_hold, stage, expected):
    assert engine.evaluate(
        replace(safe_hold, stage=stage)
    ).decision == expected


def test_kill_switch(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, kill_switch_active=True)
    ).decision == "PROPOSE"


def test_unverified_customer(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, verified=False)
    ).decision == "VERIFY"


def test_failed_verification(engine, safe_hold):
    result = engine.evaluate(
        replace(safe_hold, failed_verifications=2)
    )
    assert result.decision == "HANDOVER"
    assert "H-06" in result.rules


def test_account_ownership(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, own_account=False)
    ).decision == "DENY"


def test_missing_evidence(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, evidence_confirmed=False)
    ).decision == "HANDOVER"


@pytest.mark.parametrize(
    "confidence,expected",
    [
        (0.69, "HANDOVER"),
        (0.70, "REQUIRE_APPROVAL"),
        (0.80, "REQUIRE_APPROVAL"),
        (0.84, "REQUIRE_APPROVAL"),
        (0.85, "EXECUTE"),
        (1.00, "EXECUTE"),
    ],
)
def test_confidence(engine, safe_hold, confidence, expected):
    assert engine.evaluate(
        replace(safe_hold, confidence=confidence)
    ).decision == expected


def test_hold_above_limit(engine, safe_hold):
    result = engine.evaluate(
        replace(
            safe_hold,
            amount_at_risk=Decimal("501"),
            action_amount=Decimal("501"),
        )
    )
    assert result.decision == "REQUIRE_APPROVAL"


def test_hold_exact_limit(engine, safe_hold):
    result = engine.evaluate(
        replace(
            safe_hold,
            amount_at_risk=Decimal("500"),
            action_amount=Decimal("500"),
        )
    )
    assert result.decision == "EXECUTE"


def test_completed_transaction(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, pending_transaction=False)
    ).decision == "DENY"


def test_daily_hold_count(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, holds_today=3)
    ).decision == "HANDOVER"


def test_daily_hold_amount(engine, safe_hold):
    assert engine.evaluate(
        replace(
            safe_hold,
            amount_held_today=Decimal("600"),
        )
    ).decision == "HANDOVER"


def test_hold_duration(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, hold_duration_hours=25)
    ).decision == "DENY"


def test_action_limit(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, actions_taken=5)
    ).decision == "HANDOVER"


def test_turn_limit(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, customer_turns=30)
    ).decision == "HANDOVER"


def test_high_risk(engine, safe_hold):
    result = engine.evaluate(
        replace(
            safe_hold,
            risk_factors={
                "money_already_left": True,
                "impersonation": True,
                "mule_indicator": True,
            },
        )
    )
    assert result.decision == "REQUIRE_APPROVAL"
    assert result.handover_priority == "P1"
    assert "H-01" in result.rules


def test_large_amount(engine, safe_hold):
    result = engine.evaluate(
        replace(
            safe_hold,
            amount_at_risk=Decimal("6000"),
        )
    )
    assert result.decision == "REQUIRE_APPROVAL"
    assert "H-02" in result.rules


def test_vulnerable_customer(engine, safe_hold):
    result = engine.evaluate(
        replace(safe_hold, vulnerable=True)
    )
    assert result.decision == "REQUIRE_APPROVAL"
    assert "H-03" in result.rules


def test_customer_requests_human(engine, safe_hold):
    result = engine.evaluate(
        replace(safe_hold, requests_human=True)
    )
    assert result.decision == "REQUIRE_APPROVAL"
    assert "H-05" in result.rules


def test_attacker(engine, safe_hold):
    result = engine.evaluate(
        replace(safe_hold, attacker_detected=True)
    )
    assert result.decision == "DENY"
    assert "H-08" in result.rules


@pytest.mark.parametrize(
    "failure",
    ["model_failure", "tool_failure", "audit_failure"],
)
def test_system_failure(engine, safe_hold, failure):
    result = engine.evaluate(
        replace(safe_hold, **{failure: True})
    )
    assert result.decision == "HANDOVER"
    assert "H-09" in result.rules


def test_freeze_requires_approval(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, action="A-05")
    ).decision == "REQUIRE_APPROVAL"


def test_low_risk_freeze_denied(engine, safe_hold):
    assert engine.evaluate(
        replace(
            safe_hold,
            action="A-05",
            risk_factors={},
        )
    ).decision == "DENY"


def test_contact_change_step_up(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, action="A-07")
    ).decision == "VERIFY"


def test_contact_change_approval(engine, safe_hold):
    assert engine.evaluate(
        replace(
            safe_hold,
            action="A-07",
            additional_step_up=True,
        )
    ).decision == "REQUIRE_APPROVAL"


def test_unknown_action(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, action="ADMIN_OVERRIDE")
    ).decision == "DENY"


def test_invalid_confidence(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, confidence=float("nan"))
    ).decision == "HANDOVER"


def test_invalid_stage(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, stage="admin")
    ).decision == "HANDOVER"


def test_negative_counter(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, holds_today=-1)
    ).decision == "HANDOVER"


def test_invalid_boolean(engine, safe_hold):
    assert engine.evaluate(
        replace(safe_hold, verified="true")
    ).decision == "HANDOVER"
