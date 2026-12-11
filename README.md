# SelamatPay AI — Scam & Fraud Support Agent

SelamatPay AI is a multilingual fraud support agent for e-wallet services, combining AI-assisted scam investigation, identity verification, risk assessment, policy-based decision-making and human escalation with tamper-evident auditing.

## Problem

Scam victims may report unauthorized or suspicious payments after funds have left their wallets. A support assistant must respond quickly without bypassing identity checks, exposing account data, or claiming it has recovered money.

## What it does

**Implemented:** English, Bahasa Melayu and Manglish support; identity-verification gates; trusted wallet investigation; transaction confirmation with a fresh-state recheck; deterministic policy rules; risk and priority triage; human handover; staged autonomy and kill switch; persistent action reservations and reviewer ticket tracking; tamper-evident auditing.

**Validated scope:** Financial hold, emergency and approval paths pass isolated synthetic integration tests. Final live-practice evaluation ran with the operational kill switch active. It demonstrated verification, investigation, handover, dashboard, and audit endpoints, **not** live autonomous financial intervention or real reviewer approval.

## Demo video

[![Play the 2 minute 30 second demonstration](docs/screenshots/01-introduction.png)](docs/SelamatPay_AI_Demo.mp4)

[Play the MP4](docs/SelamatPay_AI_Demo.mp4) ? [Screenshot gallery](docs/demo-evidence.md) ? [Verification report](docs/SelamatPay_AI_Demo_Verification.md)

The captioned 1080p recording combines current simulator interactions with a labelled verified practice case, policy rules, staff console, audit integrity and dashboard results. Current customer and attacker requests went directly to staff. Financial protection and operational approval remain unverified under the preserved kill switch.

The repository stores the MP4. The assignment's inline README video player still requires a GitHub user-attachment upload.

## Architecture

![SelamatPay AI architecture](docs/architecture.png)

The [architecture notes](docs/architecture.md) distinguish simulator-owned wallet settlement and staff decisions from the local agent's identity, investigation, policy, financial-operation reservations, and audit layers.

## How to run

Prerequisites: Windows with Anaconda/Miniconda, Python dependencies from [requirements.txt](requirements.txt), Docker, and the **separately provided private simulator** (its image and secrets are deliberately not published).

1. In Anaconda Command Prompt, activate the existing `selamatpay` environment, or create an appropriate Python environment and install the requirements.
2. Copy `.env.example` to a **private** `.env` and configure your own `SIM_TOKEN`, `MODEL_API_KEY` and `AUDIT_HMAC_KEY`. Do not commit this file.
3. Start the supplied simulator from its private folder, then start the agent:

```cmd
cd /d E:\Capstone4_student
docker compose up -d
cd /d E:\scam-support-agent
conda activate selamatpay
python -m pip install -r requirements.txt
python -m evals.final_server --port 9022 --directory results/completed
```

4. Open [simulator Setup](http://localhost:8100/setup) locally, configure `http://host.docker.internal:9022`, and complete the six connection checks.
5. Use [Dashboard](http://localhost:8100/dashboard) locally. Final practice runs: **R081004-68a7c8** (practice1) and **R081107-471d2a** (practice2).

These are **example Windows paths**, not portable one-command setup. A fresh evaluator needs access to the private simulator and suitable environment keys. See the [user guide](docs/user-guide.md).

## Example — recorded customer case

Recorded case **C01550**: a Manglish-speaking customer reported a **RM470 completed payment**. The agent verified identity, investigated wallet evidence, presented the uniquely matched transfer, checked again that the transaction had not changed, and escalated the reported unauthorized transfer to staff. This was a **human handover**, not an agent-issued hold or reversal.

In the local simulator: [case replay](http://localhost:8100/replay/C01550) and [case audit](http://localhost:8100/audit?case=C01550).

## Time saved and operational response

The evaluated practice sets had mean automated triage times of **1.58 and 1.70 simulated minutes**. Mean subsequent staff queues were **67.32 and 80.80 simulated minutes**. The provided benchmark for first human response is **25 minutes by day and 180 minutes by night**. The exported evidence does **not** establish an equivalent end-to-end closure-time saving, so no unsupported total time-saved percentage is claimed. See [measured evaluation](docs/evaluation.md).

## Cost estimate

Observed model use across 120 evaluated cases: 279,968 input tokens and 15,556 output tokens. At the *simulator dashboard's assumed rates* of RM1 per million input tokens and RM4 per million output tokens, estimated model cost is **RM0.0029 per case**, or **RM57.03 per 20,000 cases**. This is not a provider invoice. At the assignment's assumed RM12 per staff case, the observed 100% referral pattern implies **RM240,000 per 20,000 cases** in staff handling, excluding infrastructure, closure duration and unmeasured scam losses. See [cost and performance](docs/cost-performance.md).

## Evaluation

- **961** passing regression tests (last documented full test run).
- **120/120** final practice cases handed to staff, with **zero agent errors**.
- **17 holds performed by simulator staff**, **zero holds/freezes by the agent**, and zero executable reviewer proposals in those live practice runs.
- **200/200** concurrent model-outage requests followed the fail-safe P1-handover path.
- **16** transaction targets confirmed in recorded audit evidence.
- Languages: English 45, Bahasa Melayu 39, Manglish 36 cases, with all handed over.

The simulator's exported ground-truth labels were blank: victim protection, missed-scam and wrongful-action rates cannot be validly computed. The one-time hidden assessment was not run. Detailed comparator results and caveats are in [evaluation.md](docs/evaluation.md).

## Security, audit, load and AI harness

HTTP authentication, verification gating, sanitization and injection defenses, deterministic policy, stable HMAC-anchored hash-chained audits, stage governance and kill-switch controls are documented in [security.md](docs/security.md). Neither real production identity infrastructure nor PDPA compliance is certified. The 200-request load drill exercises *model-outage handover*, not 200 concurrent live model-backed investigations.

## Assumptions, risks and limitations

A privately supplied simulator owns wallets, settlement, reviewer actions and the evaluation clock. No simulator image, private audit records, secrets or customer replay exports should be committed. All financial authorization evidenced by tests is synthetic. Current operational autonomy remains disabled. See [known limitations](docs/known-limitations.md).

## Documentation

- [System architecture](docs/architecture.md)
- [User guide](docs/user-guide.md)
- [Evaluation](docs/evaluation.md)
- [Costs and performance](docs/cost-performance.md)
- [Policy decisions and CR-001](docs/policy-decisions.md)
- [Security and load](docs/security.md)
- [Evidence checklist](docs/requirements-checklist.md)
- [Verification log](docs/verification-log.md)
- [Submission status](docs/submission-readiness.md)
- [Known limitations](docs/known-limitations.md)
- [Original demo script](docs/demo-script.md)

## AI assistance

ChatGPT and Codex assisted with implementation guidance, editing, documentation, evaluation workflows and demonstration preparation. Source code and test claims should be assessed from the committed files and recorded evidence.

## Improvement plan

1. **Fraud operations and engineering, 2-3 staff days estimated.** Review the final practice investigation leads and a sample of other handovers. Label the intended transaction, time to settlement, expected priority and whether a hold would have been wrongful. This supplies the missing denominator for protection and false positives.

2. **Wallet product and engineering, one sprint estimated.** Give verified customers a transaction picker. Bind the selection to the case and re-read wallet state before action. Measure how often customers complete selection in each language and how often they select the wrong transfer.

3. **Operations, one week of observation estimated.** Compare a dedicated night triage rotation against current staffing using queue delay and missed settlement deadlines. All 67 night cases in the two approved-policy practice sets reached staff. Keep staffing cost and the effect on the daytime queue in the comparison.

4. **Risk and compliance.** Review per-action agreement, critical disagreements and customer outcomes before authorizing a stage change. The existing operational kill switch is latched. The integrated practice runs establish dashboard operation and handover performance. Autonomous effectiveness and the one-time hidden scenario remain unverified.

## License

[MIT](LICENSE). The generic licence attribution should be reviewed by the repository owner.


## Submission

Hand in [eli_edwin_capstone4.txt](eli_edwin_capstone4.txt) with the public repository URL. The file uses ELI EDWIN from the earlier capstone submission. Review that spelling before submission. [Submission status](docs/submission-readiness.md) lists remaining assessment and evidence requirements.
