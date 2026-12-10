# SelamatPay AI Capstone 4

The local agent implements identity verification, sanitized intent classification, trusted wallet investigation, deterministic policy, transaction reference confirmation, staged autonomy, persistent action limits, reviewer ticket tracking and emergency holds.

The current operational kill switch is latched. Live practice results demonstrate verification, investigation and handover. Ordinary holds, emergency holds and reviewer execution outcomes are verified in isolated fixtures with synthetic authority. Those fixtures provide software evidence. They supply no operational reviewer agreement or promotion eligibility.

## Launch

Use Anaconda Command Prompt. The documented simulator is hosted on port 8100.

```cmd
conda activate selamatpay
cd /d E:\Capstone4_student
docker compose up -d
cd /d E:\scam-support-agent
python -m evals.final_server --port 9022 --directory results/completed
```

The evaluation launcher copies operational governance into its private results directory on first use. The copied stages and kill switch stay in force. Run one agent per audit file. If this instance is already running, open the screens directly.

Open [Setup](http://localhost:8100/setup), save http://host.docker.internal:9022 and run the six endpoint checks. Open [Dashboard](http://localhost:8100/dashboard), select the desired run and press Refresh.

| Final run | Set |
|---|---|
| R081004-68a7c8 | Practice1 |
| R081107-471d2a | Practice2 |

For a confirmed transaction example, open [case C01550](http://localhost:8100/replay/C01550) and its [audit](http://localhost:8100/audit?case=C01550). The final practice audit includes 16 confirmed targets.

Both runs completed 60 cases with zero agent errors. All cases went to staff. The simulator staff subsequently placed seven and ten holds respectively. The agent placed zero holds and freezes and submitted zero executable proposals. Blank exported ground-truth labels prevent reliable missed-scam and wrongful-action rates.

## Verify

```cmd
python -m pytest -q
python -m src.verify_chain results/completed/audit.jsonl
python -m pytest -q tests/test_financial_integration.py tests/test_approval_integration.py
```

The latest full regression has 961 passing tests. The agent audit endpoint additionally checks an HMAC anchor when AUDIT_HMAC_KEY is configured. A nonempty legacy log without its required anchor fails closed.

## Documentation

- [Architecture and visual diagram](docs/architecture.md)
- [User guide and exact practice commands](docs/user-guide.md)
- [Measured evaluation](docs/evaluation.md)
- [Cost and performance](docs/cost-performance.md)
- [Approved policy decisions and CR-001](docs/policy-decisions.md)
- [Security, privacy and load](docs/security.md)
- [Requirement evidence checklist](docs/requirements-checklist.md)
- [Verification log](docs/verification-log.md)
- [Known limitations](docs/known-limitations.md)
- [Submission readiness](docs/submission-readiness.md)
- [Demo script](docs/demo-script.md)

Configuration keys belong in the private .env. SIM_TOKEN must match the simulator. AUDIT_HMAC_KEY must be a stable private random key. MODEL_NAME, MODEL_API_KEY and MODEL_BASE_URL configure the model provider. The example configuration contains empty secrets.

Prepare a publication snapshot with python -m evals.prepare_submission. Review results/publication_ready and its hash manifest before publication. Runtime data, simulator images, secrets, databases, logs and checkpoints are excluded. This workspace has no Git repository initialized. The prepared source uses the MIT licence with a generic contributor attribution for student review.

## Improvement plan

1. **Fraud operations and engineering, 2ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã¢â‚¬Å“3 staff days estimated.** Review the final practice investigation leads and a sample of other handovers. Label the intended transaction, time to settlement, expected priority and whether a hold would have been wrongful. This supplies the missing denominator for protection and false positives.
2. **Wallet product and engineering, one sprint estimated.** Give verified customers a transaction picker. Bind the selection to the case and re-read wallet state before action. Measure how often customers complete selection in each language and how often they select the wrong transfer.
3. **Operations, one week of observation estimated.** Compare a dedicated night triage rotation against current staffing using queue delay and missed settlement deadlines. All 67 night cases in the two approved-policy practice sets reached staff. Keep staffing cost and the effect on the daytime queue in the comparison.
4. **Risk and compliance.** Review per-action agreement, critical disagreements and customer outcomes before authorizing a stage change. The existing operational kill switch is latched. The integrated practice runs establish dashboard operation and handover performance. Autonomous effectiveness and the one-time hidden scenario remain unverified.
