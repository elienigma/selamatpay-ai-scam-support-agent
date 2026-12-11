# Security and load verification

Incoming agent HTTP requests require X-Sim-Token. Outgoing wallet calls use a case-scoped token. Verification requires OTP and two supported answers. Failed verification, injection indicators, conflicting evidence, vulnerable customers, legal requests, human requests and unavailable controls retain their escalation paths.

The model receives sanitized incident features. OTP responses are processed by the verification parser, outside conversational classification. A remote model provider may process sanitized text outside Malaysia. Production use needs a documented lawful basis, provider agreement, retention policy and regional deployment decision. This fictional capstone does not establish PDPA compliance for a real deployment.

The agent audit keeps approved evidence fields and strips arbitrary strings. Tool request and outcome records contain tool names and statuses, excluding argument values, tokens and raw wallet payloads. The simulator replay itself contains fictional verification answers and should remain private. Governance and proposal databases are private local records.

Audit append verifies existing hashes, checks for external file changes and fsyncs writes. Export and independent verification check the full chain. When AUDIT_HMAC_KEY is configured, a private sidecar authenticates the current chain length and tail with HMAC. Tests detect complete rehashing with the sidecar present. Removing the required anchor fails closed. Store that key outside the log directory. An attacker who obtains the key can forge an anchor. Legacy nonempty logs without an anchor require a trusted offline migration before use with this feature. The independent verify_chain command verifies the specified hash-chain format. The agent audit endpoint additionally checks its keyed anchor.

Financial reservations remain consumed after an uncertain network outcome. The system never retries a proposal blindly because propose_action lacks a documented idempotency argument. Recovery reconciles known ticket IDs. A crash before saving a returned ticket ID leaves an uncertain reservation requiring staff reconciliation.

The final 200 concurrent request outage drill measured 200 P1 handovers, median 2.43 seconds and p95 2.46 seconds, with maximum 2.46 seconds. It exercises the fallback path. Practice runs measure model-backed conversations at concurrency 20. These measurements do not certify 200 simultaneous model-backed investigations.

Publication preparation uses evals.prepare_submission with a strict file allowlist and a private results/publication_ready output. It excludes .env, databases, data, results, raw audit logs, simulator images and local upgrade scripts. A pattern scan checks obvious API keys and private keys. Human review of the generated manifest remains necessary for secrets outside those patterns.

## Final publication review, 11 December 2026

The pre-revision history contained 140 file blobs. Comparisons against current simulator/model/audit credentials and common key patterns found no match. No raw databases, logs, anchors, private .env or simulator images were tracked. Verification literals and example emails in tests are synthetic.

All 14 screenshots and 75 video frames were reviewed. Sensitive payloads and identifiers are masked. No exposed configured credential was found. Sampling leaves residual uncertainty for arbitrary names and unknown historical secrets.

Publication requires exact reviewed media paths, PNG/MP4 signatures and the size limit. It normalizes text to LF, validates source before writing, preserves Git metadata and rejects unexpected files.

The previously unavailable upload session was authorized in Chrome. A genuine attachment has been uploaded, with public playback verification pending. [Compliance](submission-readiness.md) records unresolved attachment and assessment requirements.
