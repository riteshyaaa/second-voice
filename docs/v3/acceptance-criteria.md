# Acceptance criteria and release gates

**2026-12-13 | Phase 19A.** [Preparation evidence](phase19-results.md) documents methodology, separates observations from assumptions, states limitations and restricts readiness claims. Participant consent and privacy in practice, all original tasks, actual baseline comparisons and consented outcomes remain unevaluated. [19B blocked](phase19b-checklist.md). All original criteria and gates remain binding.

**2026-12-13 | Phase 17 hardening.** [Critical paths and measurement boundaries](phase17-coverage.md) are now explicit. The original >=90% target is unmet. [Criterion assessment](phase17-verification.md#hardening-assessment) separates narrow local passes from unmet and externally blocked outcomes. First provisional <1 s, short final <3 s, 50 active streaming sessions, 99.9% pilot availability and WCAG 2.2 AA remain unchanged. No Gate B or C verification.

**2026-12-13 | Phase 17 partial evidence.** [Local fixture load](phase17-results.md) reached four real active workflows with missed latency thresholds. [Coverage and fault tests](phase17-verification.md) leave critical coverage, operational recovery, WCAG 2.2 AA, empirical outcomes, 50 streams and 99.9% pilot availability open. All original criteria remain.

**Focused runtime verification | 2026-12-12.** Scoped Linux evidence covers one native slot, two overlapping real batch requests, queue rejection, stale stream suppression, cross-worker privacy and recovery. No deployed or physical-device latency acceptance, 50-session verification, AI effectiveness or production approval. Preserve every original criterion. [Runtime evidence](phase13-results.md).

**2026-12-12 | Phase 13 update.** Additional evidence applies only to the specific two-process synthetic checks. All original 13 and 14 requirements remain. Connected sockets and synthetic PCM do not establish the 50 concurrent streaming sessions, first partial under one second or short final under three seconds. [Evidence and reproduction](phase13-results.md).

2026-12-12 ? [Phase 14 local evidence](phase14-results.md) covers expiring sessions, CSRF, bounded processing, ownership and migration regression. Partial evidence only. Preserve every criterion below. Gate A stands. Gate B, Gate C, full 14, 12B and 13 remain outstanding.

## Phase 11 evidence · 2026-12-12

See the [engineering ledger](phase11-results.md#acceptance-ledger) and [scope decision](decisions/0018-phase11-offline.md). Previously initialized public writing, offline indication and local logout isolation passed in the tested browser. Online-only failure handling has partial evidence. Private configured content, authorized deletion, sync deduplication and conflicts, offline speech and physical-device evidence remain outstanding. No release or effectiveness gate changes.

**Phase 6 engineering observation, 2026-12-06:** Deterministic synthetic discrepancy and adversarial-output checks exercise the existing reconstruction/confirmation boundaries; [method and limits](phase6-semantic-evaluation.md). They do not satisfy the original Phase 6 meaning/entity preservation effectiveness criterion or Gate B. Phase 5C remains blocked; Gate C remains unverified. No original target below is waived.

**Hardening observation, 2026-12-06:** Mock/local tests cover provider response streaming caps, cooperative cancellation, stale proposal rejection and exact confirmed speech text. These are Phase 6A engineering observations only. Owner accepted [ADR 0011](decisions/0011-phase7-engineering-dependency-proposal.md) and [ADR 0013](decisions/0013-phase7-capacity-verification-proposal.md): Phase 7A is IN PROGRESS, distributed scale implementation is Phase 13, and the unchanged 50-session capacity target is verified in Phase 17 after those controls. All original Phase 6/7 effectiveness, latency, capacity, real-device and accessibility thresholds remain mandatory.

Criteria below are required evidence, not implementation status. Phase-specific details are in [master specification](master-prompt.md) and [phase plans](phases/). Check each against dated results in [status](implementation-status.md).

## Readiness gate and phase assignment (ADR 0003)

| Original requirement or measured target | Gate and implementation phase | Why this prerequisite sits there |
|---|---|---|
| No unconfirmed AI text in server or browser speech; no meaning change without review | **A**, Phase 0 regression; maintain in Phases 6, 9, 12, 17; recheck at **C** | A safe development baseline needs the existing hard stop; later speech and safety changes must preserve it. |
| Consent-separated active audio processing/storage; original audio/transcript preservation; current retention/revocation; critical cross-user isolation | **A**, Phase 0 correction; extend in Phases 2, 13–14; audit at **C** | Active privacy harm must be corrected before development; production storage/replica rules need later infrastructure. |
| Account export/deletion across rows, files, caches and applicable model artifacts; residual and backup limits | **A** for currently applicable active stores, Phase 0; complete operational replicas/models in Phases 13–15 and 18 at **C** | Existing user data needs safe deletion now; future stores must be covered when introduced. |
| Clearly labelled provider errors, mocks and research; no unsupported clinical/accuracy claim | **A** for truthful current UI and failure paths, Phase 0; **B** for effectiveness claims, Phases 3–6, 8, 17/19; **C** for release copy, Phase 20 | Development must not fabricate success; effectiveness requires target evidence and release claims must match it. |
| Reproducible dependencies, migration from fresh and supported schemas, baseline workflow | **A**, Phase 0; preserve in Phases 1, 17–18 | Architecture work needs a reproducible and migration-safe starting point. |
| Better ASR through personalization; reproducible AI evaluation and speaker-disjoint licensed data | **B**, Phases 3–5, 15, 17/19 | Requires target-speaker data and implemented comparison; archived typical speech is insufficient. |

Phase 4's owner-approved [4A/4B distinction](decisions/0007-phase4-asr-provider-routing-and-evidence.md) permits a real local provider, truthful capabilities, bounded consent-aware routing, transcript provenance and reproducible typical-speech engineering baseline under Gate A. It does not satisfy the original Phase 4 measured-routing, atypical-speech comparison, calibration or multilingual effectiveness checks. Those remain 4B/Gate B criteria with authorized target-speaker recordings and held-out evaluation; Gate C still requires public-release evidence.
| Meaning/entity preservation, separate English/Hindi/Hinglish evidence | **B**, Phases 6 and 8, evaluated in 17/19 | Requires independent semantic and language measures before claiming benefit. |
| First partial <1 s, short final <3 s, 50 concurrent streaming sessions | **C** for production performance claims; Phase 7 physical-device latency and Phase 17 capacity verification after Phase 13 distributed controls | Requires actual provider/device timing and representative deployed load evidence. Original thresholds and reliability conditions are unchanged. |
| Critical-module coverage >=90% | **C** release quality gate, Phases 17–18; phase-specific tests throughout | Counts alone are not coverage; the critical-module set must be defined and measured. |
| WCAG 2.2 AA, real keyboard/screen-reader/motor review and alternative pathways | **C**, Phases 10, 12, 17/19; basic accessible core route at **A** in Phase 0 | Comprehensive assistive-technology and user review depends on later accessibility work; basic communication must remain usable now. |
| Live-provider and physical microphone/speaker checks, cancellation and fallback | **C**, Phases 7, 9–10, 17–18 | Requires authorized credentials and real hardware; simulated browser evidence cannot prove audible output. |
| Pilot 99.9% availability objective, backup/recovery/rollback and expiry, production monitoring | **C**, Phases 13, 16, 18–19 | Requires operating environment and observed SLO window; the restricted historical backup policy remains pending. |
| No unacceptable unresolved security/privacy finding before public release | **C**, Phases 14, 17–18 and 20; immediate critical-defect stop at every phase including **A** | Local reachability triage permits bounded engineering; public exposure requires remediation and reassessment. |

Gate A authorizes Phase 1 engineering only when its own evidence passes. Gate B authorizes only claims supported by its measured evidence. Gate C authorizes public deployment only after every applicable hard gate and phase-specific release criterion passes. Moving an item to its implementation phase does not waive it. The original requirements below remain unchanged.

## Hard safety and privacy gates

- No unconfirmed AI text reaches **server or browser** speech. Direct API and browser edit-after-confirm tests must show zero unauthorized events.
- Original audio/transcript survive until authorized retention expires and are never overwritten by reconstruction. Consent governs storage, third-party processing, training, and future voice banking separately.
- Account export/deletion covers all applicable rows, files, caches and model artifacts; residuals and backup limits are documented and tested. Cross-user access fails for every resource.
- Provider failures and research/mocks are clearly labelled. No clinical or atypical-speech accuracy claim without target-population evidence. Critical security findings are closed before public release.

## Measured initial targets

| Target | Evidence required | Current status |
|---|---|---|
| Better ASR through personalization where effective | Held-out, speaker-disjoint baseline vs candidate with regressions reported | Not measured |
| First partial <1 s; short final <3 s | Real microphone/provider, stated hardware/network and p50/p95, no excluded failures | Two-clip offline Linux inference and fixture browser flow completed, but real-microphone p50/p95 target not measured; cold first window took 13.985–20.471 s across the two exploratory configurations |
| 50 concurrent streaming sessions | Repeatable representative load after Phase 13 distributed controls; error/reliability, p50/p95/p99 and resources | Phase 13 shared PostgreSQL cap is 4; target remains unmet and assigned to Phase 17 verification |
| Critical-module coverage >=90% | Defined critical module set and coverage report | [Measured subset](phase17-verification.md) below target |
| WCAG 2.2 AA | Automated checks plus manual keyboard/screen-reader/motor review | [Partial browser evidence](phase10-results.md), human review open |
| Pilot 99.9% availability objective | Defined SLO window/monitoring and observed uptime | No pilot measurement |
| Recovery and rollback | Tested restore, migration rollback and incident runbook | Historical restore only; fresh v3 check pending |
| Reproducible AI evaluation | Licensed manifest, versioned model/data, splits, metrics and raw report | Typical-speech archived results only |

If a target fails, report actual result and bottleneck. Never manipulate data or benchmark scope to pass a target. No production release with unresolved critical safety/security failure or incomplete consent/deletion behavior.

## Phase 7A / 7B split (accepted ADR 0011, 2026-12-06)

Phase 7A engineering requires authenticated transport, bounded audio/message buffers, correctly labelled incremental and final transcripts, cancellation and stale-event rejection, connection failure fallback, existing batch/typing/board continuity, cloud and storage consent, owner isolation, server confirmation gate, actual local-inference measurements where available, regression/browser/build checks, and documented limitations. Passing fake-provider tests alone does not verify the milestone. The original first-partial/final latency and 50-session targets above are still open until measured under their stated conditions.

**2026-12-06 runtime update:** Actual Linux CPU INT8 incremental and final recognition and an authenticated fixture-based browser final-review/confirmation/speech workflow now passed. [Phase 7A runtime results](phase7a-runtime-results.md) records each engineering criterion and the failed Windows attempts. The **50 concurrent sessions** target remains unmet by the current four-connection per-process cap, and the original live first-partial/final latency targets are unverified. Phase 7A remains IN PROGRESS; this update does not alter any original threshold or Phase 7B effectiveness requirement.

**Final engineering follow-up, same date:** [Stage timings and local reproduction](phase7a-runtime-results.md) explain the cold model/hash cost and one offline finalization contention result. They do not satisfy physical-microphone p50/p95 or the 50-session load target. Owner accepted [ADR 0013](decisions/0013-phase7-capacity-verification-proposal.md) to assign distributed implementation to Phase 13 and unchanged capacity verification to Phase 17; the target remains unmet and Gate C remains blocked. Phase 7A remains IN PROGRESS.

The independently verified Phase 7 engineering subset available to Phase 8 under ADR 0014 covers the existing authenticated session/transport path, bounded request-only audio handling, actual local incremental/final ASR in Docker Linux, fixture-based review/confirmation flow, privacy and confirmed-only speech checks, and focused regressions. This subset is a sequencing prerequisite only. It does not mark Phase 7A complete or satisfy physical-microphone latency, extended-pause behavior, cancellation timing, audible speech, 50-session capacity, live latency percentiles or Phase 7B effectiveness.

Phase 7B retains every original target-speaker and real-microphone requirement: slow and quiet speech, long pauses, interrupted utterances, no duplicate finals, English/Hindi/Hinglish accuracy and stability, semantic preservation, communication effort, correction burden, accessible interaction, and appropriate held-out evaluation with authorized intended-message references. Phase 6B and Phase 7B remain unverified; Phase 5C remains blocked. Gate B and Gate C remain unverified.

## Phase 8 engineering entry and status

Owner accepted [ADR 0014](decisions/0014-phase8-engineering-entry.md), allowing independently testable Phase 8 engineering to reuse verified Phase 7 transport, privacy and confirmation components. The current subset implements explicit English/Hindi/Hinglish preference and transparent ASR language reporting. It does not satisfy any language accuracy, code-switch, mixed-script, meaning/entity-preservation, effort, or pronunciation effectiveness criterion. Those remain subject to suitable evidence and Gate B. This dependency adjustment does not satisfy outstanding Phase 7 criteria or unblock Gate C.

## Accepted Phase 5 milestone assignment

[ADR 0008](decisions/0008-phase5-personalization-milestones-proposal.md) records owner-approved independent 5A calibration/contextual engineering and 5B adaptation-infrastructure verification after Gate A and the specified engineering prerequisites. The owner adopted this dependency adjustment on 2026-12-06. 5A is verified for engineering, 5B infrastructure is implemented with [dated results](phase5b-results.md), and 5C remains blocked. 5A needs optional accessible calibration, separate consent and confirmed references, reviewable bounded contextual learning, user isolation and baseline operation when disabled. 5B needs reproducible configuration, consent-aware validated partitions, a labelled testable job lifecycle, isolated model registry, evaluation gates, versioning/rollback/deletion and test-vs-real artifact separation.

The original Phase 5 acoustic requirements remain 5C: authorized target recordings, a verified trainable checkpoint, real training, appropriate held-out comparison, genuine eligibility/activation or rejection, reproducible lineage and reported safety/language/resource limits. A test trainer, textual correction test, typical-speech run or approved design satisfies none of those effectiveness criteria. Gate B/C and all original Phase 5 criteria remain mandatory; Phase 5A and 5B engineering evidence is recorded in their separate results reports and does not verify 5C.

### Phase 5A engineering acceptance, 2026-12-06

Optional calibration, purpose-specific consent, confirmed references, reviewable bounded contextual profiles, ownership/deletion and baseline communication with personalization disabled are implemented and verified through the regression/browser/migration checks in [results](phase5a-results.md). This is Gate A only. Phase 5B is now implemented separately; Phase 5C retains every original acoustic training/evaluation requirement and remains blocked. No calibrated correctness, target-speaker effectiveness or public-release readiness follows from these checks.

### Phase 5B engineering acceptance, 2026-12-06

Consent-aware manifests, immutable configuration, synthetic subprocess execution, guarded job transitions, private integrity-checked artifacts, owner isolation, evaluation refusal, revocation/deletion and baseline fallback are implemented. Dated checks and limitations are in [Phase 5B results](phase5b-results.md). This is Gate A infrastructure evidence only. Actual adaptation, trusted evaluation, model promotion, Gate B and Gate C remain unverified.
## Phase 8 evidence update, 2026-12-06

The [engineering checks](phase8-results.md) cover language selection, unknown states, permissioned explicit translation, capability labelling, Unicode guards and exact confirmed browser speech. Two archived typical-speech clips do not satisfy English/Hindi/Hinglish effectiveness, critical-entity retention, code-switch boundary, transliteration, pronunciation or target-speaker requirements. Every original Phase 8 target remains mandatory; Gate B/C remain unverified.

## Phase 9 evidence · 2026-12-12

The [criterion-by-criterion assessment](phase9-results.md) distinguishes engineering tests, real engine output, muted browser callbacks and physical listening. Original multilingual quality, dictionary, accessibility and target-speaker requirements remain. ADR 0016 only changes engineering entry. Gates B and C remain unverified. ADR 0013 retains the original 50 concurrent streaming sessions for Phase 13 implementation and Phase 17 verification.

## Phase 10 engineering evidence · 2026-12-12

[Individual assessments](phase10-results.md) cover the six original outcomes and sixteen engineering criteria. Browser-level keyboard, viewport, safety and automated results support independent development under [ADR 0017](decisions/0017-phase10-accessibility.md). Full WCAG assessment, assistive technology, motor, physical device, multilingual and consenting participant requirements remain mandatory. Gates B and C remain unverified.

## Phase 12A evidence · 2026-12-12

[Scoped engineering results](phase12a-results.md) cover initialized offline public communication without recognition, explicit local display and reviewed online owner cards. Retain the original [Phase 12 requirements](phases/phase-12-partner.md), including confirmed-only revocable sharing. Private sharing is blocked and untested. No full acceptance, effectiveness or release decision.

## Phase 15A | 2026-12-12

[ADR 0022](decisions/0022-phase15-engineering.md) separates offline 15A checks from 15B. Every evaluated model must be identifiable and reproducible, with reports linked to versions. Regression tests must prevent unsafe promotion. Require tested rollback, private speaker isolation and measurement for every optimization claim. Keep all [phase requirements](phases/phase-15-mlops.md), including performance and degradation tracking. Synthetic controls and offline fallback plans satisfy only their [engineering checks](phase15-results.md). All empirical and release gates, 50-session and latency targets stand.

## Phase 16 evidence boundary | 2026-12-12

Local 16A checks cover restricted telemetry, trace continuity, bounded cardinality, queue and cancellation accounting, synthetic alerts and fault recovery. See [evidence](phase16-results.md). They do not fulfill 16B, Gate B or Gate C. Preserve every original criterion, including pilot 99.9% availability, first provisional under one second, short final under three seconds and 50 concurrent active streaming sessions. A 2xx, native completion or device authorization cannot establish successful communication.

## Phase 18A | 2026-12-13

18A provides partial local evidence only. Strict unit coverage fails and image findings block release. 18B needs all original 13-17 evidence, hosted green pipeline, external staging, production TLS, migration, restore and rollback. No phase target changed. Gates B and C remain unverified. [Evidence](phase18-results.md).

### Phase 18A focused hardening | 2026-12-13

Development smoke and negative rollback passed in local scope. Release fails with 94 high package matches (11 unique IDs) and 37 of 40 modules below 90% on statements or applicable branches. All previous 13-18 requirements remain binding. No hosted, external, pilot or Gate B/C verification. [Current evidence](phase18-results.md).
