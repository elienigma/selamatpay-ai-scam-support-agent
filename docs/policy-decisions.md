# Policy decisions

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
