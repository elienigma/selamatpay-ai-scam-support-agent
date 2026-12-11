# SelamatPay AI — Scam & Fraud Support Agent

A multilingual e-wallet support agent that verifies identity, investigates suspicious payments and applies code-enforced policy before escalating or proposing an action.

**Author — ELI EDWIN**
**Capstone 4 · Approved policy v1.0 · English, Bahasa Melayu and Manglish**

## Problem

Scam victims need help while a payment may still be pending. The supplied baseline assumes a 25-minute first human response by day and three hours at night. The assistant must gather evidence quickly, protect account information, resist impersonation and leave staff in control of sensitive decisions.

## Implemented features

- Case-scoped OTP verification with two supported answers.
- Transaction, device, prior-case, alert and payee-risk investigation.
- Transaction confirmation against a fresh, unchanged wallet read.
- Deterministic risk, priority and approved-policy decisions.
- Human handover, staged autonomy, reservations and reviewer outcome tracking.
- Hash-chained audits with a private HMAC anchor, replay and dashboard.

Financial paths pass isolated tests with synthetic authority. The preserved operational kill switch keeps live financial execution in shadow. Final practice demonstrated verification, investigation and handover.

## Demo video

[Play SelamatPay AI Demo](docs/SelamatPay_AI_Demo.mp4)

The captioned recording is 150 seconds, 1920 × 1080 at 24 FPS, 1.90 MB, with no audio. It combines current interactions with a labelled recorded practice case. Current customer and attacker requests went directly to staff. Successful victim protection and operational reviewer approval remain unverified.

[Verification](docs/SelamatPay_AI_Demo_Verification.md) · [Screenshot gallery](docs/demo-evidence.md) · [All screenshots](docs/screenshots/)

The guide requires a genuine GitHub attachment URL for an inline README player. The available browser requires sign-in at the uploader. The MP4 link above is available while attachment embedding remains open.

## Architecture

![System architecture](docs/architecture.png)

The simulator owns wallets, settlement and staff decisions. AI classifies sanitized features. Code validates evidence, computes risk, applies policy and enforces authority. Staff decide restricted actions. [Design and data flow](docs/architecture.md)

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

## Example investigation

Recorded C01550 concerns a Manglish report of a RM470 completed payment. The agent verified identity, gathered evidence, presented the matched transfer, confirmed it against a fresh read and requested staff assistance. These records supply investigation and handover evidence.

![Verified investigation](docs/screenshots/14-verified-investigation.png)

[Audit explanation](docs/audit-example.md) · [Local replay](http://localhost:8100/replay/C01550)

## Evaluation and comparison

Historical measurements were collected on 10 December 2026 and reaggregated on 11 December. No new practice set or hidden assessment was run during this audit.

| Configuration | Cases across two sets | Handovers | Errors | First reply p95, seconds |
| --- | ---: | ---: | ---: | --- |
| Naive comparator | 120 | 0 | 0 | 0.12 / 0.11 |
| Intermediate V14 | 120 | 120 | 0 | 2.19 / 3.04 |
| Final evaluated agent | 120 | 120 | 0 | 3.53 / 2.92 |

Final exports contain 17 staff holds, zero agent holds/freezes and zero executable proposals. The associated audit has 16 confirmed targets. Language totals are English 45, Malay 39 and Manglish 36. Blank labels prevent valid protection, missed-scam and wrongful-action rates.

![Practice2 dashboard](docs/screenshots/10-dashboard.png)

The original suite passed 961 tests on 11 December in 16.19 seconds. A focused financial, approval, security and audit selection passed 92 tests in 4.78 seconds. Four publication regressions were then added. [Compliance](docs/submission-readiness.md) records the final combined result. These selections overlap.

[Detailed evaluation](docs/evaluation.md)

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

## Security, privacy and load

Authentication, case tokens, verification, tool validation and sanitized features restrict access. Secrets, simulator data, databases and anchors are excluded from publication. Production use needs staff identity management, a hosting decision and a privacy assessment.

The historical 200-request model-outage drill returned 200 P1 handovers at p95 2.46 seconds. Full model-backed investigation at concurrency 200 remains unmeasured. [Security and failures](docs/security.md)

## AI harness, audit and governance

Structured model output is validated. Policy and stages gate actions. Reservations prevent duplicate execution. Uncertain outcomes require reconciliation. Prompt, model and policy versions appear in the audit.

The historical checkpoint contained 3,235 records. The current 3,267-record private audit passed independent chain and authenticated endpoint checks on 11 December.

![Redacted audit viewer](docs/screenshots/09-audit.png)

[Audit explanation](docs/audit-example.md) · [Promotion and demotion report](docs/governance-report.md)

## Assumptions and limitations

The fictional simulator owns financial outcomes and human decisions. Live protection, operational approval, closure-time savings, label-based fairness and hidden assessment remain unverified. The video lacks the guide's required protection, approval and explicit attacker-refusal outcomes. [Known limitations](docs/known-limitations.md)

## Improvement plan

1. Fraud operations and engineering should label matched pending-payment outcomes before promotion. Allow 2–3 staff days for the initial sample and review its labour cost.
2. Product and engineering should provide a verified transaction picker and test incorrect selections across languages. Estimate one sprint and retain fresh-state checks.
3. Operations should compare night triage staffing with queue delays over one week, budgeting against RM12 per handled case and the 67 night referrals.
4. Risk and compliance should review genuine agreement, critical disagreements and outcomes before granting authority. Evidence collection and legal review determine deployment cost.

## AI assistance

ChatGPT and Codex assisted with implementation, documentation, evaluations, redacted recording and this audit. The student must explain the code, policy and evidence during the viva.

## Licence and supporting documentation

MIT, copyright 2026 ELI EDWIN. [Licence](LICENSE)

- [Run instructions](docs/user-guide.md)
- [Policy decisions O1–O11 and CR-001](docs/policy-decisions.md)
- [Traceability](docs/requirements-checklist.md)
- [Verification log](docs/verification-log.md)
- [Compliance and blockers](docs/submission-readiness.md)
- [Release status](docs/release-notes-v1.0.2.md)
- [SHA-256 manifest](MANIFEST.json)
- [Hand-in file](eli_edwin_capstone4.txt)
