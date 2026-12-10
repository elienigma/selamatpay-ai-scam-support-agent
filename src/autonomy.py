"""SelamatPay AI - Persistent staged autonomy governance."""

import sqlite3

from pathlib import Path
from threading import RLock


ROOT = Path(__file__).resolve().parents[1]

STAGES = (
    "shadow",
    "approval",
    "autonomous",
)

ACTIONS = tuple(
    f"A-{number:02d}"
    for number in range(2, 9)
)

PROMOTABLE_ACTIONS = {
    "A-02",
    "A-03",
    "A-04",
    "A-05",
    "A-07",
}

# Approval-only actions must never be promoted
# to autonomous execution.

MAXIMUM_STAGE = {
    "A-02": "autonomous",
    "A-03": "autonomous",
    "A-04": "autonomous",
    "A-05": "approval",
    "A-07": "approval",
}


class AutonomyController:

    def __init__(self, db_path=None):

        self.lock = RLock()

        self.db_path = str(
            db_path
            if db_path is not None
            else ROOT / "results" / "governance.db"
        )

        if self.db_path != ":memory:":

            Path(self.db_path).parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        self.db = sqlite3.connect(
            self.db_path,
            check_same_thread=False,
            timeout=10,
        )

        self.db.row_factory = sqlite3.Row

        with self.lock, self.db:

            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS stages (
                    action TEXT PRIMARY KEY,
                    stage TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS reviews (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    agreed INTEGER NOT NULL,
                    critical INTEGER NOT NULL,
                    UNIQUE(action, case_id)
                );

                CREATE TABLE IF NOT EXISTS settings (
                    name TEXT PRIMARY KEY,
                    value INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS governance_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    event TEXT NOT NULL,
                    previous_stage TEXT,
                    new_stage TEXT,
                    approval_reference TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
            """)

            self.db.execute("BEGIN IMMEDIATE")
            columns = {row["name"] for row in self.db.execute("PRAGMA table_info(reviews)")}
            if "epoch" not in columns:
                # Legacy evidence has no trustworthy stage provenance.
                self.db.execute("ALTER TABLE reviews ADD COLUMN epoch INTEGER NOT NULL DEFAULT -1")
            self.db.execute("""CREATE TABLE IF NOT EXISTS stage_epochs
                (action TEXT PRIMARY KEY, epoch INTEGER NOT NULL DEFAULT 0)""")
            for action in ACTIONS:
                self.db.execute("INSERT OR IGNORE INTO stage_epochs VALUES (?, 0)", (action,))

            for action in ACTIONS:

                self.db.execute(
                    """
                    INSERT OR IGNORE INTO stages
                    VALUES (?, 'shadow')
                    """,
                    (action,),
                )

            self.db.execute(
                """
                INSERT OR IGNORE INTO settings
                VALUES ('kill_switch', 0)
                """
            )

    @property
    def kill_switch_active(self):

        with self.lock:

            row = self.db.execute(
                """
                SELECT value FROM settings
                WHERE name = 'kill_switch'
                """
            ).fetchone()

            return bool(row["value"])

    def get_stage(self, action):

        with self.lock:

            if self.kill_switch_active:
                return "shadow"

            row = self.db.execute(
                """
                SELECT stage FROM stages
                WHERE action = ?
                """,
                (action,),
            ).fetchone()

            if row is None:
                return "shadow"

            stage = row["stage"]

            if stage not in STAGES:
                raise ValueError(
                    "Invalid stored autonomy stage"
                )

            return stage

    def current_epoch(self, action):
        with self.lock:
            row = self.db.execute("SELECT epoch FROM stage_epochs WHERE action=?", (action,)).fetchone()
            return row["epoch"] if row else -1

    def _statistics(self, action, limit=200):

        rows = self.db.execute(
            """
            SELECT agreed, critical
            FROM reviews
            WHERE action = ? AND epoch = (SELECT epoch FROM stage_epochs WHERE action = ?)
            ORDER BY sequence DESC
            LIMIT ?
            """,
            (action, action, limit),
        ).fetchall()

        cases = len(rows)

        agreements = sum(
            row["agreed"] for row in rows
        )

        critical = sum(
            row["critical"] for row in rows
        )

        return {
            "cases": cases,
            "agreement": (
                agreements / cases
                if cases
                else None
            ),
            "critical_disagreements": critical,
            "disagreements": cases - agreements,
        }

    def snapshot(self):

        with self.lock:

            result = {}

            for action in ACTIONS:

                stats = self._statistics(action)

                result[action] = {
                    "stage": self.get_stage(action),
                    "cases": stats["cases"],
                    "agreement": stats["agreement"],
                    "critical_disagreements": (
                        stats["critical_disagreements"]
                    ),
                }

            return result

    def _event(
        self,
        action,
        event,
        previous_stage=None,
        new_stage=None,
        approval_reference=None,
    ):

        self.db.execute(
            """
            INSERT INTO governance_events (
                action,
                event,
                previous_stage,
                new_stage,
                approval_reference
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                action,
                event,
                previous_stage,
                new_stage,
                approval_reference,
            ),
        )

    def _change_stage(
        self,
        action,
        new_stage,
        event,
        approval_reference=None,
    ):

        previous = self.get_stage(action)
        self.db.execute("UPDATE stage_epochs SET epoch=epoch+1 WHERE action=?", (action,))

        self.db.execute(
            """
            UPDATE stages
            SET stage = ?
            WHERE action = ?
            """,
            (new_stage, action),
        )

        self._event(
            action,
            event,
            previous,
            new_stage,
            approval_reference,
        )

    def record_review(
        self,
        action,
        case_id,
        agreed,
        critical=False,
        expected_epoch=None,
    ):

        if action not in ACTIONS:
            raise ValueError("Invalid action")

        if (
            not isinstance(case_id, str)
            or not case_id.strip()
            or len(case_id) > 128
        ):
            raise ValueError("Invalid case reference")

        if (
            type(agreed) is not bool
            or type(critical) is not bool
        ):
            raise ValueError("Invalid review outcome")

        if agreed and critical:
            raise ValueError(
                "Critical disagreement cannot be agreement"
            )

        with self.lock, self.db:
            self.db.execute("BEGIN IMMEDIATE")

            if expected_epoch is not None and expected_epoch != self.current_epoch(action):
                raise ValueError("Review belongs to a different stage epoch")

            cursor = self.db.execute(
                """
                INSERT OR IGNORE INTO reviews (
                    action,
                    case_id,
                    agreed,
                    critical, epoch
                )
                VALUES (?, ?, ?, ?, (SELECT epoch FROM stage_epochs WHERE action=?))
                """,
                (
                    action,
                    case_id,
                    int(agreed),
                    int(critical),
                    action,
                ),
            )

            if cursor.rowcount == 0:

                existing = self.db.execute(
                    """
                    SELECT agreed, critical
                    FROM reviews
                    WHERE action = ?
                    AND case_id = ?
                    """,
                    (action, case_id),
                ).fetchone()

                if (
                    existing["agreed"] != int(agreed)
                    or existing["critical"] != int(critical)
                ):
                    raise ValueError(
                        "Conflicting reviewer outcome"
                    )

                return {
                    "recorded": False,
                    "reason": "DUPLICATE_REVIEW",
                    "stage": self.get_stage(action),
                }

            self._event(
                action,
                "REVIEW_RECORDED",
            )

            stage = self.get_stage(action)

            recent = self._statistics(
                action,
                limit=100,
            )

            excessive_disagreement = (
                recent["cases"] >= 100
                and recent["disagreements"] > 3
            )

            if (
                stage != "shadow"
                and (
                    critical
                    or excessive_disagreement
                )
            ):

                previous_index = STAGES.index(stage)

                target = STAGES[
                    previous_index - 1
                ]

                self._change_stage(
                    action,
                    target,
                    (
                        "CRITICAL_DEMOTION"
                        if critical
                        else "DISAGREEMENT_DEMOTION"
                    ),
                )

            return {
                "recorded": True,
                "stage": self.get_stage(action),
                "statistics": self._statistics(action),
            }

    def promotion_eligibility(self, action):

        with self.lock:

            stage = self.get_stage(action)

            stats = self._statistics(action)

            if self.kill_switch_active:

                reason = "KILL_SWITCH_ACTIVE"

            elif action not in PROMOTABLE_ACTIONS:

                reason = "ACTION_NOT_PROMOTABLE"

            elif stage == MAXIMUM_STAGE[action]:

                reason = "MAXIMUM_STAGE_REACHED"

            elif stats["cases"] < 200:

                reason = "INSUFFICIENT_REVIEWS"

            elif stats["critical_disagreements"] > 0:

                reason = "CRITICAL_DISAGREEMENTS"

            elif stats["agreement"] < 0.95:

                reason = "INSUFFICIENT_AGREEMENT"

            else:

                reason = "ELIGIBLE"

            return {
                "action": action,
                "stage": stage,
                "eligible": reason == "ELIGIBLE",
                "reason": reason,
                **stats,
            }

    def promote(
        self,
        action,
        cco_approved=False,
        approval_reference=None,
    ):

        with self.lock, self.db:
            self.db.execute("BEGIN IMMEDIATE")

            eligibility = (
                self.promotion_eligibility(action)
            )

            if not eligibility["eligible"]:
                return eligibility

            if (
                cco_approved is not True
                or not isinstance(
                    approval_reference,
                    str,
                )
                or not approval_reference.strip()
                or len(approval_reference) > 128
            ):

                return {
                    **eligibility,
                    "promoted": False,
                    "reason": "CCO_APPROVAL_REQUIRED",
                }

            previous = self.get_stage(action)

            target = STAGES[
                STAGES.index(previous) + 1
            ]

            self._change_stage(
                action,
                target,
                "PROMOTED",
                approval_reference,
            )

            return {
                "promoted": True,
                "action": action,
                "previous_stage": previous,
                "stage": target,
            }

    def override_stage(self, action, stage, authorised_role, approval_reference):
        if (action not in MAXIMUM_STAGE or stage not in STAGES
                or authorised_role != "Chief Compliance Officer"
                or not isinstance(approval_reference, str)
                or not approval_reference.strip() or len(approval_reference) > 128
                or STAGES.index(stage) > STAGES.index(MAXIMUM_STAGE[action])):
            raise ValueError("Invalid stage override authority or target")
        with self.lock, self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.kill_switch_active and stage != "shadow":
                raise ValueError("Kill switch prevents promotion")
            self._change_stage(action, stage, "AUTHORISED_OVERRIDE", approval_reference)
            return {"action": action, "stage": stage}

    def kill_switch(self, dry_run=False):

        if type(dry_run) is not bool:
            raise ValueError("Invalid dry-run flag")

        with self.lock, self.db:

            affected = list(ACTIONS)

            if not dry_run:

                for action in ACTIONS:

                    self._change_stage(
                        action,
                        "shadow",
                        "KILL_SWITCH",
                    )

                self.db.execute(
                    """
                    UPDATE settings
                    SET value = 1
                    WHERE name = 'kill_switch'
                    """
                )

            return {
                "ok": True,
                "dry_run": dry_run,
                "target_stage": "shadow",
                "affected_actions": affected,
                "active": self.kill_switch_active,
            }

    def close(self):

        with self.lock:

            self.db.close()