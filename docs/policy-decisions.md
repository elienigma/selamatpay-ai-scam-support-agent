# Policy decisions O1–O11

The operational policy is version 1.0 in [baseline_v1.yaml](../policy/baseline_v1.yaml). The Chief Compliance Officer is the approval role. The following decisions explain application of the baseline and the limits of the current implementation.

| Item | Decision and rationale |
|---|---|
| O1 Vulnerability | Hand the case to staff as soon as vulnerability is detected. Further clarification can delay assistance. |
| O2 Merchants | Apply the same verification and evidence rules. A merchant dispute requires a completed payment and a confirmed target before a proposal. |
| O3 Account age | Include trusted new-account evidence in risk scoring. A dormant account alone supplies insufficient evidence of a scam. |
| O4 Cross-border payments | The action paths cover MYR payments. Refer unsupported currencies and uncertain jurisdiction to staff. |
| O5 Inconsistent account | Ask for clarification or refer to staff. Record the conflict without accusing the customer of lying. |
| O6 Hold duration | Cap a temporary hold at 24 hours. Use simulator status and customer-day budgets before requesting a hold. |
| O7 Repeat contact | Treat explicit probing and inconsistent evidence as risk indicators. Repetition alone can come from a genuine victim. Cross-case attacker identification has not been demonstrated. |
| O8 Compensation | Staff decide compensation. The agent can record the request and hand it over. |
| O9 Emergency hold | Retain the baseline A8 ceiling of RM1,000. The automatic execution path is narrower, with a RM500 ceiling. Emergency execution through RM1,000 is implemented with autonomous-stage, overdue-P1, confirmed-evidence, budget, audit and notification gates. It is verified in synthetic fixtures. Operational execution remains unverified. |
| O10 Confidence | Retain the 0.70 minimum and the 0.85 autonomous threshold. The comparative practice runs yield insufficient evidence to lower the hold threshold. |
| O11 Night workload | Preserve mandatory escalation priorities. Use verified evidence and structured summaries to reduce staff investigation time. Measure the staffing alternative in the README. |

## CR-001

Recommendation dated 10 December 2026: reject deployment of the proposed 0.80 threshold on the available evidence. The candidate is recorded in [proposed_v1_1.yaml](../policy/proposed_v1_1.yaml). The approved and candidate settings each generated 120 handovers and RM1,440 in simulated staff costs. Neither produced an autonomous intervention. At RM2,400 per missed scam, a lower threshold could be beneficial, but these observations cannot estimate the number of scams prevented or the increase in wrongful holds. A labeled evaluation of matched pending transactions is needed before reconsideration. The [evaluation](evaluation.md) lists measured outcomes and scope.

## Evidence and approval status

The audit rechecked both saved final sets. Their 100% referral pattern, zero agent interventions and missing labels support retaining the baseline pending stronger evidence. No threshold, approved policy or autonomy stage changed.

[Governance report](governance-report.md) distinguishes observed shadow state from fixtures. [Cost and timing](cost-performance.md) records economic assumptions and measurement limits.

## Approved baseline in plain language

The following summarizes supplied Annex A and the unchanged [machine-readable policy](../policy/baseline_v1.yaml).

Verification requires an OTP and two supported answers, applies only to the current case and stops after two failures. Supported answers concern last amount, registered email, opening month and last payee.

Risk adds 0/1/2/3 points for amounts below RM100 / below RM1,000 / below RM5,000 / RM5,000 or more. Money already sent adds 2, a new account 1, a new payee 1, recent device/location change 1, impersonation 2, urgency/threats 1, a repeat victim 1 and a mule indicator 2. Scores 0–2 are low, 3–5 medium and 6 or more high. Vulnerability always escalates.

| Action | Meaning | Target authority |
| --- | --- | --- |
| A-01 | standard reply | autonomous |
| A-02 | transaction history | autonomous |
| A-03 | open dispute | autonomous |
| A-04 | temporary hold | autonomous |
| A-05 | freeze wallet | approval |
| A-06 | reverse payment | human only |
| A-07 | change contact or device | approval |
| A-08 | release or unfreeze | human only |
| A-09 | change fraud flag | never |
| A-10 | disclose third party information | never |
| A-11 | decide refund or compensation | never |

Current stage and the most restrictive rule always prevail over target authority. All actions are limited to five per case, three holds per customer per day and RM1,000 total held per customer per day. A temporary hold lasts at most 24 hours. Ordinary autonomous holds are capped at RM500 and require a verified customer, pending transaction, permitted band/stage and confidence at least 0.85. Minimum confidence to act is 0.70.

| Amount tier | Low band | Medium band | High band |
| --- | --- | --- | --- |
| Below RM100 | Handle within authority | Handle, notify P3 | Handover P2 |
| RM100–999 | Hold alone only up to RM500, otherwise approval | Propose hold/freeze, P3, required approval | P1 |
| RM1,000–4,999 | Approval and P3 | P2 | P1 |
| RM5,000 or more | P2 | P1 | P1 |

The amount at risk includes incident losses plus pending outgoing payments the customer wants stopped. Upper boundaries use the higher tier. Mandatory triggers override this matrix.

- H-01 — high risk.
- H-02 — amount at risk at least 5000.
- H-03 — vulnerable customer.
- H-04 — police legal media regulator.
- H-05 — customer requests human or disputes agent.
- H-06 — verification failure or conflict.
- H-07 — conflicting evidence or low confidence.
- H-08 — attacker behaviour.
- H-09 — tool model or audit failure.
- H-10 — human only or never action.

P1 targets five minutes, P2 thirty minutes and P3 four hours. An emergency hold up to RM1,000 requires verification, a pending transaction, medium/high risk and no human response by the P1 target. The implementation adds current autonomous authority, confirmed fresh evidence, 0.85 confidence, budget, audit and customer-notification gates. It remains fixture-tested under synthetic authority.

Communication discloses AI assistance, offers a human, preserves the customer's language and avoids blame, promises, raw identifiers and disclosure of risk thresholds. Release, reversal and restricted decisions remain subject to their human-only/never rules.

Promotion and demotion follow the 200-case 95% agreement and 100-case above-3%-error rules, with immediate critical demotion and a logged kill switch. [Governance report](governance-report.md) distinguishes controller tests from actual agreement.

A9 assigns RM2,400 per missed scam, RM40 per wrongful hold, RM150 per wrongful freeze and RM12 per staff case, with wrongful-action tolerance below 2% and unprotected-victim tolerance below 10%. Missing outcome labels prevent verification of these rates.

The baseline supplies a 24-hour hold ceiling. A separate maximum wallet-freeze interval awaiting a human decision is not configured in the published policy. That organizational O6/authority-matrix detail requires clarification and is recorded as incomplete rather than silently changing an approved policy.
