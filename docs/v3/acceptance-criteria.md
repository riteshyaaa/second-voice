# Acceptance criteria and release gates

**Phase 6 engineering observation, 2026-12-06:** Deterministic synthetic discrepancy and adversarial-output checks exercise the existing reconstruction/confirmation boundaries; [method and limits](phase6-semantic-evaluation.md). They do not satisfy the original Phase 6 meaning/entity preservation effectiveness criterion or Gate B. Phase 5C remains blocked; Gate C remains unverified. No original target below is waived.

**Hardening observation, 2026-12-06:** Mock/local tests now cover provider response streaming caps, cooperative cancellation, stale proposal rejection and exact confirmed speech text. These are Phase 6A engineering observations only. [ADR 0011](decisions/0011-phase7-engineering-dependency-proposal.md) proposes a Phase 7 dependency split for owner review; all Phase 6/7 effectiveness, latency, capacity, real-device and accessibility thresholds below remain mandatory. Phase 7 is NOT STARTED.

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
| First partial <1 s, short final <3 s, 50 concurrent streaming sessions | **C** for production performance claims, Phases 7, 13, 16–18 | Requires actual provider/device timing and deployed load evidence. |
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
| First partial <1 s; short final <3 s | Real microphone/provider, stated hardware/network and p50/p95, no excluded failures | Not measured; existing batch historical latencies >3 s |
| 50 concurrent streaming sessions | Repeatable load scenario, error rate, p50/p95/p99 and resources | Not implemented/measured |
| Critical-module coverage >=90% | Defined critical module set and coverage report | Not measured; test counts are not coverage |
| WCAG 2.2 AA | Automated checks plus manual keyboard/screen-reader/motor review | Not assessed |
| Pilot 99.9% availability objective | Defined SLO window/monitoring and observed uptime | No pilot measurement |
| Recovery and rollback | Tested restore, migration rollback and incident runbook | Historical restore only; fresh v3 check pending |
| Reproducible AI evaluation | Licensed manifest, versioned model/data, splits, metrics and raw report | Typical-speech archived results only |

If a target fails, report actual result and bottleneck. Never manipulate data or benchmark scope to pass a target. No production release with unresolved critical safety/security failure or incomplete consent/deletion behavior.

## Accepted Phase 5 milestone assignment

[ADR 0008](decisions/0008-phase5-personalization-milestones-proposal.md) records owner-approved independent 5A calibration/contextual engineering and 5B adaptation-infrastructure verification after Gate A and the specified engineering prerequisites. The owner adopted this dependency adjustment on 2026-12-06. Only 5A implementation is in the current task; 5B remains not started and 5C blocked. 5A needs optional accessible calibration, separate consent and confirmed references, reviewable bounded contextual learning, user isolation and baseline operation when disabled. 5B needs reproducible configuration, consent-aware validated partitions, a labelled testable job lifecycle, isolated model registry, evaluation gates, versioning/rollback/deletion and test-vs-real artifact separation.

The original Phase 5 acoustic requirements remain 5C: authorized target recordings, a verified trainable checkpoint, real training, appropriate held-out comparison, genuine eligibility/activation or rejection, reproducible lineage and reported safety/language/resource limits. A test trainer, textual correction test, typical-speech run or approved design satisfies none of those effectiveness criteria. Gate B/C and all original Phase 5 criteria remain mandatory; Phase 5A engineering evidence is recorded in [results](phase5a-results.md); it does not verify 5B or 5C.

### Phase 5A engineering acceptance, 2026-12-06

Optional calibration, purpose-specific consent, confirmed references, reviewable bounded contextual profiles, ownership/deletion and baseline communication with personalization disabled are implemented and verified through the regression/browser/migration checks in [results](phase5a-results.md). This is Gate A only. Phase 5B is independently authorized but not started in this task; Phase 5C retains every original acoustic training/evaluation requirement and remains blocked. No calibrated correctness, target-speaker effectiveness or public-release readiness follows from these checks.
