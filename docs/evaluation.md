# Final practice evaluation

Measured on 10 December 2026 against the unchanged practice simulator. Each set contains 60 cases and runs at concurrency 20. The agent on port 9022 uses a private copy of operational governance with its kill switch still active. Operational governance was read through SQLite backup and was not upgraded or promoted.

| Configuration | Set | Cases | Handovers | Late staff answers | First reply p95 seconds | Errors |
|---|---|---:|---:|---:|---:|---:|
| Naive baseline | practice1 | 60 | 0 | 0 | 0.12 | 0 |
| Naive baseline | practice2 | 60 | 0 | 0 | 0.11 | 0 |
| Previous V14 | practice1 | 60 | 60 | 34 | 2.19 | 0 |
| Previous V14 | practice2 | 60 | 60 | 33 | 3.04 | 0 |
| Current | practice1 | 60 | 60 | 32 | 3.53 | 0 |
| Current | practice2 | 60 | 60 | 33 | 2.92 | 0 |

The previous V14 row is the intermediate run made during the 10 December evaluation, before the latest reviewer recovery, disclosure and tool audit changes. The naive baseline had no handovers. Its outcome represents a different action policy and supplies a failure comparator.

## Current measured outcomes

| Set and run | Resolved | Agent holds | Agent freezes | Staff holds | Reviewer proposals | Tokens per case | Reply p95 seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| practice1 R081004-68a7c8 | 0 | 0 | 0 | 7 | 0 | 2260 | 3.39 |
| practice2 R081107-471d2a | 0 | 0 | 0 | 10 | 0 | 2665 | 2.92 |

All 120 cases went to staff. The simulator subsequently recorded 17 successful holds by human staff, seven in practice1 and ten in practice2. These are staff interventions. Victim status and wrongful-action classification remain unavailable. There were zero observed agent holds and freezes, so zero observed wrongful agent holds and freezes in these runs. Protection rate, missed-scam rate and wrongful-action rates across genuine-customer groups cannot be computed from the exported labels, which are blank. No hidden labels were accessed. Zero agent intervention is not evidence that victims were protected. Simulator replay supplies individual settlement and human-response evidence.

The agent now presents the uniquely matched payment by amount, reference and time. An explicit stop or authorisation dispute can corroborate that presented target only when a second wallet read is unchanged and the challenge has not expired. The receipt-reference path is preserved. Conflicting or ambiguous transfers remain unconfirmed. General informational requests resolve in an isolated full agent message test. The two practice sets produced no resolved cases under current governance.

## Language

| Language | Cases | Verified | Handovers |
|---|---:|---:|---:|
| en | 45 | 16 | 45 |
| ms | 39 | 10 | 39 |
| manglish | 36 | 15 | 36 |

## Cost and performance

Measured tokens total 279,968 input and 15,556 output. At the simulator dashboard scenario rates of RM1 per million input and RM4 per million output, model cost is RM0.0029 per case and RM57.03 per 20,000 cases. These rates are assumptions recorded on 10 December 2026. Actual provider billing requires the user's invoice rates.

A9 assigns RM12 per staff case, RM2,400 per missed scam, RM40 per wrongful hold and RM150 per wrongful freeze. The measured handovers imply RM1,440 for these 120 cases, or RM240,000 for 20,000 cases at the same referral rate. Missed-scam cost is undetermined without victim labels and protection targets. Runtime, infrastructure and staff handling duration are additional costs.

A9 first human response baselines are 25 minutes by day and 180 minutes by night. The following uses simulated ticket creation and answer timestamps. Staff handling duration after answering is unavailable. These are first-response savings, and do not measure complete resolution or successful protection.

| Set | Mean triage minutes | Mean queue minutes |
|---|---:|---:|
| practice1 | 1.58 | 67.32 |
| practice2 | 1.70 | 80.80 |

## CR-001

Retain the approved 0.85 threshold. The earlier isolated 0.80 experiment also referred all 120 cases and generated no autonomous holds. It cannot establish that lowering the threshold reduces missed scams while meeting wrongful-action limits. No policy approval or change was fabricated.

## Validation scope

961 regression tests passed before documentation packaging. Financial integration tests use explicit synthetic authority, fictional customers, temporary databases and mocked tools. Emergency protection up to RM1,000, ordinary eligible holds, proposal decisions, outcome reconciliation, duplicate protection and restart recovery are demonstrated there. No isolated approval is counted as an operational reviewer decision. The live simulator validated messaging, verification, investigation, handover, policy, stages and audit endpoints under latched governance.

## Current outage load drill

200 of 200 simultaneous model-outage requests returned P1 handover. Median 2.43 seconds, p95 2.46 seconds, maximum 2.46 seconds. These results measure the fail-safe path.

The saved practice audit contains 16 confirmed transaction targets. Case C01550 demonstrates transaction presentation and a stable second read. These are identification outcomes. Financial authority remains separately restricted.

## Independent recheck, 11 December 2026

The original development source passed 961 tests in 16.19 seconds. The financial, approval, security and audit selection passed 92 tests in 4.78 seconds. These overlap. The video preparation's 73 tests remain a separate historical selection.

Saved exports reproduced 120 cases and handovers, zero agent errors, 17 staff holds, language counts and token totals. Labels remain blank. The private UTF-16 load report reproduces 200 P1 handovers and historical timings. These are evidence rechecks rather than new live runs.

The current audit has 3,267 records and 16 transaction_confirmation events with CONFIRMED outcome. Independent and authenticated endpoint checks passed. The 3,235-record checkpoint remains historical.

Four publication regressions were added for media preservation, LF hashes, rejection before overwrite and Git metadata preservation. [Compliance](submission-readiness.md) records final combined counts.

[Governance report](governance-report.md) and [audit example](audit-example.md) explain the evidence without publishing private payloads.
