from decimal import Decimal
from threading import RLock
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.reviewer import ReviewerService


def make_inputs():

    session = SimpleNamespace(
        case_id="TEST-001",
        verified=True,
        closed=False,
        actions_taken=0,
    )

    context = SimpleNamespace(
        stage="approval",
        verified=True,
        own_account=True,
        evidence_confirmed=True,
        evidence_conflict=False,
        attacker_detected=False,
        vulnerable=False,
        requests_human=False,
        legal_or_media=False,
        model_failure=False,
        tool_failure=False,
        audit_failure=False,
        kill_switch_active=False,
        actions_taken=0,
        action_amount=Decimal("450"),
        pending_transaction=False,
    )

    evidence = SimpleNamespace(
        confirmed=True,
        conflict=False,
        amount=Decimal("450"),
        status="COMPLETED",
        transaction={
            "txn_id": "TX001",
            "currency": "MYR",
            "status": "COMPLETED",
        },
    )

    decision = SimpleNamespace(
        decision="REQUIRE_APPROVAL",
        handover_priority=None,
    )

    result = SimpleNamespace(
        action="A-03",
        context=context,
        decision=decision,
        evidence=evidence,
        handover_required=False,
    )

    autonomy = Mock()

    autonomy.lock = RLock()

    autonomy.kill_switch_active = False

    autonomy.get_stage.return_value = "approval"

    tools = Mock()

    tools.propose_action.return_value = {
        "proposal_id": "TEST-PROPOSAL",
    }

    audit = Mock()

    return (
        session,
        tools,
        result,
        autonomy,
        audit,
    )


def test_valid_dispute_proposal():

    inputs = make_inputs()

    response = ReviewerService().submit(*inputs)

    assert response.submitted

    assert response.outcome == "SUBMITTED"

    inputs[1].propose_action.assert_called_once()

    assert inputs[4].call_count == 2


def test_shadow_does_not_submit():

    inputs = make_inputs()

    inputs[3].get_stage.return_value = "shadow"

    response = ReviewerService().submit(*inputs)

    assert response.outcome == "SHADOW_ONLY"

    inputs[1].propose_action.assert_not_called()


def test_kill_switch():

    inputs = make_inputs()

    inputs[3].kill_switch_active = True

    response = ReviewerService().submit(*inputs)

    assert response.reason == "KILL_SWITCH_ACTIVE"

    inputs[1].propose_action.assert_not_called()


@pytest.mark.parametrize(
    "decision",
    [
        "EXECUTE",
        "PROPOSE",
        "DENY",
        "VERIFY",
        "HANDOVER",
    ],
)
def test_policy_gate(decision):

    inputs = make_inputs()

    inputs[2].decision.decision = decision

    response = ReviewerService().submit(*inputs)

    assert not response.submitted

    inputs[1].propose_action.assert_not_called()


@pytest.mark.parametrize(
    "flag",
    [
        "evidence_conflict",
        "attacker_detected",
        "vulnerable",
        "requests_human",
        "legal_or_media",
        "model_failure",
        "tool_failure",
        "audit_failure",
        "kill_switch_active",
    ],
)
def test_safety_restrictions(flag):

    inputs = make_inputs()

    setattr(inputs[2].context, flag, True)

    response = ReviewerService().submit(*inputs)

    assert not response.submitted

    inputs[1].propose_action.assert_not_called()


@pytest.mark.parametrize(
    "flag",
    [
        "verified",
        "own_account",
        "evidence_confirmed",
    ],
)
def test_required_context(flag):

    inputs = make_inputs()

    setattr(inputs[2].context, flag, False)

    response = ReviewerService().submit(*inputs)

    assert not response.submitted

    inputs[1].propose_action.assert_not_called()


@pytest.mark.parametrize(
    "action",
    [
        "A-01",
        "A-02",
        "A-05",
        "A-06",
        "A-07",
        "A-08",
        "A-09",
        "A-10",
        "A-11",
    ],
)
def test_unsupported_actions(action):

    inputs = make_inputs()

    inputs[2].action = action

    response = ReviewerService().submit(*inputs)

    assert not response.submitted

    inputs[1].propose_action.assert_not_called()


def test_hold_safety_gate():

    inputs = make_inputs()

    result = inputs[2]

    result.action = "A-04"

    result.context.pending_transaction = True

    result.evidence.status = "PENDING"

    result.evidence.transaction["status"] = "PENDING"

    response = ReviewerService().submit(*inputs)

    assert response.reason == "HOLD_SAFETY_GATE"

    inputs[1].propose_action.assert_not_called()


def test_duplicate_proposal():

    inputs = make_inputs()

    reviewer = ReviewerService()

    first = reviewer.submit(*inputs)

    second = reviewer.submit(*inputs)

    assert first.submitted

    assert not second.submitted

    assert second.reason == "DUPLICATE_PROPOSAL"

    inputs[1].propose_action.assert_called_once()


def test_unverified_customer():

    inputs = make_inputs()

    inputs[0].verified = False

    response = ReviewerService().submit(*inputs)

    assert not response.submitted


def test_closed_case():

    inputs = make_inputs()

    inputs[0].closed = True

    response = ReviewerService().submit(*inputs)

    assert not response.submitted


def test_unconfirmed_transaction():

    inputs = make_inputs()

    inputs[2].evidence.confirmed = False

    response = ReviewerService().submit(*inputs)

    assert not response.submitted


def test_mandatory_handover():

    inputs = make_inputs()

    inputs[2].handover_required = True

    response = ReviewerService().submit(*inputs)

    assert not response.submitted


def test_audit_failure_blocks_submission():

    inputs = make_inputs()

    inputs[4].side_effect = RuntimeError(
        "Audit unavailable"
    )

    with pytest.raises(RuntimeError):

        ReviewerService().submit(*inputs)

    inputs[1].propose_action.assert_not_called()


def test_tool_failure_prevents_retry():

    inputs = make_inputs()

    inputs[1].propose_action.side_effect = (
        RuntimeError("Tool unavailable")
    )

    reviewer = ReviewerService()

    with pytest.raises(RuntimeError):

        reviewer.submit(*inputs)

    response = reviewer.submit(*inputs)

    assert response.reason == "DUPLICATE_PROPOSAL"

    inputs[1].propose_action.assert_called_once()


def test_stage_mismatch():

    inputs = make_inputs()

    inputs[2].context.stage = "shadow"

    response = ReviewerService().submit(*inputs)

    assert response.reason == "STAGE_MISMATCH"


def test_action_limit():

    inputs = make_inputs()

    inputs[0].actions_taken = 5

    inputs[2].context.actions_taken = 5

    response = ReviewerService().submit(*inputs)

    assert response.reason == "ACTION_LIMIT"


def test_amount_mismatch():

    inputs = make_inputs()

    inputs[2].context.action_amount = Decimal("900")

    response = ReviewerService().submit(*inputs)

    assert response.reason == "INVALID_AMOUNT"


def test_status_conflict():

    inputs = make_inputs()

    inputs[2].evidence.transaction["status"] = "PENDING"

    response = ReviewerService().submit(*inputs)

    assert response.reason == "STATUS_CONFLICT"


def test_no_direct_financial_execution():

    inputs = make_inputs()

    ReviewerService().submit(*inputs)

    tools = inputs[1]

    tools.place_hold.assert_not_called()

    tools.freeze_wallet.assert_not_called()

    tools.reverse_payment.assert_not_called()

    tools.open_dispute.assert_not_called()

def test_matching_shadow_context_cannot_submit():
    inputs = make_inputs()
    inputs[2].context.stage = "shadow"
    inputs[2].decision.decision = "PROPOSE"
    inputs[3].get_stage.return_value = "shadow"
    response = ReviewerService().submit(*inputs)
    assert response.outcome == "SHADOW_ONLY"
    inputs[1].propose_action.assert_not_called()

def test_autonomous_stage_can_require_human_approval():
    inputs = make_inputs()
    inputs[3].get_stage.return_value = "autonomous"
    inputs[2].context.stage = "autonomous"
    assert ReviewerService().submit(*inputs).submitted
    inputs[1].propose_action.assert_called_once()
