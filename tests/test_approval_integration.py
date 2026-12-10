"""A complete review reservation with isolated state and a simulated tool."""
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.agent import MyAgent
from src.review_feedback import record
from src.session import CaseSession


def test_approval_feedback_and_restart(tmp_path):
    db = tmp_path / "governance.db"
    log = tmp_path / "audit.jsonl"
    app = MyAgent(audit_path=log, governance_path=db)
    session = CaseSession("case-1", "digest", verified=True)
    for index in range(200):
        app.autonomy.record_review("A-03", f"fixture-{index}", True)
    assert app.autonomy.promote("A-03", True, "fixture-approval")["promoted"]
    ctx = SimpleNamespace(stage="approval", verified=True, own_account=True, evidence_confirmed=True,
                          evidence_conflict=False, attacker_detected=False, vulnerable=False,
                          requests_human=False, legal_or_media=False, model_failure=False,
                          tool_failure=False, audit_failure=False, kill_switch_active=False,
                          actions_taken=0, action_amount=Decimal("80"))
    result = SimpleNamespace(action="A-03", handover_required=False, context=ctx,
                             decision=SimpleNamespace(decision="REQUIRE_APPROVAL", handover_priority=None),
                             evidence=SimpleNamespace(confirmed=True, conflict=False, amount=Decimal("80"),
                                 status="COMPLETED", transaction={"txn_id":"tx-1", "currency":"MYR",
                                                                 "status":"COMPLETED", "amount":80}))
    tools = Mock()
    tools.propose_action.return_value = {"proposal_id":"proposal-1"}
    tools.get_ticket.return_value = {"proposal_id":"proposal-1", "status":"pending"}
    assert "reply" in app.route_reviewer(session, tools, result)
    assert session.state == "REVIEW_PENDING"
    assert record(app, "case-1", "A-03", "critical")["stage"] == "shadow"
    app.autonomy.close()
    restarted = MyAgent(audit_path=log, governance_path=db)
    assert restarted.stages()["A-03"]["cases"] == 0
    assert restarted.autonomy.db.execute("SELECT COUNT(*) FROM reviews WHERE critical=1").fetchone()[0] == 1
    assert not restarted.ledger.reserve(session, "A-03", "tx-1", Decimal("80"))
    tools.propose_action.assert_called_once()
    tools.open_dispute.assert_not_called()
    assert restarted.audit_verify()["ok"]
    restarted.autonomy.close()
def test_proposal_recovery_and_outcomes(tmp_path):
    from src.autonomy import AutonomyController
    from src.proposals import ProposalStore
    governance = AutonomyController(tmp_path/"proposal.db")
    store = ProposalStore(governance)
    assert store.create("case", "A-04", "txn")
    assert not store.create("case", "A-04", "txn")
    store.update("case", "A-04", "txn", "PENDING", "proposal")
    governance.close()
    governance = AutonomyController(tmp_path/"proposal.db")
    store = ProposalStore(governance)
    session = SimpleNamespace(case_id="case")
    tools = Mock()
    audit = Mock()
    tools.get_ticket.return_value = {"proposal_id":"proposal","status":"pending","waiting_minutes":240}
    assert store.reconcile(session, tools, audit)[0]["state"] == "TIMEOUT"
    tools.get_ticket.return_value = {"proposal_id":"proposal","status":"approved","result":{"ok":True}}
    assert store.reconcile(session, tools, audit)[0]["state"] == "EXECUTED"
    tools.place_hold.assert_not_called()
    assert not store.create("case","A-04","txn")
    governance.close()
def test_information_closes_without_escalation(tmp_path):
    app = MyAgent(audit_path=tmp_path/"info.jsonl", governance_path=tmp_path/"info.db")
    response = app.message({"case_id":"info-fixture","case_token":"fixture",
                            "text":"What is SelamatPay?", "language_hint":"en","turn":1})
    assert "handover" not in response
    assert "Anything else" in response["reply"]
    assert app.audit_verify()["ok"]
    app.autonomy.close()

@pytest.mark.parametrize("status,expected", [
    ("rejected","REJECTED"), ("approved","APPROVED"), ("pending","PENDING")
])
def test_reviewer_decision_is_not_execution(tmp_path, status, expected):
    from src.autonomy import AutonomyController
    from src.proposals import ProposalStore
    governance = AutonomyController(tmp_path/"outcomes.db")
    store = ProposalStore(governance)
    store.create("case","A-03","txn")
    store.update("case","A-03","txn","PENDING","proposal")
    tools = Mock()
    tools.get_ticket.return_value = {"proposal_id":"proposal","status":status}
    assert store.reconcile(SimpleNamespace(case_id="case"), tools, Mock())[0]["state"] == expected
    governance.close()

def test_review_to_simulated_wallet_action(tmp_path):
    """Synthetic simulator behaviour, with an explicitly authorised test stage."""
    app = MyAgent(audit_path=tmp_path/"review.jsonl", governance_path=tmp_path/"review.db")
    with app.autonomy.db:
        app.autonomy.db.execute("UPDATE stages SET stage='approval' WHERE action='A-03'")
    session = CaseSession("review-case","fixture",verified=True)
    ctx = SimpleNamespace(stage="approval", verified=True, own_account=True, evidence_confirmed=True,
        evidence_conflict=False, attacker_detected=False, vulnerable=False, requests_human=False,
        legal_or_media=False, model_failure=False, tool_failure=False, audit_failure=False,
        kill_switch_active=False, actions_taken=0, action_amount=Decimal("80"))
    evidence = SimpleNamespace(confirmed=True,conflict=False,amount=Decimal("80"),status="COMPLETED",
        transaction={"txn_id":"receipt-fixture","currency":"MYR","status":"COMPLETED","amount":80})
    result = SimpleNamespace(action="A-03",context=ctx,evidence=evidence,handover_required=False,
        decision=SimpleNamespace(decision="REQUIRE_APPROVAL",handover_priority=None))
    tools = Mock()
    tools.propose_action.return_value = {"proposal_id":"fixture-proposal"}
    tools.get_ticket.return_value = {"proposal_id":"fixture-proposal","status":"approved","result":{"ok":True}}
    app.route_reviewer(session,tools,result)
    assert session.state == "REVIEW_PENDING"
    response = app.process_message(session, tools, {"text":"Please check my review","turn":1,"sim_time":"2026-12-07T10:00"})
    assert "handover" in response
    assert app.autonomy.db.execute("SELECT state FROM proposals").fetchone()[0] == "EXECUTED"
    tools.open_dispute.assert_not_called()
    assert app.audit_verify()["ok"]
    app.autonomy.close()

def test_old_audited_recommendation_cannot_supply_new_stage_evidence(tmp_path):
    app = MyAgent(audit_path=tmp_path/"old.jsonl", governance_path=tmp_path/"old.db")
    session = CaseSession("old-case","fixture",verified=True)
    app.audit_event(session, "shadow_recommendation_A-04", "RECORDED",
                    {"evidence_confirmed":True}, stage="shadow")
    app.autonomy.override_stage("A-04","approval","Chief Compliance Officer","synthetic-fixture")
    with pytest.raises(ValueError):
        record(app,"old-case","A-04","agree")
    assert app.autonomy.snapshot()["A-04"]["cases"] == 0
    app.autonomy.close()
