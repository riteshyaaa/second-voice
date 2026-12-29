# Implementation status

**2026-12-29.** [Voice commands](decisions/0035-recording-commands.md) support English start, stop, cancel and new recording commands on compatible browsers. Speaker recognition accuracy has not been evaluated.

**2026-12-29.** Recording, transcription, reconstruction and review continue across signed-in pages in the same document. See [scope and limits](decisions/0034-workshop-navigation.md).

**2026-12-29 · Workshop.** The single-column workshop groups recording, draft review and confirmed playback by stage. The [accessibility phase](phases/phase-10-accessibility.md) tracks the remaining user evaluation.

**2026-12-29 · Gate A.** [Focused speech review](decisions/0033-communication-trials.md) adds an opt-in second reading on short Meta batch results, two-save spelling reuse, tap-to-edit, temporary replay and local timing. [Private trials](communication-trials.md) are prepared. Participant collection, comparative effectiveness and training remain blocked.

**2026-12-28 · Phase 9 follow-up.** [Local Hindi playback](decisions/0032-local-hindi-playback.md) works in the loopback workshop with the optional CPU voice installed. The Chrome check reached playback completion with a non-silent WAV. Physical sound output and pronunciation remain unverified.

**2026-12-28 · Meta follow-up.** The opt-in Windows launcher now preselects Meta transcription and suggestion models. One synthetic English batch recording passed through both live providers in Chrome. Other cloud adapters remain mock-tested. No dysarthria or multilingual performance claim.

**2026-12-28 · Phase 17 engineering.** [Speech choices](decisions/0031-speech-options.md) add local gain control, per-message provider selection and revocable spelling hints. Cloud adapters tested with mocked transport. Gate A only.

**2026-12-28 · Phase 17 engineering.** [Local voice review](decisions/0030-local-voice-review.md) covers Windows CPU batch and live input, speaker-controlled corrections, review revisions and confirmed history. Gate A only. No training or target-speaker validation. Gates B and C remain closed.

**2026-12-27 · Frontend redesign.** [Interface, animation and browser evidence](decisions/0029-frontend-redesign.md). The public header, account forms, communication workspace, board and preference screens share revised navigation and symbols. The offline writer retains its standalone design. Playback animation follows the current playback state. The [public header and shortcuts](decisions/0029-frontend-redesign.md#public-header-and-shortcuts) now separate the white opening from the mint sample edit. Light is the default for new browsers. Existing display choices remain available. The [interactive sample edit](preview/message-review.png) runs entirely on the device. Local checks cover rapid clicks, keyboard review, reduced motion, password visibility and tablet reflow. Phase 10 remains in progress. The publication hold and Gates B and C are unchanged.

**2026-12-14 · Phase 20A.** [Publication hold and fixture boundary](preview/publication.md). The source snapshot excludes private evaluation inputs. Existing remote history remains affected. No change to Gates B or C.

**2026-12-13 · Phase 20A.** [Internal preparation complete in scope](preview/README.md). Full Phase 20 remains in progress. Phase 19B NO-GO. Gates B and C unverified. [Phase inventory](preview/inventory.md) supersedes earlier next-action notes.

**Phase 17 hardening | 2026-12-13. IN PROGRESS.** Added local session revocation checks, recorder lifecycle guards, controlled PG lock ordering and independent browser source measurement. [Coverage](phase17-coverage.md), [verification](phase17-verification.md#hardening-assessment), [capacity](phase17-capacity.md) and [bounded timings](phase17-results.md#focused-hardening-follow-up--2026-12-13). Latency, 90% coverage, real capacity, accessibility and availability remain open. [Phase 18 local entry](decisions/0025-phase18-local-entry-proposal.md) is approved for 18A only. Full prerequisites apply.

**Focused runtime verification | 2026-12-12.** The local Linux distributed ASR subset passed with real English and Hindi fixtures on two replicas, one CPU INT8 worker, crash recovery and publication fencing. Phase 13 and Phase 14 remain in progress. Independent engineering tests may reuse this environment. ADR 0022 allows offline Phase 15A only. Full Phase 15 still requires 3 through 5 and 13. Gates B and C and 12B remain blocked. [Runtime evidence](phase13-results.md).

**2026-12-12 | Phase 13 update.** Phase 13 in progress. Two PostgreSQL-backed processes passed scoped transport, recovery and security probes. The focused Linux run above supersedes the earlier worker limitation. Production deployment remains unverified. Phase 14 remains partial, 12B blocked, Gate A stands and B/C remain unverified. [Evidence and reproduction](phase13-results.md).

Updated: 2026-12-13. Status vocabulary: NOT STARTED, IN PROGRESS, IMPLEMENTED, VERIFIED, VERIFIED FOR ENGINEERING DEVELOPMENT (Gate A only), BLOCKED, DEFERRED. **Phase 0: VERIFIED FOR ENGINEERING DEVELOPMENT. Phase 1: VERIFIED for its engineering acceptance under Gate A. Phase 2: VERIFIED for local engineering acceptance under Gate A. Phase 3: engineering infrastructure VERIFIED under Gate A; actual atypical-speech evaluation BLOCKED. Phase 4A: engineering implementation and real local baseline VERIFIED under Gate A; Phase 4B target-speaker effectiveness BLOCKED. Phase 5A: engineering VERIFIED; Phase 5B: synthetic infrastructure VERIFIED under Gate A; Phase 5C: BLOCKED. Phase 6A: engineering subset VERIFIED; Phase 6B: BLOCKED pending Gate B evidence. Phase 7A: IN PROGRESS, actual Linux CPU inference and browser final review verified but physical-device checks and original capacity/latency requirements outstanding; Phase 7B: BLOCKED. Phase 8: IN PROGRESS for explicit language-selection/routing engineering only; effectiveness unverified. Phase 9: IN PROGRESS, English synthesis engineering evidence only. Phase 10: IN PROGRESS with the browser engineering subset implemented. Phase 11: IN PROGRESS for public offline writing. Gates B and C: NOT VERIFIED.** Existing v2/CLARIS code is historical implementation, not v3 phase verification.

**Phase 7A and capacity decisions, 2026-12-06:** Docker Linux is documented as supported local ASR runtime. Stage and contention measurements and exact owner physical-device steps are in [runtime results](phase7a-runtime-results.md). Physical-microphone latency, extended-pause behavior, cancellation timing, audible speech, and the original 50-session target remain outstanding; the four-session cap remains. Owner accepted [ADR 0013](decisions/0013-phase7-capacity-verification-proposal.md): Phase 13 owns distributed coordination/scalability implementation and Phase 17 verifies the unchanged capacity target after those controls. Gate C remains blocked until all applicable original requirements pass. Phase 7A remains IN PROGRESS; Phase 7B and Phase 6B remain outstanding; Phase 5C blocked; Gate B/C unverified.

**Phase 8 engineering subset, 2026-12-06:** Owner accepted [ADR 0014](decisions/0014-phase8-engineering-entry.md), allowing independently testable Phase 8 work to reuse verified Phase 7 transport/privacy/confirmation components while Phase 7A empirical requirements remain outstanding. Communication UI adds persistent English/Hindi/Hinglish selection, routes Hinglish as ASR auto detection, and shows ASR-reported language separately from user selection. Frontend tests, TypeScript and production build are recorded in the build log. Phase 8 remains IN PROGRESS; recognition quality, mixed-language meaning/entity preservation and user effectiveness are unverified. Phase 8 does not begin Phase 9, and Gate B/C remain open.

**Gate A decision, 2026-12-04:** The owner accepted [ADR 0003](decisions/0003-readiness-gates-proposal.md). Direct Playwright Core with headless Chromium bypassed the earlier browser-bridge `Buffer` transport error. The authenticated Next 16 workflow passed **9/9** focused browser checks against both the isolated Windows development stack and the newly built Linux images, with synthetic microphone audio and a speech invocation spy. The direct confirmation/privacy backend regressions passed **14/14**. Docker Linux engine 29.9.2 built frontend and backend images; isolated `svgatea` PostgreSQL was healthy, backend migrated to `f140e919def2`, container Python was 3.12.16, Node was 24.23.0, `pip check` passed, host HTTP and frontend-to-backend container HTTP returned 200. Compose default services omit inference. No prior fresh/predecessor migration or restore experiment was repeated. These new results and the previously verified privacy, safety, migration and clean-install results satisfy Gate A. Phase 1 may begin in a later task; no Phase 1 implementation is in this task. The restricted historical backup remains preserved pending owner retention decision.

**Earlier Phase 0 dependency closure, 2026-12-04 (superseded where noted above):** Next 14.2.18/PostCSS and FastAPI/Starlette were upgraded to scanned patched releases. Separate clean backend and inference Python 3.13 installations pass `pip check`; the mixed root `.venv` conflicts are attributable to extra research packages rather than the declared backend install. The backend full regression is **162 passed, 1 skipped**; frontend **36 passed**, Next 16 production build passed, and production npm audit reports **0 findings**. A startup guard rejects legacy false-consent audio references, including those in the restricted historical database backup. The backup ACL is owner/SYSTEM/Administrators only; its proposed 30-day expiry still requires owner decision. The optional research inference sidecar remains security-unverified and opt-in via Compose `research` profile. At this earlier checkpoint the Linux engine pipe was absent; the later Gate A build and browser results above supersede that blocker. See [security triage](security-advisory-triage.md), [remediation](audio-consent-remediation.md), and [accepted Gate ADR](decisions/0003-readiness-gates-proposal.md).

| Readiness question | Evidence-based disposition |
|---|---|
| Local architectural development baseline | **VERIFIED FOR ENGINEERING DEVELOPMENT (Gate A).** Active-storage/privacy and confirmation corrections, current browser workflows, clean installs, package triage, isolated Linux image smoke and safe PostgreSQL migrations have dated evidence. This permits Phase 1 engineering, not public use. |
| Atypical-speech effectiveness claims | **Not ready.** Legitimate target-speaker datasets and Phase 3–6/8 benchmarks have not been completed. |
| Public production release | **Blocked.** Live providers, physical device, full accessibility, backup/replica policy, deployment security, research Torch and user evidence remain open. |

## Current baseline

- Phase 0 corrective regression: backend 148/148 pytest and frontend 36/36 Vitest passed on 2026-12-03. TypeScript and final Next build results are in [baseline](baseline-evaluation.md). These are simulated/provider-free checks, not live AI validation.
- Docker Desktop Linux engine 29.9.2 was available. Isolated Compose PostgreSQL 16.15 was healthy; fresh migration, upgrade from `06be52d7ad6f`, schema drift check, fail-closed invalid-revision probe, API health and a database copy/restore passed. See the dated [baseline](baseline-evaluation.md).
- Archived FLEURS typical-speech ASR means: [baseline](baseline-evaluation.md). No atypical-speech or adaptation result.
- Browser fallback and consent paths were exercised in Chromium with synthetic microphone audio and a speech invocation spy. The 2026-12-04 browser check also verified accessible names/focus and corrected a 375 px workspace overflow. No physical microphone, audible device output, current provider, target-speaker evaluation or manual screen-reader proof exists. The owner-authorized [historical remediation](audio-consent-remediation.md) removed all 14 identified false-consent files and cleared their paths, with zero failures and independent database comparison.

| Evidence category | Current disposition |
|---|---|
| Implemented and verified | Identified 14-file active-storage remediation; owner-scoped account deletion and cross-user tests; app-layer upload bounds; current clean-install 162-pass backend and 36-pass frontend regressions; Next 16 production build and zero-finding production npm audit; prior isolated PostgreSQL migration baseline. |
| Implemented but not independently verified in deployment | Reverse-proxy and multi-worker upload resource behavior, backup/replica removal, production dependency image, full WCAG conformance. |
| Requires owner decision | Retention period/expiry and eventual deletion of the restricted database-only safety backup; remediation of any newly discovered copies in other environments. The 14 identified file deletions were already explicitly authorized and completed. |
| Requires physical-device testing | Real microphone, audible speakers and manual screen-reader/switch checks. |
| Requires external credentials | Current Meta ASR/reconstruction and cloud TTS calls; no key is configured in the backend runtime. |
| Requires future research or real-user evaluation | Atypical-speaker accuracy, Hindi/Hinglish quality, motor-access usability, fatigue and clinical/assistive claims. |

## Phase tracker

### Phase 0 — Audit

- **Priority:** M / critical. **Dependencies:** Existing repository. **Status:** VERIFIED FOR ENGINEERING DEVELOPMENT (Gate A); Gate B/C observations remain tracked.
- **Completed tasks:** Audio-lifecycle correction; 14-file authorized remediation and independent check; owner-scoped account deletion with cross-user tests; bounded raw/multipart upload and decode checks; targeted Python and frontend framework security updates; separate clean backend/inference installs; fail-closed restored-consent guard and restricted backup ACL; settings privacy/accessibility copy and mobile overflow fix; prior browser confirmation workflow and isolated Docker/PostgreSQL migration/restore checks. No schema change or Phase 1 work.
- **Remaining mandatory work at later gates:** Gate B: licensed target-speaker data and AI/meaning/multilingual evaluation (Phases 3–6, 8, 17/19). Gate C: physical microphone/audible speech, live providers, comprehensive assistive-technology/accessibility, backup and replica expiry decision, JWT and optional Torch security review before any research deployment, reverse-proxy upload protection, recovery/monitoring and real-user evidence (Phases 7, 9–10, 13–14, 16–20). See [manual checklist](phase0-manual-verification.md), [security triage](security-advisory-triage.md) and [ADR 0003](decisions/0003-readiness-gates-proposal.md).
- **Files created or modified:** See the dated [build log](build-log.md), [ADR 0002](decisions/0002-phase0-audio-lifecycle.md), and [remediation procedure](audio-consent-remediation.md). Backend API/service/test modules and frontend communication/API/copy/test modules changed; no migration or schema change.
- **Tests executed and actual results:** Previous 148 backend/36 frontend passed. New focused upload/privacy/deletion/remediation run: **34 passed, 1 Windows symlink test skipped**; upload-limit module later passed **6/6** including processing deadline. After test fixture updates, affected older backend modules: **46 passed**. The previous full regression was **161 passed, 1 skipped**. After framework upgrades and one environment-dependent test correction, the clean-environment full backend rerun was **162 passed, 1 skipped**; frontend **36 passed**, TypeScript and Next 16 production build passed. Production npm audit **0 findings**; Python clean installs and `pip check` passed. Previous fresh/predecessor PostgreSQL verification is reused. Gate A focused backend confirmation/privacy **14 passed** and authenticated Next 16 browser **9 passed locally and 9 passed in isolated containers**. Physical device and live provider output remain untested. Exact evidence: [baseline](baseline-evaluation.md).
- **Benchmark results:** Archived FLEURS typical speech only; no fresh inference. See baseline-evaluation.md.
- **Known limitations:** Browser audio/speech evidence uses simulation or control checks; nothing was heard through physical speakers. No configured live provider is available. Unknown backup/replica copies and manual assistive-technology experience remain unverified.
- **Gate A blockers:** None identified from current evidence. Future critical safety or active-storage privacy defects reopen Gate A. Gate B/C work above remains mandatory and cannot be represented as verified.
- **Next recommended action:** Phase 1 engineering may begin in a separate task under Gate A while Gate B/C obligations stay visible.
- **Acceptance criteria status:** Gate A VERIFIED; full AI effectiveness and public-release criteria NOT VERIFIED. See [phases/phase-00-audit.md](phases/phase-00-audit.md).

### Phase 1 — Foundation

- **Priority:** M / high. **Dependencies:** Phase 0 Gate A (verified). **Status:** VERIFIED for Phase 1 engineering acceptance, 2026-12-04.
- **Completed tasks:** Atomic related DB writes; ownership check for transcript learning; release read transactions before provider calls; API error envelope and frontend compatibility; production configuration validation; lifespan, readiness and JSON application logging. See [ADR 0004](decisions/0004-phase1-boundaries-errors-transactions.md).
- **Remaining tasks:** Cross-resource crash recovery/stale restoration job policy and broader production observability remain in later phases; no Phase 2 capability was implemented.
- **Files created or modified:** Backend API/service/core/middleware and tests, frontend API/test, `.env.example`, API and v3 documentation. No schema or migration change; the pre-existing uncommitted files were preserved.
- **Tests executed and actual results:** Clean backend full suite **169 passed, 1 skipped**; frontend **38 passed**, TypeScript and Next production build passed; authenticated Chromium script **9/9** with synthetic microphone and speech spy. Focused backend **42 passed**. Details in [phase file](phases/phase-01-foundation.md) and build log.
- **Benchmark results:** None for this phase.
- **Known limitations:** No live provider, physical audio or target-speaker evidence. File unlink plus DB commit cannot be atomic; failed commit after unlink may leave a retryable row with missing media. Restoration interruption may leave a stale running job. Development navigation hydration warning observed.
- **Blocking issues:** None under the accepted engineering Gate A. Physical-device, live-provider, assistive-technology, backup policy and release security evidence remain mandatory at Gate C; target-speaker evaluation remains mandatory at Gate B.
- **Next recommended action:** Phase 2 may begin under Gate A, with Phase 1 guarantees and the documented cross-resource recovery limits preserved.
- **Acceptance criteria status:** VERIFIED for Phase 1 engineering, not Gate B/C. See [phases/phase-01-foundation.md](phases/phase-01-foundation.md).

### Phase 2 — Audio

- **Priority:** M / high. **Dependencies:** 0–1. **Status:** VERIFIED for local Phase 2 engineering acceptance under Gate A, 2026-12-04.
- **Completed tasks:** Reused recorder/upload middleware, normalizer, quality analysis, consented derivatives and ASR boundaries. Added signature/codec/container and truncated-WAV checks with controlled four-byte RIFF undercount repair, source metadata, 16 kHz correction, antiphase-safe channel choice, measurable/estimated quality separation, conservative pause-aware activity metadata, typed representation evidence, browser cancellation/guidance, and source/derivative comparison. Full audio remains available to ASR; no research enhancement was enabled. See [ADR 0005](decisions/0005-phase2-conservative-audio-processing.md).
- **Remaining tasks:** Licensed atypical-speaker region and recognition comparison at Gate B; physical microphone and manual assistive-technology validation, reverse-proxy/resource deployment proof and native decoder isolation review at Gate C or when load evidence requires it.
- **Files created or modified:** Audio API/services/tests, browser recorder/API/workspace/tests, Phase 2 benchmark script/report, API/v3 docs. No migration, schema or dependency change.
- **Tests executed and actual results:** Final focused backend audio/privacy/orchestration/local ASR **57 passed**; final full backend **179 passed, 1 skipped**; frontend **40 passed**, TypeScript and production build passed; authenticated Chromium **10/10** simulated checks including cancel and consent/revocation.
- **Benchmark results:** One CC BY-SA typical English pronunciation plus synthetic PCM/compressed formats: **13 decoded, 4 rejected** (corrupt, raw WebM, raw MP4, simulated deadline). The 3.8-second pause remained; clipping fraction 0.5375 in the clipped case. Dated per-case latency and Python allocation values are in [audio evaluation](audio-evaluation-phase2.md) and [JSON](audio-benchmark-phase2.json). No WER or intelligibility measurement.
- **Known limitations:** Only one ordinary typical-speech word, no dysarthric speech; SNR/activity are heuristic; linear resampling can alter high-frequency details; worker thread cancellation cannot forcibly stop one native decoder call. The browser check uses synthetic input and speech invocation, not physical output. Existing development hydration warning remains.
- **Blocking issues:** None for local engineering acceptance. Gate B/C evidence remains open.
- **Next recommended action:** Phase 3 licensed dataset evaluation can begin under Gate A; preserve Phase 2 audio evidence and avoid effectiveness claims until Gate B.
- **Acceptance criteria status:** VERIFIED for local engineering; AI effectiveness and public release NOT VERIFIED. See [phases/phase-02-audio.md](phases/phase-02-audio.md).

### Phase 3 — Data

- **Priority:** M/R / high. **Dependencies:** Gate A, Phase 2; dataset permission for target evaluation. **Status:** engineering infrastructure VERIFIED under Gate A, 2026-12-05; actual atypical-speech target evaluation BLOCKED; Gate B NOT VERIFIED.
- **Completed tasks:** Official-source licensing/access inventory for eight candidates; fail-closed JSON registry; private JSONL manifest and Phase 2 decodability validation; immutable source/derived provenance; seeded generalization and personalization splits with speaker/session/utterance/hash leakage checks; strict and normalized WER/CER, S/D/I, failure and latency accounting; sequential provider-independent runner, public redaction and paired comparison; private CLI and documentation.
- **Remaining tasks:** Owner-approved eligible atypical-speech corpus and executed terms; locked speaker-disjoint manifest; actual local ASR baseline and paired original/normalized results **on authorized atypical speech**; language and speaker error analysis; independent personalization and meaning safety in later phases; target-speaker validation for Gate B. Phase 4's typical-speech run does not satisfy these target-data tasks.
- **Files created or modified:** `backend/app/research/phase3.py`, `backend/scripts/phase3_dataset.py`, `backend/scripts/phase3_benchmark.py`, `backend/tests/test_phase3_research.py`, registry/evaluation/licensing/baseline/ADR/docs, `.gitignore`, root `.dockerignore`. No API/schema/dependency change.
- **Tests executed and actual results:** Phase 3 focused suite and full backend regression results in [build log](build-log.md). No live model or frontend path changed.
- **Benchmark results:** Zero new human-speech ASR runs. Archived FLEURS means are typical speech only; synthetic fake-provider test is infrastructure evidence only. See [Phase 3 baseline](phase3-baseline-results.md).
- **Known limitations:** No native RSS/GPU measure, validated atypical transcript policy or clinical/user evidence; small corpora can lack trustworthy held-out sets.
- **Blocking issues:** UA-Speech/SAP/HDSD/DAU-KDAH applications, TORGO academic non-profit eligibility and EasyCall non-commercial terms remain unresolved. The earlier default-virtualenv missing-engine issue was addressed for Phase 4A by an isolated local-ASR environment; the default environment intentionally still omits `faster-whisper`. No corpus request, agreement or third-party transmission was made.
- **Next recommended action:** Review suitable institutional access paths and agreement terms; only then run a small locked local baseline. Phase 4 implementation remains separate and requires this evidence for effectiveness claims.
- **Acceptance criteria status:** Infrastructure VERIFIED for engineering under Gate A. The original target-speaker evaluation deliverable is BLOCKED, not waived; Gate B is NOT VERIFIED. See [phase plan](phases/phase-03-data.md), [ADR 0003](decisions/0003-readiness-gates-proposal.md) and [ADR 0006](decisions/0006-phase3-private-dataset-evaluation.md).

### Phase 4 — ASR

- **Priority:** M/R / high. **Dependencies:** Phases 2–3 engineering verified; target-speaker access unresolved. **Status:** 4A VERIFIED for engineering under Gate A after final regression; 4B BLOCKED on lawful target data and provider comparison. [ADR 0007](decisions/0007-phase4-asr-provider-routing-and-evidence.md) preserves every original criterion.
- **Completed tasks:** Reused provider/registry, Meta HTTP, local Whisper, orchestration, Phase 2 normalization and Phase 3 scorer. Added typed capability/readiness, local-only CT2 loading, CPU INT8 model cache, bounded calls/circuit, opt-in fallback and consent-aware selection, routing reasons, original/secondary candidate text and model/audio provenance, structured differences and uncalibrated uncertainty. Application API and communication copy expose local provider identity while retaining confirmation/typing/board paths. No database migration, research restoration activation or model download.
- **Remaining tasks:** 4B licensed atypical-speech model comparison, speaker-disjoint partitions, measured routing, held-out calibration, specialist/multilingual model evaluation, paired preprocessing benefits and regressions. Multi-worker hard native timeout isolation and verified conversion lineage remain engineering debt. Phase 5A contextual engineering is verified separately; acoustic adaptation remains blocked.
- **Files created or modified:** Existing backend provider/orchestration/uncertainty/API/health modules, focused tests, frontend communication copy, Phase 4 benchmark script, ADR 0007 and affected v3/API documentation. [Build log](build-log.md) records details.
- **Tests executed and actual results:** Focused post-fix backend 37 passed; final full backend **202 passed, 1 skipped** in both isolated local-ASR and default environments. Isolated runtime `pip check` passed. Frontend TypeScript and production build passed. Authenticated Chromium 10/10 with synthetic microphone and speech spy. A real request-only local API call returned a Hindi transcript and `audio_retained:false`. See [build log](build-log.md).
- **Benchmark results:** Final 10 paired archived FLEURS typical clips: 10/10 success each, no failures/empties, normalized WER 34/185 (18.38%), CER 66/996 (6.63%) in both conditions; 5 English and 5 Hindi. Model load 2.138 s; peak process working set 1,058,070,528 bytes. [Detailed report](phase4-baseline-results.md). No atypical-speech sample was evaluated.
- **Known limitations:** Only one fresh real provider; Meta key unavailable. Exact upstream clip revision/speaker IDs and CT2 conversion provenance unknown. Word timestamps and segment log probabilities are not calibrated correctness; no streaming/N-best or robust Hinglish claim. Native inference can outlive request cancellation.
- **Blocking issues:** Dataset registry still disables all atypical evaluation and third-party transfer. No authorized target-speaker manifest, multiple lawful provider outputs, held-out calibration set or external credentials.
- **Next recommended action:** Obtain lawful target-speaker access and locked splits before 4B; independently harden native process cancellation for deployment. Phase 5C acoustic work still requires its own consent and held-out evidence.
- **Acceptance criteria status:** Phase 4A Gate A engineering criteria verified after final regression; original effectiveness criteria and Gate B/C not verified. See [phase plan](phases/phase-04-asr.md).

### Phase 5 - Adaptation

- **Priority:** M/R / high. **Dependencies:** owner-approved ADR 0008: Gate A, Phases 1-2, Phase 3 infrastructure, Phase 4A and applicable consent/privacy/security for 5A/5B. Original 3-4 evidence and real-training prerequisites remain mandatory for 5C.
- **Status:** 5A VERIFIED for Gate A engineering; 5B VERIFIED for Gate A engineering of its labelled synthetic infrastructure, with evidence in [Phase 5B results](phase5b-results.md); 5C BLOCKED. Acoustic activation is prohibited; Gate B/C remain unverified.
- **Completed:** cloud-safe JSON legacy demo; bounded approved-only ASR/reconstruction context; separate context-use/learning/history/cloud-context settings; versioned contextual review; correction creation/edit/forget; vocabulary/memory snapshot deletion; optional recording/pause/resume/cancel/playback and confirmed calibration references; separate revocable training consent; retention/account deletion integration; honest UI and safe baseline without personalization.
- **5B completed:** consent-aware private dataset manifests, typed configuration/checkpoint metadata, fixed subprocess test worker, guarded jobs, owner-scoped synthetic artifact registry, evaluation decision contract, revocation/deletion integration and baseline fallback. See [ADR 0009](decisions/0009-phase5b-test-lifecycle.md) and [lifecycle](phase5b-lifecycle.md). No neural trainer, model download, new product dependency or real ASR integration.
- **Files/schema:** Phase 5A migration `0016_phase5a`; Phase 5B migration `0017_phase5b` adds dataset/job/model tables and a one-running-job partial unique index. Existing SQLite has a separate explicit upgrade tool. The v3 code/API/docs and targeted tests are listed in the Phase 5B report.
- **Verification:** final full backend 217 passed, 1 skipped; after the narrow cloud-clarification privacy fix, affected backend 35 passed. Frontend 40 passed, TypeScript and production build passed. PostgreSQL 17 upgrade/consent/downgrade/re-upgrade passed with zero schema drift; SQLite migration fixture passed. Browser 16 passed. Exact scope and limits are in [Phase 5A results](phase5a-results.md).
- **5B verification:** focused backend/SQLite 20 passed; final full backend 238 passed, 1 skipped, including the final Phase 5A privacy fix; PostgreSQL 17 upgrade/check/downgrade/re-upgrade passed; direct Chromium 16 synthetic checks passed after a Windows path guard fix. No frontend source change or real acoustic benchmark. See [Phase 5B results](phase5b-results.md).
- **Evaluation:** zero new target recordings evaluated, zero neural models trained, no measured contextual or acoustic ASR benefit. Synthetic fixtures test lifecycle and fail-closed decisions only. Prior Phase 4 real typical-speech results are unchanged.
- **Limits:** 5B jobs use one local test process and no durable distributed queue or hard OS memory cap. There is no trusted real evaluator, trainable checkpoint validation run, acoustic export, active personalized provider or real promotion. Active storage cleanup is retryable; backup/replica deletion and physical-device/screen-reader proof remain Gate C work.
- **Next for Phase 5C:** Obtain the exact [Phase 5C prerequisites](phase5c-prerequisites.md) before any real trainer or model activation. Phase 6 engineering proceeded independently under the accepted roadmap; no push or deployment.

### Phase 6 — Safety

- **Priority:** M / critical. **Dependencies:** Gate A, Phase 1 and Phase 4 evidence as available; Phase 5C is not a prerequisite in the accepted roadmap. **Status:** tested Phase 6 engineering subset VERIFIED under Gate A; overall Phase 6 IN PROGRESS pending Gate B semantic effectiveness.
- **Completed engineering:** Reused reconstruction, ASR evidence, approved context, clarification, confirmation/TTS and typing/board routes. Extended lexical discrepancy review for question form, added names, pronouns, directions, refusal/consent and unsupported content changes; guarded alternatives; bounded and validated model output; generic labelled fallback; rejected-suggestion confirmation block; exact-edit browser action; client request abort and stale-response suppression. The legacy evaluation report now discloses additional categories and labels its eight-category rate. [ADR 0010](decisions/0010-phase6-semantic-discrepancy-engineering.md) records the design.
- **Remaining tasks:** Real-source and held-out intended-message evaluation for English/Hindi/Hinglish, false-flag and miss rates, clarification burden, live-provider adversarial checks, physical-device and manual accessibility evidence. Original Phase 6 and Gate B criteria remain mandatory.
- **Files/schema/dependencies:** Backend reconstruction/Spark/prompt/evaluation/feedback, frontend API/communication page, browser harness, synthetic tests and affected docs. No schema migration or product dependency. Temporary Playwright Core outside the checkout was used for browser verification.
- **Tests executed:** Initial subset: focused Phase 6 **20 passed**, full backend **257 passed, 1 skipped**, frontend **40 passed**, TypeScript/build passed and direct Chromium **11 passed** with synthetic microphone/speech spy. Hardening: focused Phase 6 **25 passed**, final sequential full backend **263 passed, 1 skipped** after the medication guard change; frontend **40 passed**, TypeScript/build passed; direct authenticated Chromium observed original visibility, locked speech before confirmation, unlocked speech after confirmation and board access using a demo text sample. An intermediate full backend run had one Phase 5A compatibility failure (**261 passed, 1 skipped, 1 failed**); it was fixed and the final full run passed. Earlier Phase 5B worker failure under concurrent build remains unexplained; focused worker concurrency and sequential full runs passed. See [build log](build-log.md).
- **Benchmark/effectiveness:** None. Synthetic guard cases are engineering fixtures, not target-speaker effectiveness. **Acceptance:** implemented engineering subset verified by synthetic and browser checks; Phase 6 overall IN PROGRESS. Gates B/C remain NOT VERIFIED and Phase 5C BLOCKED. See [plan](phases/phase-06-safety.md) and [evaluation method](phase6-semantic-evaluation.md).

### Phase 7 — Streaming

- **Priority:** M / medium. **Dependencies:** 7A follows verified 6A and Phase 1/4 engineering under accepted ADR 0011; 7B requires 6B and authorized target-speaker evidence. **Status:** 7A IN PROGRESS; 7B BLOCKED.
- **Implemented:** Purpose-scoped WebSocket tickets and owner/origin checks; versioned PCM chunk protocol; AudioWorklet capture; request-only bounded buffer; local overlapping-window provisional inference; manual pause/finalize/cancel; final transcript through existing ASR and reconstruction; batch/typing/board fallback. [ADR 0012](decisions/0012-phase7-streaming-transport.md) records the decision.
- **Evidence:** Focused synthetic WebSocket suite **8 passed**; final sequential backend **271 passed, 1 skipped**; frontend **40 passed**; TypeScript and Next production build passed. Authenticated Chromium with synthetic microphone observed connection, recording, pause/resume, cancellation, batch-button restoration, failed finalization fallback and locked speech. A separate demo typed-message path spoke only after explicit confirmation, observed through a browser speech spy. No successful live final or partial was observed. The two-clip actual CPU probe attempted five incremental windows and two finals; all failed before inference with Windows Application Control WinError 4551 loading CTranslate2. No latency/WER/CER is available from this run. See [phase plan](phases/phase-07-streaming.md) and [build log](build-log.md).
- **Known limits:** Native inference interruption, cross-worker admission and ticket replay, upstream WebSocket frame limit, missing-audio reconnection, provider/model availability and actual target-speaker behavior remain unverified. No audio is durably stored by this route.
- **Runtime recovery, 2026-12-06:** Windows Code Integrity events 3033/3077 identify an enterprise-signing block on the unsigned `ctranslate2.dll`; the model checksum matches Phase 4. A pinned Docker Linux CPU INT8 environment loaded the same model and completed actual provisional windows and final recognition on two archived typical-speech clips. An authenticated Chromium synthetic-media workflow observed provisional ASR, pause/resume, final review, confirmation and exact confirmed browser speech; no physical microphone or audible playback was used. A finalization race was fixed by waiting for active native provisional work before final inference, with a bounded timeout. Ticket replay bookkeeping now expires entries without clearing unexpired tickets. Focused streaming tests **11 passed**; full backend **274 passed, 1 skipped**. See [runtime results](phase7a-runtime-results.md).
- **Acceptance:** Phase 7A is **not fully verified**: physical-microphone latency, extended-pause behavior, cancellation timing, audible speech, original 50-session capacity, and stated live first-partial/final latency targets remain outstanding despite actual local inference and fixture browser final review. The four-connection per-process cap remains protective. Per accepted ADR 0013, distributed implementation is assigned to Phase 13 and the unchanged 50-session requirement to Phase 17 verification; reassignment satisfies no criterion. Phase 7B and all original target-speaker effectiveness criteria remain outstanding. Gate B/C remain NOT VERIFIED; Phase 5C remains BLOCKED. Phase 8 remains in progress. See the later Phase 9 entry under ADR 0016.

### Phase 8 — Languages

- **Priority:** M / high. **Dependencies:** 3–4 and 6; accepted ADR 0014 allows independently testable engineering to reuse the verified Phase 7 transport/privacy/confirmation subset. **Status:** IN PROGRESS, engineering subset only.
- **Completed tasks:** Persistent English/Hindi/Hinglish preference in the communication page; Hinglish routes through ASR automatic detection; selection remains distinct from ASR-reported language; controls lock while recording/reconstruction is active; unknown language labels remain explicit.
- **Remaining tasks:** Empirical English/Hindi/Hinglish recognition and meaning measures, code-switch and mixed-script quality, entity preservation, reconstruction safeguards, communication effort, correction burden, and TTS pronunciation evidence under authorized evaluation. No effectiveness claim or Gate B status follows from UI/routing work.
- **Files created or modified:** `frontend/app/communicate/[sessionId]/page.tsx`, `frontend/lib/language.ts`, `frontend/tests/language.test.ts`, phase plan and related decision/criteria documentation. No database or new backend API change.
- **Tests executed and actual results:** See Phase 8 build log; no user effectiveness test.
- **Benchmark results:** None; no language-quality benchmark was run.
- **Known limitations:** Hinglish auto detection is not a quality guarantee. Additional Indian languages remain unsupported by this communication selector absent suitable provider and evidence.
- **Blocking issues:** Authorized held-out language and intended-message evidence for effectiveness acceptance.
- **Next recommended action:** Continue only independently testable language engineering; plan empirical evaluation when suitable evidence is authorized and available.
- **Acceptance criteria status:** Engineering subset implemented; Phase 8 overall and all effectiveness criteria NOT VERIFIED. See [phases/phase-08-languages.md](phases/phase-08-languages.md).

### Phase 9 — Speech

**IN PROGRESS, 2026-12-12.** M/O high. Dependencies 6 and 8 under [ADR 0016](decisions/0016-phase9-speech.md), separate voice-owner authorization for banking. Exact authorization, explicit provider routing, local playback controls, migration 0018 and bounded batch audio implemented. [Results and acceptance](phase9-results.md) include six Windows English WAVs, muted Chrome events, limitations and listening steps. [Build log](build-log.md) records 293 passed / 1 skipped backend, 45 frontend, TypeScript, production build and authenticated browser checks. No new product dependencies. Human, multilingual, pronunciation dictionary, accessibility and target-speaker evidence outstanding. No Gate B/C or Phase 10 clearance.

### Phase 10 — Accessibility

**IN PROGRESS, 2026-12-12.** M / critical. Dependencies 0, 6 and 9 with [ADR 0017](decisions/0017-phase10-accessibility.md) permitting independent engineering. Display preferences, responsive controls, optional onboarding, direct typed display, review, cancellation and confirmed playback implemented. [Results](phase10-results.md) record 50 frontend and 94 focused backend passes, production build, responsive, keyboard and automated scans. [Manual work](phase10-manual.md), incomplete contrast review, physical devices and intended-user feedback remain open. Gate A unchanged. Gates B and C unverified. The Phase 11 sequencing decision is recorded below.

### Phase 11 — Offline

**IN PROGRESS, 2026-12-12.** M/R / medium. [ADR 0018](decisions/0018-phase11-offline.md) supersedes the earlier hold for public-shell engineering only. Full dependencies 10 and 14 remain. The [implementation](phases/phase-11-offline.md) adds anonymous written presentation, public phrases, lifecycle and account safety checks. [Results](phase11-results.md) include 50 frontend and 30 backend tests, production build, authenticated and network-emulated Chrome checks, timing and storage. [Device verification](phase11-manual.md), private offline storage and deletion, synchronization, offline speech and earlier empirical criteria remain open. Gates B/C and full Phase 12 remain blocked. See ADR 0019 for 12A.

### Phase 12 — Partner

**IN PROGRESS · 2026-12-12.** M/O / medium. [ADR 0019](decisions/0019-phase12a-boards.md) permits independent board engineering only. [12A results](phase12a-results.md) record bilingual offline phrases, local display, private review, API compatibility, regression and accessibility evidence. Original 10, 11 and 14 dependencies remain. 12B requires security evidence and explicit approval. No full acceptance or Phase 13 entry.

### Phase 13 — Backend scale

- **Priority:** M / critical for distributed streaming; medium for other scale work. **Dependencies:** 1, functional Phase 7A streaming, 14. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** Under accepted ADR 0013, distributed session coordination, global admission limits, cross-worker replay protection and cancellation coordination, horizontal scaling, plus remaining original Phase 13 requirements.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Distributed coordination is not implemented; current supported boundary remains single-process with four connections.
- **Next recommended action:** Implement bounded distributed coordination after prerequisites and applicable security/privacy review.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-13-backend.md](phases/phase-13-backend.md).

### Phase 14 ? Security

**IN PROGRESS, 2026-12-12.** Gate A and [ADR 0020](decisions/0020-phase14-security.md) authorize this independent engineering work before 13 and 12B. [Results, controls, files, tests and blockers](phase14-results.md) and [data lifecycle](phase14-inventory.md). Session, origin, storage, resource and migration controls implemented locally. No AI benchmarks repeated. Finish the remaining authorization, recovery, release and distributed checks before full acceptance. No authorization for either dependent phase.

### Phase 15 — MLOps

**2026-12-12 | IN PROGRESS.** [ADR 0022](decisions/0022-phase15-engineering.md) permits isolated 15A engineering on the verified subsets. Registry views, synthetic paired evaluation, version checks, baseline recovery planning and non-destructive reconciliation are implemented. [Results and limits](phase15-results.md) and [operator procedure](phase15-runbook.md).

15B remains blocked by original dependencies, missing lawful data, trainer, independent evidence and approval, incomplete operational security and recovery. No production transition or Gate B/C verification.

### Phase 16 — SRE

- **IN PROGRESS, 2026-12-12.** [ADR 0023](decisions/0023-phase16-observability.md) permits independent 16A engineering. Implemented protected local diagnostics, structured events and bounded metrics across API, PostgreSQL, streaming, isolated inference and offline lifecycle. Added dashboard, simulations and recovery instructions.
- [Tests, file scope, measured overhead and failures](phase16-results.md). Original latency and capacity targets remain open. No pilot window. Full [16B acceptance](phases/phase-16-sre.md) retains 1, 7, 13 and applicable 15B evidence. Gates B and C remain open. See the subsequent Phase 17 update.

### Phase 17 — QA

**IN PROGRESS, 2026-12-13.** M / critical. [ADR 0024](decisions/0024-phase17-engineering.md) permits independent engineering. Full acceptance retains all prior critical paths and Phase 13 distributed controls.

- [Local performance and capacity](phase17-results.md) cover opt-in preload, superseded windows and one four-stream real ASR wave. No latency or capacity acceptance.
- [Verification](phase17-verification.md) covers remote cancellation, overload, replica, worker and database failures, Linux security, offline artifacts, 318 backend passes, two Windows skips covered separately, 50 frontend passes and browser checks. Critical coverage remains below 90%.
- [Runbook](phase17-runbook.md). Complete representative 50-session tests, sustained recovery, critical coverage, independent security, device and empirical evidence before acceptance. Gates B and C remain open. Local 18A work is underway.

### Phase 18 — CI/staging

- **18A IN PROGRESS** under accepted ADR 0025. Focused hardening on 2026-12-13 verified disposable candidate builds, PostgreSQL 16.16, HTTPS/WSS, worker recovery, quarantine and failed-release rollback. 348 backend tests passed with two skips. 57 frontend tests passed. 11 high advisory IDs and 37 critical module shortfalls remain. [Results, files and limitations](phase18-results.md).
- **18B BLOCKED** pending authorized infrastructure, hosted CI, production recovery, independent security review and all original 13-17 dependencies. Coverage and image acceptance fail. Phase 17 remains in progress. Gates B and C remain open.

### Phase 19 ? Pilot

**IN PROGRESS. M for usefulness claims / high.** [ADR 0026](decisions/0026-phase19-preparation-proposal.md) accepted 2026-12-13 for independent preparation only.

- 19A internal preparation complete in scope. [Files, protocols, measurements and limitations](phase19-results.md). Backend 380 passed, two skips. Synthetic rehearsal and two typical fixture runs only.
- **19B BLOCKED** on 10, 14, 17?18, authorized datasets, independent review, separate approval and consenting participants. [Prerequisites](phase19b-checklist.md). All [original acceptance requirements](phases/phase-19-pilot.md) retained. Gates B and C unverified.

### Phase 20 — Release

- **Priority:** M / medium. **Dependencies:** 17–19 evidence. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-20-release.md](phases/phase-20-release.md).

## Major feature status

| Feature | Present code | v3 evidence status |
|---|---|---|
| Server confirmation gate | Yes | Gate A VERIFIED: direct `409 UNCONFIRMED` regression and authenticated Next 16 browser lock/confirmed-text spy passed; physical speech remains Gate C |
| Audio quality and derivatives | Yes | IMPLEMENTED in v2; atypical-speech validation pending |
| Meta ASR and conditional Whisper | Yes | IMPLEMENTED in v2; historical typical-speech live benchmarks only |
| CLARIS speech-to-unit evidence | Yes | IMPLEMENTED as research; no waveform claim |
| Phase 5A contextual personalization and calibration | Yes | VERIFIED for Gate A engineering; no target-speaker benefit claim |
| Acoustic adaptation | No | BLOCKED; no model training or activation |
| Streaming, PWA, partner mode | No | NOT STARTED |
| Public production readiness | No | BLOCKED by critical findings and unverified deployment |
## Phase 8 continuation, 2026-12-06

Bounded multilingual engineering now covers unknown language evidence, provider capability limits, separate recognition/speech/script controls, explicit permissioned translation, Unicode and semantic guards, and exact confirmed browser speech. A two-clip English/Hindi Docker Linux hint probe is recorded in [Phase 8 results](phase8-results.md); it has no Hinglish or target-speaker sample. Phase 8 remains IN PROGRESS. Gate B/C are NOT VERIFIED. Phase 5C, 6B, 7B and Phase 7 physical-device obligations remain open; the original 50-session target remains with Phase 13 implementation and Phase 17 verification unchanged.
The later Phase 8 engineering follow-up adds only an explicit, limited Hindi spelling preview. Unmapped names and mixed script return unavailable; general transliteration effectiveness remains open.


### 2026-12-30 · Local Hindi recognition (ADR 0036)

The workshop routes local Hindi to TinyASR when installed. English, Hinglish and automatic recognition continue to use Whisper. Comparative accuracy for atypical speech remains unverified.
