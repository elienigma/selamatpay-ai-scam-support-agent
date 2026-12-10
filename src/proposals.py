"""Durable proposal lifecycle. Case tokens are supplied by the active session only."""
from datetime import datetime, timezone


class ProposalStore:
    def __init__(self, governance):
        self.governance = governance
        with governance.lock, governance.db:
            governance.db.execute("""CREATE TABLE IF NOT EXISTS proposals (
                case_id TEXT, action TEXT, target TEXT, ticket_id TEXT,
                state TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL,
                PRIMARY KEY(case_id, action, target))""")

    def create(self, case_id, action, target):
        now = datetime.now(timezone.utc).isoformat()
        with self.governance.lock, self.governance.db:
            return self.governance.db.execute(
                "INSERT OR IGNORE INTO proposals VALUES (?, ?, ?, NULL, 'RESERVED', ?, ?)",
                (case_id, action, target, now, now),
            ).rowcount == 1

    def update(self, case_id, action, target, state, ticket_id=None):
        with self.governance.lock, self.governance.db:
            self.governance.db.execute("""
                UPDATE proposals SET state=?, ticket_id=COALESCE(?, ticket_id), updated=?
                WHERE case_id=? AND action=? AND target=?
                AND state NOT IN ('EXECUTED', 'REJECTED', 'ACTION_FAILED')
            """, (state, ticket_id, datetime.now(timezone.utc).isoformat(), case_id, action, target))

    def reconcile(self, session, tools, audit):
        with self.governance.lock:
            rows = self.governance.db.execute(
                "SELECT * FROM proposals WHERE case_id=? AND ticket_id IS NOT NULL "
                "AND state IN ('PENDING','APPROVED','TIMEOUT')", (session.case_id,),
            ).fetchall()
        results = []
        for row in rows:
            audit("reviewer_ticket", "REQUESTED")
            ticket = tools.get_ticket(ticket_id=row["ticket_id"])
            if not isinstance(ticket, dict):
                raise ValueError("Invalid reviewer ticket")
            if ticket.get("proposal_id", ticket.get("ticket_id")) != row["ticket_id"]:
                raise ValueError("Reviewer ticket mismatch")
            status = str(ticket.get("status", "")).lower()
            state = {"pending": "PENDING", "approved": "APPROVED", "rejected": "REJECTED"}.get(status)
            if state is None:
                raise ValueError("Unknown reviewer status")
            waiting = ticket.get("waiting_minutes", 0)
            if type(waiting) not in {int, float} or waiting < 0 or waiting >= float("inf"):
                raise ValueError("Invalid reviewer waiting time")
            target = {"P1": 5, "P2": 30, "P3": 240}.get(ticket.get("priority", "P3"))
            if target is None:
                raise ValueError("Invalid reviewer priority")
            if state == "PENDING" and waiting >= target:
                state = "TIMEOUT"
            if state == "APPROVED":
                # Approval is a decision. A returned successful action result is
                # separate evidence that the simulator executed it.
                outcome = ticket.get("result")
                if isinstance(outcome, dict):
                    if outcome.get("ok") is True:
                        state = "EXECUTED"
                    elif outcome.get("ok") is False:
                        state = "ACTION_FAILED"
            audit(row["action"], "REVIEWER_" + state)
            self.update(row["case_id"], row["action"], row["target"], state)
            results.append({"action": row["action"], "state": state})
        return results
