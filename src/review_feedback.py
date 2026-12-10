"""Record a local staff judgement against a specific audited recommendation."""
import argparse
import json

from src.agent import MyAgent


def record(agent, case_id, action, outcome):
    if outcome not in {"agree", "disagree", "critical"}:
        raise ValueError("Unknown judgement")
    if not agent.audit_verify()["ok"]:
        raise ValueError("Review requires an intact audit chain")
    records = [json.loads(line) for line in agent.audit_export(case_id).splitlines()]
    epoch = agent.autonomy.current_epoch(action)
    stage = agent.autonomy.get_stage(action)
    eligible = [
        row for row in records
        if row["stage"] == stage and row["evidence"].get("governance_epoch") == epoch
        and ((row["action"] == f"shadow_recommendation_{action}"
              and row["outcome"] == "RECORDED"
              and row["evidence"].get("evidence_confirmed") is True)
             or (row["action"] == action and row["outcome"] == "REVIEWER_RESPONSE_RECEIVED"))
    ]
    if eligible:
        return agent.autonomy.record_review(
            action, case_id, outcome == "agree", outcome == "critical", expected_epoch=epoch
        )
    if any(row["action"] == f"shadow_recommendation_{action}"
           and row["outcome"] == "INVESTIGATE_TRANSACTION" for row in records):
        db = agent.autonomy.db
        with agent.autonomy.lock, db:
            db.execute("""CREATE TABLE IF NOT EXISTS investigation_feedback
                (case_id TEXT, action TEXT, outcome TEXT, PRIMARY KEY(case_id, action))""")
            inserted = db.execute("INSERT OR IGNORE INTO investigation_feedback VALUES (?, ?, ?)",
                                  (case_id, action, outcome)).rowcount
            stored, = db.execute("SELECT outcome FROM investigation_feedback WHERE case_id=? AND action=?",
                                 (case_id, action)).fetchone()
            if stored != outcome:
                raise ValueError("Conflicting judgement")
        return {"recorded": bool(inserted), "kind": "investigation_feedback"}
    raise ValueError("No matching recommendation for this case and action")



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id")
    parser.add_argument("action")
    parser.add_argument("outcome", choices=["agree", "disagree", "critical"])
    args = parser.parse_args()
    print(json.dumps(record(MyAgent(), args.case_id, args.action, args.outcome)))
