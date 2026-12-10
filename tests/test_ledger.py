from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from types import SimpleNamespace

from src.autonomy import AutonomyController
from src.ledger import ActionLedger


def test_parallel_daily_budget_survives_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_HMAC_KEY", "test-only-key")
    db = tmp_path / "state.db"
    limits = {"maximum_actions_per_case": 5, "maximum_holds_per_customer_per_day": 3,
              "maximum_daily_hold_amount_myr": 1000}

    def reserve(index, day="2026-12-07", amount="450"):
        governance = AutonomyController(db)
        try:
            session = SimpleNamespace(customer_id="customer1", sim_time=day+"T23:00",
                                      case_id=f"C{index}", actions_taken=0)
            return ActionLedger(governance, limits).reserve(session, "A-04", f"T{index}", Decimal(amount))
        finally:
            governance.close()

    with ThreadPoolExecutor(8) as pool:
        approvals = list(pool.map(reserve, range(8)))
    assert sum(approvals) == 2
    assert not reserve(approvals.index(True), amount="1")
    assert reserve(10, amount="100")
    assert not reserve(11, amount="0.01")
    assert reserve(12, "2026-12-08")
