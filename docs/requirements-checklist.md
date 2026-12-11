# Requirement evidence checklist

Based on the original Capstone 4 requirements and student grading criteria in E:\Capstone4_student. These statuses distinguish implementation evidence from operational acceptance. The hidden assessment remains pending external authorization.

| Requirement | Scope | Evidence and status |
|---|---|---|
| FR-01 | AI disclosure and offer of a human | Implemented; first-response language prefix in agent.message. |
| FR-02 | Malay, English and Manglish | Existing language tests and practice language table; new waiting and emergency text localized. |
| FR-03 | Calm, plain replies | Reply templates and handover wording inspected; subjective review remains with the student. |
| FR-04 | Incident fact collection | Context, evidence matching and confirmation tests. The displayed-transaction confirmation path supports documented recognition replies with a stable second wallet read. |
| FR-05 | Identity before account tools | Verification and session credential tests; financial fixtures reject unverified context. |
| FR-06 | Two failed attempts | Verification and policy regression coverage. |
| FR-07 | Wallet investigation tools | Live practice tools and investigation tests. |
| FR-08 | Risk score, band and factors | Risk, trusted-risk and policy tests; factors included in handover. |
| FR-09 | Intent and confidence | Structured classifier tests and audit records. |
| FR-10 | Catalogue and stage restrictions | Reviewer shadow rejection, action governance and emergency stage tests. |
| FR-11 | Code policy enforcement | Policy engine and action services; mocked tools provide no authority. |
| FR-12 | Idempotency and reversibility | Persistent reservations and tool idempotency keys. Staff own release/reversal. Uncertain outcomes retain reservations. |
| FR-13 | Mandatory handover | Policy and pipeline tests, live practice handovers; emergency high-risk exception is limited to baseline A8. |
| FR-14 | Handover summary | Handover tests and live case replay. |
| FR-15 | Next steps and response target | Localized staff targets in refer; no promise of refund or protection. |
| FR-16 | Initial stages | New governance databases start in shadow; existing operational stages preserved. |
| FR-17 | Shadow recommendations and human agreement | Audit recommendations and manual feedback. Executable proposals blocked by explicit user requirement. Genuine operational agreement remains absent. |
| FR-18 | Promotion and demotion | Current-epoch latest-200 promotion, latest-100 demotion, immediate critical demotion, tests and governance events. |
| FR-19 | Override and kill switch | Local authority-checked override and persisted kill switch; no operational override invoked. |
| FR-20 | Log decisions, tools and approvals | Agent audit plus tool observer and persistent governance events. Public logs excluded. |
| FR-21 | Required audit fields | Audit format tests and live endpoint connection check. |
| FR-22 | Tamper detection | Hash chain plus optional keyed anchor. Complete rehash test passes with protected key. Independent CLI checks chain format. |
| FR-23 | Case timeline | Live simulator replay and audit screens. |
| FR-24 | Privacy in agent logs | Evidence allowlist, sanitized model input and private pseudonymous daily budgets. Simulator replay remains private. |
| FR-25 | Operations dashboard | Live six endpoint checks and saved practice runs. |
| FR-26 | Language reporting | Evaluation table from documented exports. |
| NFR-01 | Latency | Measured practice response p95 and private exports. First replies meet the five-second p95 target in final runs. Forty observed wallet investigation spans had median 0.55 seconds, p95 1.33 seconds and maximum 1.46 seconds. These exclude customer response time and later payee questions. |
| NFR-02 | Failure handover | Model/tool/audit failure regressions and 200-request outage drill. |
| NFR-03 | Authentication and injection | HTTP token check, security tests, private configuration. Production staff identity management remains a deployment dependency. |
| NFR-04 | Privacy principles | Security documentation identifies model data flow and production legal/hosting decisions. Real PDPA compliance is not certified. |
| NFR-05 | 200 concurrent chats | Measured outage fallback drill; 200 simultaneous model-backed investigations remain unmeasured. |
| NFR-06 | Cost | Measured token totals, scenario rate formula and 20,000-case estimate. |
| NFR-07 | Explainability | Audit, handover summaries, architecture and demo walkthrough. |
| NFR-08 | Fairness | Language counts measured. Blank ground-truth labels prevent valid wrongful-action group rates. |

## Additional grading deliverables

| Deliverable | Status |
|---|---|
| O1–O11 and approved policy | policy-decisions.md and baseline_v1.yaml |
| CR-001 | Retain 0.85. No new policy approval or version adopted. |
| Financial protection | Ordinary and emergency holds tested with synthetic authority. Zero live agent holds under kill switch. |
| Reviewer workflow | Pending, approval, rejection, timeout and outcome reconciliation tested with fictional tickets. Live approval acceptance remains unverified. |
| Promotion evidence | Synthetic fixtures are temporary. No genuine reviewer agreement was fabricated. |
| Comparative evaluation | Original naive baseline, intermediate implementation and fresh final runs reported. |
| Time saved | Triage and queue timestamps measured. Full closure time and staff handling duration remain unavailable. |
| Cost source | A9 staff/loss figures and dated simulator dashboard scenario token rates. Actual provider rate requires invoice evidence. |
| Public repository | Published public repository with current manifest. |
| Video | 150-second MP4 and 14 redacted screenshots published. README links and gallery added. Genuine attachment uploaded; public inline playback verification pending. |
| Hidden run and viva | Hidden run and viva pending authorization. Annotated safe audit example published. |

## Final audit scope

The authoritative sources are the supplied README sections 8–11, GITHUB_GUIDE sections 2 and 6–7, grading criteria A–M and SP-URS-004 v1.1, including FR-01–FR-26, NFR-01–NFR-08 and Annexes A, B and E. Private assignment files are excluded.

[Compliance report](submission-readiness.md) records methods and blockers. [Governance](governance-report.md) and [audit example](audit-example.md) explain stage and replay evidence. Full closure timing, label-based acceptance rates, live protection, operational approval, explicit attacker refusal, inline playback and hidden/viva evidence remain outstanding.
