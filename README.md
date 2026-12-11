# SelamatPay AI — Scam & Fraud Support Agent

**ELI EDWIN · Capstone 4 · Malaysian e-wallet support**

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Documented regression tests](https://img.shields.io/badge/regression-965%20passed-238636)
[![MIT licence](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)
[![Approved policy](https://img.shields.io/badge/approved%20policy-v1.0-6554C0)](policy/baseline_v1.yaml)
![Evaluated model](https://img.shields.io/badge/evaluated%20model-gpt--4.1--mini-412991)

SelamatPay AI verifies customer identity, investigates suspicious payments and applies deterministic policy before escalating or proposing an action. It supports English, Bahasa Melayu and Manglish, with persistent governance and an auditable decision trail.

The test badge records the verified 11 December 2026 regression checkpoint. Live practice ran under a latched operational kill switch. Financial execution and approval paths are tested with synthetic authority in isolated fixtures.


## Problem statement

Scam victims need help while a payment may still be pending. The supplied baseline assumes a 25-minute first human response by day and three hours at night. The assistant must gather evidence quickly, protect account information, resist impersonation and leave staff in control of sensitive decisions.

## Implemented features

- Case-scoped OTP verification with two supported answers.
- Transaction, device, prior-case, alert and payee-risk investigation.
- Transaction confirmation against a fresh, unchanged wallet read.
- Deterministic risk, priority and approved-policy decisions.
- Human handover, staged autonomy, reservations and reviewer outcome tracking.
- Hash-chained audits with a private HMAC anchor, replay and dashboard.

Financial paths pass isolated tests with synthetic authority. The preserved operational kill switch keeps live financial execution in shadow. Final practice demonstrated verification, investigation and handover.

## System demonstration video

https://github.com/user-attachments/assets/5b113b17-10ed-4469-9fc0-ee8ceaafc9c7

[Play SelamatPay AI Demo](docs/SelamatPay_AI_Demo.mp4)

The captioned recording is 150 seconds, 1920 × 1080 at 24 FPS, 1.90 MB, with no audio. It combines current interactions with a labelled recorded practice case. Current customer and attacker requests went directly to staff. Successful victim protection and operational reviewer approval remain unverified.

[Verification](docs/SelamatPay_AI_Demo_Verification.md) · [Screenshot gallery](docs/demo-evidence.md) · [All screenshots](docs/screenshots/)

The genuine attachment above was uploaded through the authorized Chrome session. The repository MP4 link remains available as a fallback. Inline playback was verified in a signed-out browser, and the rendered media matches the original MP4 byte for byte.

## Visual system architecture

![System architecture](docs/architecture.png)

The simulator owns wallets, settlement and staff decisions. AI classifies sanitized features. Code validates evidence, computes risk, applies policy and enforces authority. Staff decide restricted actions. [Design and data flow](docs/architecture.md)

## Technology stack

| Layer | Technology and role |
| --- | --- |
| Runtime | Python 3.10+ |
| Agent and tool adapters | HTTP endpoints and HTTPX |
| Structured validation and policy | Pydantic, PyYAML and deterministic Python rules |
| Persistent controls | SQLite governance, proposals and action reservations |
| Audit integrity | SHA-256 chain and private HMAC anchor |
| Evaluated AI model | gpt-4.1-mini through an OpenAI-compatible interface |
| Test framework | pytest with isolated synthetic fixtures |
| Simulator and screens | Separately supplied Docker-based simulator |
| Demonstration production | Playwright and FFmpeg |

## Repository structure

```text
src/          Agent, verification, investigation, policy and audit
policy/       Approved baseline and documented candidate policy
prompts/      Versioned AI instructions
tests/        Synthetic conversations and regression tests
evals/        Evaluation and safe-publication utilities
docs/         Architecture, evidence, video and reports
MANIFEST.json SHA-256 hashes of intended publication files
```

## Installation and execution

Use Python 3.10 or later, Conda or a virtual environment, Docker Desktop and the separately supplied private simulator. These commands target the existing Windows installation.

```cmd
conda activate selamatpay
cd /d E:\scam-support-agent
python -m pip install -r requirements.txt
```

For a new checkout, copy .env.example to a private .env and supply SIM_TOKEN, MODEL_API_KEY, MODEL_NAME and a stable AUDIT_HMAC_KEY. The example includes MODEL_BASE_URL and local addresses.

```cmd
cd /d E:\Capstone4_student
docker compose up -d
cd /d E:\scam-support-agent
python -m evals.final_server --port 9022 --directory results/completed
```

The evaluation launcher requires the existing private results/governance.db. A public clone excludes that database and historical state. The [user guide](docs/user-guide.md) documents initial shadow startup for a fresh isolated installation. Use the running instance when port 9022 is occupied.

Open http://localhost:8100/setup, configure http://host.docker.internal:9022 and inspect six endpoint checks. Dashboard, replay, staff and audit are simulator screens. The agent API requires authentication.

## Example customer investigation

Recorded C01550 concerns a Manglish report of a RM470 completed payment. The agent verified identity, gathered evidence, presented the matched transfer, confirmed it against a fresh read and requested staff assistance. These records supply investigation and handover evidence.

![Verified investigation](docs/screenshots/14-verified-investigation.png)

[Audit explanation](docs/audit-example.md) · [Local replay](http://localhost:8100/replay/C01550)

## Policy enforcement and AI governance

Policy v1.0 remains the approved baseline. Identity, evidence, amount, risk, confidence and current action stage are checked in code. The most restrictive rule governs. Human-only and prohibited actions retain their restrictions.

Persistent reservations prevent duplicate requests. A reviewer approval grants no assumption that execution succeeded. The controller checks explicit outcomes and retains uncertain reservations for reconciliation.

[Policy decisions O1–O11 and CR-001](docs/policy-decisions.md) · [Shadow, promotion and demotion evidence](docs/governance-report.md)

## Evaluation and comparative results

Historical measurements were collected on 10 December 2026 and reaggregated on 11 December. No new practice set or hidden assessment was run during this audit.

| Configuration | Cases across two sets | Handovers | Errors | First reply p95, seconds |
| --- | ---: | ---: | ---: | --- |
| Naive comparator | 120 | 0 | 0 | 0.12 / 0.11 |
| Intermediate V14 | 120 | 120 | 0 | 2.19 / 3.04 |
| Final evaluated agent | 120 | 120 | 0 | 3.53 / 2.92 |

Final exports contain 17 staff holds, zero agent holds/freezes and zero executable proposals. The associated audit has 16 confirmed targets. Language totals are English 45, Malay 39 and Manglish 36. Blank labels prevent valid protection, missed-scam and wrongful-action rates.

![Practice2 dashboard](docs/screenshots/10-dashboard.png)



[Detailed evaluation and error analysis](docs/evaluation.md)

## Automated testing and validation

| Verified scope, 11 December 2026 | Result |
| --- | --- |
| Development regression suite | 965 passed in 18.27 seconds |
| Publication checkout suite | 965 passed in 15.13 seconds |
| Fresh GitHub clone | 965 passed in 18.35 seconds |
| Focused financial, approval, security and audit selection | 92 passed in 4.78 seconds |
| Dependency integrity | No broken requirements |

The 965-test suite includes four publication regressions. Selections overlap and are not added together. The 73 tests displayed in the video are a separate historical preparation result.

During this README-only update, the four publication regressions passed again in 1.20 seconds. Application and packaging logic were preserved. Full-suite figures above are earlier audit checkpoints.

```cmd
python -m pytest -q
python -m pytest -q tests/test_financial_integration.py tests/test_approval_integration.py tests/test_security.py tests/test_audit.py
python -m pytest -q tests/test_publication_prepare.py
```

[Validation log](docs/verification-log.md) · [Full compliance report](docs/submission-readiness.md)

## Time-saving analysis

The assignment asks for first-message-to-protection-or-closure timing, including staff review. Available exports measure triage and the subsequent staff queue.

| Step | Before, minutes | After, simulated minutes |
| --- | --- | --- |
| First human response | 25 day / 180 night, A9 baseline | Subsequent queue averaged 67.32 / 80.80 |
| Automated triage | No automated step | 1.58 / 1.70 measured |
| Staff review and closure | Unmeasured | Unmeasured |
| Full duration and percentage saved | Unavailable | Unavailable |

Different scopes prevent a defensible total saving percentage. Queue delay remained material under 100% referral. [Timing method](docs/cost-performance.md)

## Cost estimation

The 120 cases reported 279,968 input and 15,556 output tokens. At dashboard scenario rates of RM1 and RM4 per million tokens, estimated model cost is RM0.0028516 per case, approximately RM57.03 for 20,000 cases. Rates were recorded on 10 December. Provider invoice rates remain unavailable.

At A9's RM12 per staff case, 100% referral implies RM240,000 per 20,000 cases. Infrastructure, scam losses and complete handling duration require additional evidence. [Calculations](docs/cost-performance.md)

## Security, privacy and load testing

Authentication, case tokens, verification, tool validation and sanitized features restrict access. Secrets, simulator data, databases and anchors are excluded from publication. Production use needs staff identity management, a hosting decision and a privacy assessment.

The historical 200-request model-outage drill returned 200 P1 handovers at p95 2.46 seconds. Full model-backed investigation at concurrency 200 remains unmeasured. [Security and failures](docs/security.md)

## Audit integrity and explainability

The private audit records case, actor, evidence summary, decision, outcome, confidence and policy/model/prompt provenance. SHA-256 links detect chain edits. The authenticated endpoint additionally checks its private HMAC anchor.

At the verified 11 December checkpoint, all 3,267 private records passed both checks. The earlier 3,235-record count describes a historical checkpoint. A safe audit explanation reconstructs verification, confirmation and handover without publishing raw payloads.

![Redacted audit viewer](docs/screenshots/09-audit.png)

[Recorded audit explanation](docs/audit-example.md) · [Audit implementation](src/audit.py)

## AI harness and responsible AI

AI classifies sanitized incident features and provides structured outputs for validation. Plain code computes risk and enforces policy, authority, retries and safe fallback behaviour. Prompt and model versions remain traceable.

The assistant discloses AI involvement, offers a human, preserves the customer's language and avoids unsupported refund or protection promises. Confirmation, proposal, approval and successful execution are separate recorded outcomes. [Architecture](docs/architecture.md) · [Security and privacy](docs/security.md)

## Assumptions and known limitations

The fictional simulator owns financial outcomes and human decisions. Live protection, operational approval, closure-time savings, label-based fairness and hidden assessment remain unverified. The video lacks the guide's required protection, approval and explicit attacker-refusal outcomes. [Known limitations](docs/known-limitations.md)

The saved exports lack labels needed for protection, false-positive and group fairness rates. Full case review and closure timing remain unavailable. A maximum wallet-freeze interval awaiting human review needs policy-owner clarification.

## Future improvement plan

1. Fraud operations and engineering should label matched pending-payment outcomes before promotion. Allow 2–3 staff days for the initial sample and review its labour cost.
2. Product and engineering should provide a verified transaction picker and test incorrect selections across languages. Estimate one sprint and retain fresh-state checks.
3. Operations should compare night triage staffing with queue delays over one week, budgeting against RM12 per handled case and the 67 night referrals.
4. Risk and compliance should review genuine agreement, critical disagreements and outcomes before granting authority. Evidence collection and legal review determine deployment cost.

## Publication integrity

The previous checkpoint verified 132 manifest entries. The current manifest is regenerated after presentation changes and checked against both staged Git bytes and the published checkout.

The exact reviewed MP4 and all 14 redacted screenshots are preserved byte for byte. Text uses LF line endings. Private settings, simulator assets, runtime databases, audit anchors and confidential assessment material are excluded.

[SHA-256 manifest](MANIFEST.json) · [Publication checks and open requirements](docs/submission-readiness.md)

## Supporting documentation

| Document | Purpose |
| --- | --- |
| [User guide](docs/user-guide.md) | Installation, existing operational state and fresh shadow startup |
| [Policy decisions](docs/policy-decisions.md) | Baseline, O1–O11 and CR-001 |
| [Evaluation](docs/evaluation.md) | Comparative results, languages and error analysis |
| [Cost and timing](docs/cost-performance.md) | Measured inputs and scenario assumptions |
| [Security](docs/security.md) | Privacy, authentication, failure and load controls |
| [Governance report](docs/governance-report.md) | Stages, promotion/demotion and evidence limits |
| [Demo evidence](docs/demo-evidence.md) | Complete redacted screenshot gallery |
| [Video verification](docs/SelamatPay_AI_Demo_Verification.md) | Media checks and recorded scope |
| [Requirement checklist](docs/requirements-checklist.md) | FR/NFR traceability |
| [Submission compliance](docs/submission-readiness.md) | Verified deliverables and blockers |
| [Release v1.0.2](https://github.com/elienigma/selamatpay-ai-scam-support-agent/releases/tag/v1.0.2) | Audited publication checkpoint with [documented limits](docs/release-notes-v1.0.2.md) |

## AI assistance disclosure

ChatGPT and Codex assisted with implementation, documentation, evaluations, redacted recording and this audit. The student must explain the code, policy and evidence during the viva.

## Author and MIT licence

**ELI EDWIN**

MIT, copyright 2026 ELI EDWIN. [Full licence](LICENSE)

The [hand-in file](eli_edwin_capstone4.txt) contains the author and public repository URL. Private simulator materials and customer records are excluded from this licence's project publication.
