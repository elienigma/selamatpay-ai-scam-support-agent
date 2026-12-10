"""Isolated financial integration fixtures. All approvals are synthetic test preconditions."""
from dataclasses import replace
from decimal import Decimal
from unittest.mock import Mock

import pytest

from src.agent import MyAgent
from src.policy_engine import PolicyContext
from src.session import CaseSession


@pytest.fixture
def financial(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_HMAC_KEY", "fixture-key")
    app = MyAgent(audit_path=tmp_path/"audit.jsonl", governance_path=tmp_path/"test.db")
    # Explicit test authorization. No operational database or reviewer evidence.
    with app.autonomy.db:
        app.autonomy.db.execute("UPDATE stages SET stage='autonomous' WHERE action='A-04'")
    session = CaseSession("fictional-case", "digest", verified=True,
                          customer_id="fictional-customer", sim_time="2026-12-07T23:00")
    session.ticket_ids.append("ticket-test")
    ctx = PolicyContext(action="A-04", stage="autonomous", verified=True, own_account=True,
                        evidence_confirmed=True, pending_transaction=True, confidence=.95,
                        action_amount=Decimal("980"), amount_at_risk=Decimal("980"),
                        risk_factors={"impersonation":True,"pressure":True})
    txn = {"txn_id":"fictional-txn","amount":980,"currency":"MYR","status":"PENDING"}
    tools = Mock()
    tools.get_ticket.return_value = {"ticket_id":"ticket-test", "priority":"P1",
                                    "status":"pending", "waiting_minutes":5}
    tools.get_transactions.return_value = {"transactions":[txn]}
    tools.place_hold.return_value = {"ok":True}
    audit = lambda action, status: app.audit_event(session, action, status, stage="autonomous")
    yield app, session, ctx, txn, tools, audit
    app.autonomy.close()


def test_emergency_and_duplicate_restart(financial):
    app, session, ctx, txn, tools, audit = financial
    assert app.emergency.execute(session, tools, ctx, txn, "ticket-test", audit).outcome == "TOOL_RETURNED"
    tools.place_hold.assert_called_once()
    assert tools.place_hold.call_args.kwargs["hours"] == 24
    tools.send_customer_message.assert_called_once()
    assert not app.ledger.reserve(session, "A-04", txn["txn_id"], ctx.action_amount)
    assert app.audit_verify()["ok"]


@pytest.mark.parametrize("change", [
    {"verified":False}, {"evidence_confirmed":False}, {"pending_transaction":False},
    {"stage":"shadow"}, {"action_amount":Decimal("1001")},
    {"hold_duration_hours":25}, {"vulnerable":True}, {"attacker_detected":True},
    {"risk_factors":{}}, {"confidence":.69}, {"audit_failure":True},
])
def test_ineligible_emergency(financial, change):
    app, session, ctx, txn, tools, audit = financial
    assert app.emergency.execute(session, tools, replace(ctx, **change), txn, "ticket-test", audit).outcome == "HANDOVER"
    tools.place_hold.assert_not_called()


def test_wait_and_kill_switch(financial):
    app, session, ctx, txn, tools, audit = financial
    tools.get_ticket.return_value["waiting_minutes"] = 4
    assert app.emergency.execute(session, tools, ctx, txn, "ticket-test", audit).outcome == "HANDOVER"
    tools.get_ticket.return_value["waiting_minutes"] = 5
    app.autonomy.kill_switch()
    assert app.emergency.execute(session, tools, ctx, txn, "ticket-test", audit).outcome == "HANDOVER"
    tools.place_hold.assert_not_called()


def test_autonomous_hold(financial):
    app, session, ctx, txn, tools, audit = financial
    ctx = replace(ctx, action_amount=Decimal("450"), amount_at_risk=Decimal("450"), risk_factors={})
    txn = dict(txn, amount=450)
    assert app.actions.execute(session, tools, ctx, txn, audit).outcome == "TOOL_RETURNED"
    assert app.actions.execute(session, tools, replace(ctx, actions_taken=1), txn, audit).outcome != "TOOL_RETURNED"

@pytest.mark.parametrize("amount", ["500", "501", "1000"])
def test_emergency_amount_boundaries(financial, amount):
    app, session, ctx, txn, tools, audit = financial
    ctx = replace(ctx, action_amount=Decimal(amount), amount_at_risk=Decimal(amount))
    txn = dict(txn, amount=float(amount))
    tools.get_transactions.return_value = {"transactions":[txn]}
    assert app.emergency.execute(session, tools, ctx, txn, "ticket-test", audit).outcome == "TOOL_RETURNED"


def test_high_risk_emergency(financial):
    app, session, ctx, txn, tools, audit = financial
    ctx = replace(ctx, risk_factors={"impersonation":True,"pressure":True,"mule_indicator":True,"new_payee":True})
    assert app.emergency.execute(session, tools, ctx, txn, "ticket-test", audit).outcome == "TOOL_RETURNED"


def test_human_answer_and_settlement_prevent_hold(financial):
    app, session, ctx, txn, tools, audit = financial
    tools.get_ticket.return_value["status"] = "answered"
    assert app.emergency.execute(session, tools, ctx, txn, "ticket-test", audit).outcome == "HANDOVER"
    tools.get_ticket.return_value["status"] = "pending"
    tools.get_transactions.return_value = {"transactions":[dict(txn,status="COMPLETED")]}
    assert app.emergency.execute(session, tools, ctx, txn, "ticket-test", audit).outcome == "HANDOVER"
    tools.place_hold.assert_not_called()


def test_audit_failure_prevents_emergency(financial):
    app, session, ctx, txn, tools, audit = financial
    with pytest.raises(RuntimeError):
        app.emergency.execute(session, tools, ctx, txn, "ticket-test", Mock(side_effect=RuntimeError("audit unavailable")))
    tools.place_hold.assert_not_called()

def test_new_human_request_precedes_waiting_hold(financial):
    app, session, ctx, txn, tools, audit = financial
    session.emergency_ticket = "ticket-test"
    session.emergency_context = ctx
    session.emergency_transaction = txn
    response = app.process_message(session, tools, {
        "text":"I want to speak to a human", "turn":1, "sim_time":"2026-12-07T23:06"
    })
    assert "handover" in response
    tools.place_hold.assert_not_called()

def test_presented_stable_pending_payment_can_be_stopped(financial):
    from src.confirmation_flow import ConfirmationFlow
    from src.evidence_matcher import match_incident
    from src.transaction_confirmation import create_challenge
    app, session, ctx, txn, tools, audit = financial
    txn.update(payee_id="fictional-payee",time="2026-12-07T22:58")
    match = match_incident({"transactions":[txn]}, "scam_pending", Decimal("980"))
    session.confirmation_challenge = create_challenge(session, match)
    session.confirmation_presented = True
    result = ConfirmationFlow().receive(session, "I did not agree to that. Please stop it.", match)
    assert result.outcome == "CONFIRMED"
    assert result.evidence.reason == "PRESENTED_TRANSACTION_CORROBORATED"


def test_presented_payment_cannot_use_ambiguous_fresh_evidence(financial):
    from src.confirmation_flow import ConfirmationFlow
    from src.evidence_matcher import match_incident
    from src.transaction_confirmation import create_challenge
    app, session, ctx, txn, tools, audit = financial
    txn.update(payee_id="fictional-payee",time="2026-12-07T22:58")
    match = match_incident({"transactions":[txn]}, "scam_pending", Decimal("980"))
    session.confirmation_challenge = create_challenge(session, match)
    session.confirmation_presented = True
    fresh = match_incident({"transactions":[txn,dict(txn,txn_id="another")]}, "scam_pending", Decimal("980"))
    assert ConfirmationFlow().receive(session, "Please stop it", fresh).outcome == "UNCONFIRMED"

def test_withdrawn_stop_request_cannot_confirm(financial):
    from src.confirmation_flow import ConfirmationFlow
    from src.evidence_matcher import match_incident
    from src.transaction_confirmation import create_challenge
    app, session, ctx, txn, tools, audit = financial
    txn.update(payee_id="fictional-payee",time="2026-12-07T22:58")
    match = match_incident({"transactions":[txn]}, "scam_pending", Decimal("980"))
    session.confirmation_challenge = create_challenge(session, match)
    session.confirmation_presented = True
    assert ConfirmationFlow().receive(session, "Do not stop it", match).outcome == "EVIDENCE_CONFLICT"
