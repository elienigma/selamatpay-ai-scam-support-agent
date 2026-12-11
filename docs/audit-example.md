# Recorded audit explanation

This reduced transcription uses safe fields from the private audit for pseudonymous practice case C01550. Raw payloads, hashes, timestamps, transaction identifiers and personal details are omitted. The full private chain remains authoritative.

| Action | Rule | Stage | Confidence | Outcome |
| --- | --- | --- | ---: | --- |
| policy_decision_A-03 | A-03 | shadow | 0.8 | VERIFY |
| identity_verified | None | shadow | 0.8 | COMPLETED |
| policy_decision_A-03 | H-07 | shadow | 0.8 | HANDOVER |
| policy_decision_A-03 | H-07 | shadow | 0.8 | HANDOVER |
| transaction_confirmation | H-07 | shadow | 0.8 | REQUESTED |
| transaction_confirmation | H-07 | shadow | 0.8 | CONFIRMED |
| policy_decision_A-03 | H-07 | shadow | 0.8 | PROPOSE |
| handover | H-07 | shadow | 0.8 | REQUESTED |

## Reconstructing three decisions

1. identity_verified with COMPLETED records that the case-scoped identity gate passed. Verification answers remain private.
2. transaction_confirmation progresses from REQUESTED to CONFIRMED. Private confirmation-investigation records support stable-read identification. Confirmation grants no financial authority.
3. handover records H-07, confidence 0.8, shadow and REQUESTED. A preceding PROPOSE outcome supplies no approval or successful execution result.

The source rows name policy 1.0, model gpt-4.1-mini and prompt 1.4. The current complete 3,267-record audit passed independent chain and authenticated endpoint checks on 11 December.

During the viva an assessor may select different actions. The student must reconstruct them from the private audit and explain policy and evidence. The hidden assessment remains unrun.
