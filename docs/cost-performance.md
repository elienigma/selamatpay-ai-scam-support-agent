# Cost and performance

## Inputs and sources

The 10 December practice exports report 279,968 input tokens and 15,556 output tokens across 120 cases. Totals were reaggregated on 11 December. Pricing uses dashboard scenario rates recorded on 10 December, RM1 per million input and RM4 per million output tokens. Supplied URS A9 assigns RM12 per staff case. Provider invoice rates remain unavailable.

| Calculation | Result |
| --- | ---: |
| Input cost | RM0.279968 |
| Output cost | RM0.062224 |
| Combined scenario cost | RM0.342192 |
| Model cost per case | RM0.0028516 |
| Model cost for 20,000 cases | RM57.032 |
| Staff cost for 120 referrals | RM1,440 |
| Staff cost for 20,000 cases at 100% referral | RM240,000 |

Cost equals (input tokens × input rate + output tokens × output rate) / 1,000,000. Divide by case count, then multiply by monthly volume. Infrastructure, tax, retries, provider differences and scam losses require additional evidence. Reducing duplicate retrieval and unnecessary calls can reduce usage.

## Timing method

Triage runs from simulated case start to handover creation. Queue delay runs from handover creation to staff answer. These simulated minutes differ from HTTP latency.

| Step | Before, minutes | Practice1 after | Practice2 after |
| --- | --- | ---: | ---: |
| First human response | 25 day / 180 night, A9 | Compare queue below | Compare queue below |
| Automated triage | No automated baseline | 1.58 | 1.70 |
| Subsequent queue | Included in baseline response interval | 67.32 | 80.80 |
| Review, approval and closure | Unmeasured | Unmeasured | Unmeasured |
| Full duration and percentage saved | Unavailable | Unavailable | Unavailable |

The assignment requires first-message-to-protection-or-closure timing. Current evidence covers earlier intervals. A complete measured saving cannot be calculated. Queue delay remained material with every case referred.

Historical latency and load results are in [evaluation.md](evaluation.md). Full model-backed concurrency 200 and provider billing remain unmeasured.
