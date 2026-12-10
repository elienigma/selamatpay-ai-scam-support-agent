# Agent modules

Run the agent from the project root with python -m src.agent. The root README and docs/user-guide.md describe the demonstrated evaluation launcher, which uses copied governance and a separate audit log.

| Module | Responsibility |
|---|---|
| agent.py | Case conversation, verification, policy routing, reviewer waiting and emergency waiting |
| service.py | Authenticated HTTP endpoints |
| tools.py | Case-scoped simulator tool requests and privacy-preserving audit observer |
| policy_engine.py | Approved deterministic action constraints |
| decision_pipeline.py | Classification, trusted evidence and risk context |
| confirmation_flow.py | Presented transaction or receipt-reference confirmation against a fresh wallet read |
| actions.py | Permitted direct actions and idempotency keys |
| emergency.py | Baseline A8 eligibility, overdue P1 evidence, budget reservation and notification |
| reviewer.py | Policy and stage controlled proposal submission |
| proposals.py | Persistent proposal lifecycle and outcome reconciliation |
| autonomy.py | Stage epochs, promotion, demotion, override and kill switch |
| ledger.py | Persistent case and customer-day reservations |
| audit.py | Hash chain, keyed tail anchor, redaction and export |
| verify_chain.py | Independent checker for the documented hash-chain format |

Configuration comes from the environment and the private project .env. Public example configuration contains empty secrets. The isolated financial tests use fictional customers, temporary databases and synthetic authority.
