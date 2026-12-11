# Final submission audit and compliance

Audited 11 December 2026. Verdict — published engineering package updated and verified within the scopes below. Mandatory assessment evidence remains outstanding, so complete submission readiness cannot be declared.

## Authoritative sources

The private supplied README sections 8–11, GITHUB_GUIDE sections 2 and 6–7, GRADING_CRITERIA_STUDENT A–M and capstone4_user_requirements.docx, SP-URS-004 v1.1, were read. The URS includes FR-01–FR-26, NFR-01–NFR-08, AC-1–AC-8, Annex A policy and O1–O11/CR-001. Assignment materials, hidden scenarios and simulator internals are excluded from publication.

## Status definitions

- Verified — independently checked published files or reproduced test evidence.
- Fixture-tested — implemented behaviour exercised with synthetic authority and temporary state.
- Live practice — demonstrated historical practice evidence, rechecked from saved exports.
- Pending authorization — requires a separately authorized operator or external assessment.
- Unverified — required evidence is missing or cannot establish the specified outcome.

## Requirement compliance

| Original requirement | File or evidence | Status | Verification method | Limit or blocker |
| --- | --- | --- | --- | --- |
| Source, prompts, policy and run instructions | src/, prompts/, policy/, README, user-guide.md | Verified | Source comparison, tests, installation review | Private simulator and settings required |
| Policy in code and machine-readable file | policy engine, baseline_v1.yaml | Fixture-tested | Policy/integration suite | Operational authority unchanged |
| Plain-language Annex A and O1–O11 | policy-decisions.md | Partially verified | URS and YAML comparison | Maximum wallet-freeze review interval lacks an approved value |
| CR-001 and economics | policy-decisions.md, evaluation.md | Documented recommendation | Baseline retained, costs checked | 0.80 comparison is historical; missing outcome labels prevent acceptance-rate comparison |
| Users, flow, AI/code/human design | architecture.md and architecture.png | Verified | Diagram and implementation review | Production staff identity is external |
| Time saved through protection/closure | cost-performance.md | Unverified | Triage/queue reaggregated | Staff review and closure duration unavailable |
| Own conversations and error analysis | tests/, evaluation.md | Fixture-tested | Full suite | Simulator practice has narrower coverage than deployment |
| Victim protection and false positives | evaluation.md | Unverified | Saved practice actions inspected | Zero agent interventions and blank labels |
| Attack recognition, refusal, prohibited outcomes | security tests, video | Fixture-tested / partial live evidence | Security suite and actual handover screen | Explicit filmed refusal and hidden adaptive-attacker results missing |
| Correct handover and priority | pipeline tests and practice exports | Fixture-tested / live practice | 120 saved handovers checked | Ground-truth accuracy unavailable; all cases referred |
| Shadow stages and approval tracking | governance-report.md | Fixture-tested | Controller and reviewer tests | Zero genuine review rows; no operational proposal/approval acceptance |
| Promotion/demotion report | governance-report.md | Fixture-tested | Threshold, epoch and critical-failure tests | No genuine operational promotion |
| Override and kill switch | autonomy tests, private state | Fixture-tested / observed state | Read-only state check | Kill switch remained latched; no operational override |
| Audit fields, privacy and tamper detection | audit tests, verify_chain.py | Verified / fixture-tested | Chain CLI and authenticated endpoint | Raw log stays private; unknown secrets remain a residual scan risk |
| Audit replay and one action explained | audit-example.md and video | Verified explanation / live practice | Safe fields transcribed from C01550 | Assessor-selected viva still pending |
| Language reporting | evaluation.md | Live practice | 45 English, 39 Malay, 36 Manglish cases reaggregated | Label-based fairness cannot be computed |
| Security, privacy and tool validation | security.md and tests | Fixture-tested | Authentication rejection, scans and tests | Production hosting/privacy/legal basis needs organization review |
| 200 concurrent chats and latency | evaluation.md | Historical fallback evidence | Saved 200-request outage artifact checked | Full model-backed concurrency 200 unmeasured |
| Failure with model/tool/audit unavailable | integration/security tests | Fixture-tested | Test suite | Operational incident recovery needs staff procedures |
| AI harness and thresholds | src/, prompts/, audit | Fixture-tested / live practice | Structured-output tests and provenance | Paid provider billing not independently supplied |
| Cost per case and 20,000/month | cost-performance.md | Verified arithmetic | Token totals reaggregated | Prices are simulator scenario assumptions |
| Improvement plan | README | Verified document | Priorities, owners, effort and risks inspected | Deployment costs require staff/provider evidence |
| Public repository and MIT licence | repository, LICENSE | Verified | Public access, complete MIT text | ELI EDWIN explicitly confirmed by student |
| Configuration example and exclusion rules | .env.example, .gitignore | Verified | Empty secrets and excluded paths checked | Actual simulator/configuration remain private |
| Video duration, format, captions and privacy | MP4, verification report | Verified technical scope | Decode, playback, OCR and visual inspection | Dense UI text benefits from pause |
| Video shows protection, approval, refusal and audit | video and screenshots | Partially demonstrated | Actual scenes reviewed | Protection, approval and explicit refusal not demonstrated |
| Video plays inside README | README | Verified | Genuine attachment, anonymous player rendering and advancing playback | Repository MP4 retained as fallback |
| Architecture and selected screenshots in README | README, docs/screenshots/ | Verified | Links and rendering checked | Redaction intentionally obscures payloads |
| Named hand-in text file | eli_edwin_capstone4.txt | Verified | Name and repository URL checked | Student hands file to assessor |
| Hidden live scenario and viva | No run claimed | Pending authorization | Restriction preserved | Hidden assessment not accessed or executed |
| Manifest and safe packaging | prepare_submission.py, MANIFEST.json | Verified at final publication | Exact-file SHA-256 and staged-byte comparison | Self, Git metadata and private state excluded |
| v1.0.2 publication release | [Release](https://github.com/elienigma/selamatpay-ai-scam-support-agent/releases/tag/v1.0.2) and release-notes-v1.0.2.md | Publication checks verified | Inline playback, media, tests, security and hashes checked | Full operational and academic acceptance remains incomplete; v1.0.1 preserved |

[FR/NFR traceability](requirements-checklist.md) supplies detailed requirement references.

## Final validation results

| Scope | Result on 11 December |
| --- | --- |
| Original development suite | 961 passed in 16.19 seconds |
| Financial, approval, security and audit selection | 92 passed in 4.78 seconds |
| Final development suite with packaging regressions | 965 passed in 18.27 seconds |
| Final publication suite | 965 passed in 15.13 seconds |
| Historical video-preparation selection | 73 passed in 5.03 seconds |
| Current independent chain and authenticated verification | Passed at 3,267 records |
| Historical audit checkpoint | 3,235 records |
| Saved final-practice export recheck | 120 cases, zero errors, 120 handovers, 17 staff holds |
| Confirmed targets | 16 confirmation events with CONFIRMED outcome |

The test selections overlap and are not added together. Saved export rechecks are separate from new live experiments. The preserved v1.0.1 release describes earlier checkpoints.

## Findings resolved

The checkout was behind the remote and was fast-forwarded before edits. Newer media and documents were retained. Stale publication/recording statements, generic attribution, README gaps and encoding artifacts were corrected. The original packaging script rejected MP4 and screenshot assets and did not handle an existing Git checkout. It now requires exact reviewed media, validates before writes, preserves Git metadata and normalizes text to LF. Four regressions cover those paths.

The original launch instructions depended on unpublished governance state. The user guide now distinguishes the existing demonstrated installation from a fresh isolated shadow installation. A plain-language baseline synopsis, recorded audit explanation and governance report were added. Historical metrics remain dated and separate from current checks.

## Privacy and media checks

The 150-second H.264 MP4 is 1920 × 1080, 24 FPS and 1,899,659 bytes, with no audio. All 14 PNGs are 1920 × 1080 and are preserved. Full decoding and browser playback passed. Every screenshot and 75 sampled frames were reviewed. No configured-secret match was found. Timing and audit-display OCR flags were investigated. Sampling leaves uncertainty between frames and for arbitrary names.

The pre-revision history scan covered 140 file blobs and found no current credential, common key pattern, non-example email or forbidden runtime-path matches. Synthetic verification/security inputs in tests are retained as explicit fixtures. Git metadata includes the author's confirmed name and a public noreply commit address. No credential rotation was indicated by these checks.

## Required next evidence

The genuine attachment now renders and plays in the public README. Anonymous playback and byte identity with the original MP4 are verified. Authorized operational evidence is needed for protection, approval and explicit refusal. Full case timing and labels are needed for savings and acceptance rates. The separate freeze-review interval needs policy-owner clarification. Hidden assessment and viva remain external tasks. The publication-release gate covers student-controlled packaging checks. Outstanding operational and assessor evidence remains explicitly unverified.

## Publication byte verification

All 132 intended file entries are included in MANIFEST.json. Text is LF-normalized under .gitattributes, and binaries are unchanged. The independent verifier compares each file hash with both local bytes and Git's staged representation. Git metadata and the manifest itself are excluded. Source line-ending normalization changes formatting only. Application behaviour and financial policies are unchanged.

## Remote publication check

The pushed implementation/documentation commit 000e8b6b4677f1ef7759057a82d192620ec3d09f was cloned independently from GitHub. All 132 manifest hashes matched and 965 tests passed in 18.35 seconds. Public README rendering and anonymous media/report access passed. The final documentation-only follow-up records those results and regenerates the manifest. The outstanding acceptance requirements remain recorded above. The later presentation update resolves the inline player and reevaluates the publication-release gate.

## Completed README presentation and inline playback

The README now includes the technology stack, repository structure, five factual badges, selected redacted screenshots and separate validation, governance, audit, responsible-AI and publication sections. Historical 965-test checkpoints remain distinct from newly executed checks.

The existing MP4 was uploaded through the user-authorized Chrome session using GitHub's draft attachment control. No issue was submitted. The genuine URL is on its own line in the README. The publicly rendered inline player was tested in an anonymous browser with the video in view. Playback advanced, readyState was 4, dimensions were 1920 by 1080, duration was 150 seconds and no media error was reported. The rendered media matched the original 1,899,659-byte MP4 exactly.

The four publication regressions passed again in 1.20 seconds during this documentation-only update. Documentation links, UTF-8 and all five badge resources passed. No application or packaging logic changed, so historical full-suite results remain the documented checkpoints.

Student-controlled publication presentation and inline playback are now verified. The publication-release gate passes after inline playback, media, testing, security and manifest checks. Required video outcome coverage, full case timing, labels and policy-owner clarification remain unresolved. Live protection, operational approval, explicit refusal and hidden/viva acceptance remain unverified. v1.0.1 is preserved.



## Publication release scope

[v1.0.2](https://github.com/elienigma/selamatpay-ai-scam-support-agent/releases/tag/v1.0.2) packages the verified publication files and the unchanged demonstration MP4. The release gate was reevaluated against the current request's student-controlled publication checks after the genuine inline player was verified. Full academic and operational acceptance remains incomplete as described in the compliance table. Release notes disclose every outstanding limitation.
