# Architecture

The simulator owns wallets, settlement clocks, staff decisions and expiring holds. The Python agent owns verification flow, classification, evidence matching, policy decisions, stages, reservations and its audit trail. Operational and isolated evaluation state use separate files.

```mermaid
flowchart TD
  Browser[Local simulator screens] --> Simulator[Wallet and staff simulator]
  Simulator --> HTTP[Authenticated message endpoint]
  HTTP --> Session[Case session and injection inspection]
  Session --> Identity[OTP and two verification answers]
  Session --> Classifier[Sanitized intent classification]
  Identity --> Evidence[Case scoped wallet evidence]
  Classifier --> Policy[Deterministic policy engine]
  Evidence --> Policy
  Policy --> Information[Informational reply]
  Policy --> Handover[Mandatory staff escalation]
  Policy --> Stage[Live stage and kill switch]
  Stage --> Shadow[Audit recommendation]
  Stage --> Review[Proposal reservation and ticket tracking]
  Stage --> Execute[Autonomous action reservation]
  Stage --> Emergency[P1 wait and fresh pending evidence]
  Review --> Simulator
  Execute --> Simulator
  Emergency --> Simulator
  Review --> DB[(SQLite proposals and governance)]
  Execute --> DB
  Emergency --> DB
  HTTP --> Audit[(Private hash chained audit)]
```

A unique reservation is committed before a financial network call. Reservations survive restart and include uncertain responses. Hold budgets aggregate all reserved A-04 amounts for the pseudonymous customer and simulated date. Rejections retain their reservations conservatively. SQLite write transactions serialize budget allocation and stage changes.

Each stage transition increments the evidence epoch. Promotion examines the latest 200 reviews in the current epoch. Demotion examines the latest 100 in that epoch. A critical disagreement demotes immediately. Legacy rows without stage provenance migrate to epoch -1 and cannot justify promotion. Governance changes have separate persistent governance_events records.

A pending proposal is reconciled on subsequent verified case messages. Restart recovery uses the persisted case and ticket identifiers and a newly verified case session. Case tokens stay in memory. The agent never executes an action merely because a proposal was approved. It records execution only when the returned action result explicitly reports success.

Emergency holds require a verified, confirmed MYR pending transaction, medium or high risk, confidence at least 0.85, live autonomous authority, an overdue pending P1 ticket, persistent budget availability and a successful audit write before the call. Fresh wallet evidence must still equal the confirmed transaction. The simulator receives a maximum 24 hour hold and owns expiry and staff release. Unavailable or unrecognised ticket evidence fails closed.

Transaction confirmation can bind an explicit stop/dispute reply to the uniquely presented transaction. The second wallet read must match its case, identifier, amount, status, currency, payee and timestamp within the challenge lifetime. Merely recognizing a payment or expressing urgency does not confirm a disputed target.

## Users and implementation boundary

Customers use simulator chat. Support staff receive handovers and approval requests. Fraud analysts and managers inspect decisions. Compliance and audit require read-only evidence. The local operator holds private keys and must follow separate operational approvals.

AI classifies sanitized features. Code validates outputs, computes risk, enforces policy and reserves actions. Staff own restricted decisions and releases. [Governance report](governance-report.md) and [audit example](audit-example.md) explain these boundaries.

The architecture image and completed media are public. Raw verification answers, wallet payloads and runtime logs remain private.
