"""Durable simulator action budgets. Called under the governance lock."""
import hashlib
import hmac
from datetime import datetime
from decimal import Decimal

from src.service import setting
from src.transaction_confirmation import valid_identifier


class ActionLedger:
    def __init__(self, governance, limits):
        self.governance = governance
        self.limits = limits
        with governance.lock, governance.db:
            governance.db.execute("""
                CREATE TABLE IF NOT EXISTS action_reservations (
                    case_id TEXT, action TEXT, target TEXT, customer TEXT,
                    day TEXT, cents INTEGER, UNIQUE(case_id, action, target)
                )
            """)

    def reserve(self, session, action, target, amount):
        customer = ""
        day = ""
        cents = 0
        if action == "A-04":
            key = setting("AUDIT_HMAC_KEY")
            if not key or not valid_identifier(session.customer_id):
                return False
            try:
                day = datetime.fromisoformat(session.sim_time).date().isoformat()
            except (TypeError, ValueError):
                return False
            customer = hmac.digest(key.encode(), session.customer_id.encode(), "sha256").hex()
            minor = amount * Decimal(100)
            if not minor.is_finite() or minor <= 0 or minor != minor.to_integral_value():
                return False
            cents = int(minor)

        db = self.governance.db
        digest = hashlib.sha256(target.encode()).hexdigest()
        with self.governance.lock, db:
            db.execute("BEGIN IMMEDIATE")
            used, = db.execute("SELECT COUNT(*) FROM action_reservations WHERE case_id=?",
                               (session.case_id,)).fetchone()
            if max(used, session.actions_taken) >= self.limits["maximum_actions_per_case"]:
                return False
            if action == "A-04":
                count, total = db.execute("""
                    SELECT COUNT(*), COALESCE(SUM(cents), 0) FROM action_reservations
                    WHERE customer=? AND day=? AND action='A-04'
                """, (customer, day)).fetchone()
                if (count >= self.limits["maximum_holds_per_customer_per_day"] or
                        total + cents > 100 * self.limits["maximum_daily_hold_amount_myr"]):
                    return False
            return db.execute("""
                INSERT OR IGNORE INTO action_reservations VALUES (?, ?, ?, ?, ?, ?)
            """, (session.case_id, action, digest, customer, day, cents)).rowcount == 1
