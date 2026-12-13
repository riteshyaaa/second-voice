# Phase 17 verification | 2026-12-13

**Latest follow-up.** [Assessment](#hardening-assessment) and [module coverage](phase17-coverage.md) supersede the original regression counts below. Backend 335 passed, two Windows skips, separate PG integration passed. Frontend 57 passed. The original cold, load, Linux symlink and live fault evidence remains historical. No acceptance downgrade.

[Environment and measurements](phase17-results.md) and [reproduction](phase17-runbook.md). All destructive operations used a fresh project, generated accounts and disposable volumes. Volumes removed after testing.

## Fault injection and recovery

| Injection | Observed result and boundary |
|---|---|
| API 1 killed after synthetic PCM acknowledgement | Other replica refused a second handshake with the consumed ticket, served empty history and released the old generation. Kill completion through release, restart and readiness 4.490 s. Fresh ticket, ingest and cancel passed. Active admission also protects the replay attempt. No automatic replay. |
| Remote cancellation during finalization | Other account and duplicate cancel returned 404. Same authenticated session on the opposite API released its lease. Socket closed without final or persisted transcript. Separate in-band cancel acknowledged in 35 ms. These are logical fences. Native computation can finish. |
| Paused API 13 s beyond 12 s lease | New generation on peer rejected old-generation control. Resumed API could not publish. |
| Worker killed with active and queued requests | Both 503 and empty histories. Restart through provider ready 27.968 s and through successful real English request 29.992 s. One result only. Separate graceful stop during work returned 200 in 6.667 s. |
| PostgreSQL stopped and restarted | Both replicas live 200, ready 503, protected account 503 and unauthenticated ops 403. Start to both ready 0.799 s. Revoked session stayed 401 and ops stayed 403. |
| Logout, stored-audio consent removal and deletion on peer during real inference | Controls completed in 31/55/58 ms while active. Pending results 401/410/410, respectively. No stale authorized output. Cross-owner audio denied. |
| Warm worker six requests staggered 150 ms | First 200 at 4.598 s. Prioritized final 200 at 8.934 s after 4.281 s queueing. Three 429 at 5.056/5.049/5.038 s, sixth 429 in 6 ms. 4/6 overload responses, queue reached its four-entry bound. Phase 16's 5.370 s service can still expire the final. |
| Synthetic job and cleanup | Cross-API cancellation remained cancelled without artifact. Unexpected private file blocked deletion, controlled retry and stale duplicate checks passed. |
| Offline artifact and storage tests | Phase 5B and 15 tests exercised partial writes, crash residuals, interrupted publication, no overwrite, tamper, incompatible targets, revoked lineage, stale jobs and promotion refusal. Rollback planning uses fixtures, no activation or live rollback. No real adaptation. |

A held async provider and explicit queue admission events separate scheduler correctness from live service time. Tests check overflow, final preference, FIFO within priority, queued cancellation, disconnected completion, expiry before dispatch and superseded windows. First disconnect test exposed an invalid default reason for nonstandard 499. Explicit detail fixed the exception. Completion now rechecks timeout and disconnect. The worker was restarted after this fix for a successful English workflow and graceful drain. The earlier crash, load and saturation runs predate this last change.

Remaining risks include simultaneous cancellation and commit, interruption while cancellation is awaiting a response, partition beyond a single disconnect, observer gaps, long-term starvation under repeated admission pressure, API draining during final commit, interrupted reconciliation across restarts, restore from backups and external provider failures. No Redis service is in use. No claims of exactly-once native execution. Observe persisted outcomes before a retry.

## Coverage and regression

Windows Python 3.13, coverage.py 7.18.0 branch mode, full pytest **318 passed, 2 skipped**, 109.53 s. Both Windows symlink skips passed on Linux along with the seven Phase 14 cases, **9 passed**. These include hard-link/private path protections, cookie binding, origin, expiry, logout, ownership, budget and migration failure. Phase 16 tests include protected diagnostics and redaction. The Windows report excludes separate Docker, browser and subprocess execution. Treat these critical paths individually for the original >=90% requirement. Keep confirmation, reconstruction, privacy, storage, streaming, inference, jobs and playback in scope.

| Backend path within app | Statements % | Branches % |
|---|---:|---:|
| Entire app |82.5 (5783/7006)|68.1 (1484/2178)|
| api/auth |85.7|60.0|
| core/security |77.7|58.3|
| core/coordination |24.2|0.0|
| api/sessions |90.4|75.0|
| api/streaming |72.9|62.7|
| api/transcription |82.2|59.5|
| asr_worker |66.4|47.5|
| services/asr_providers |70.6|40.3|
| services/audio_service |88.3|73.2|
| api/reconstruction |87.1|68.4|
| services/reconstruction_service |98.4|93.1|
| api/speech |87.6|70.0|
| services/adaptation |79.4|63.2|
| research/lifecycle |90.8|82.3|
| core/telemetry |92.8|91.7|

Frontend Node 24.21.0, Vitest 4.1.12 **50 passed across 11 files**, TypeScript clean, Next 16.5.0 production build passed (React 18 deprecation warning). An isolated source copy with matching V8 coverage provider passed the same 50 tests. First cached install failed to resolve a Babel dependency, fresh registry metadata worked. No manifest change. Scope lib/**/*.ts, components/**/*.tsx and app/**/*.tsx. Statements **317/2192 (14.46%)**, branches **209/1428 (14.63%)**. API 39.49/47.33%, playback 57.28/61.66%, auth 100/100%, communication page and live recorder unexercised in unit coverage. Browser runs separately. Prioritize session changes between ticket and connect, delayed microphone permission, reconnect, cancel during finalization, stale events, confirmed-only playback and storage denial. Instrument live PostgreSQL processes separately before any combined coverage claim.

Chrome 159 production UI, isolated API and SQLite. Gate A 17 checks including synthetic microphone and vocabulary. Phase 8 language and confirmed text, 9 muted playback, 11 offline/reconnect passed. Phase 10 initially timed out on an injected provisional after real pause and cancellation. Moved mock installation before a new document, registered message handling before readiness and recorded only lifecycle labels. Corrected run passed 18 axe scans, keyboard, editing, confirmation lock, cancellation, error recovery, board and reflow. Ten incomplete contrast checks on workspace, review, confirmed, paused, high contrast, expanded, board, calibration, vocabulary and home. No reported axe violations. Synthetic batch and provisional events do not verify live ASR. WCAG 2.2 AA still requires manual contrast, screen reader, device and intended-user evaluation.

## Remaining production acceptance

Retain every [Phase 17 requirement](phases/phase-17-qa.md). Require complete real provider and browser workflows including export, deletion, authorized personalization and partner workflows when separately available. Evaluate meaning, WER, negation, entities, numbers, multilingual uncertainty, hallucination, poor audio, disagreement and injection with authorized held-out speakers and independent review. Verify physical capture, listening, accessibility and interruption on representative devices. Require first provisional under one second, short final under three seconds, 50 concurrent active streams with actual ASR, critical coverage at least 90%, independent security review and 99.9% observed pilot availability over the approved window. No pilot or availability extrapolation. Gates B/C unverified. Phase 18 is not ready and has not begun.

## Hardening assessment

2026-12-13 follow-up. Verified means the named narrow check passed locally. Unmet means a target was missed or work remains possible locally. Externally blocked means the required representative evidence or authorization is unavailable. No item changes an original prerequisite.

| Criterion | Assessment | Evidence or next verification |
|---|---|---|
| Backend regression | Verified locally | [Detailed coverage](phase17-coverage.md). Includes SQLite and synthetic providers. Two Windows-only symlink skips retain the earlier Linux results. |
| Distributed authorization, ticket replay and cancellation | Verified for tested orderings | Isolated PostgreSQL 16, two simultaneous ticket redemptions with one success. Expire stream and recording leases by database time, deny renewal, reacquire and reject stale cancellation. A cancelled lease failed the final publication check. A second DELETE waited on the publication share lock when publication won. |
| Session and speech restrictions | Verified for tested races | Duplicate authored request 409. Revoking a second login during render on another DB connection returned 401 and did not add a TTS row. SQLite synthesis and fixed preview rejected revocation during render. Existing binding, ownership and unconfirmed-speech checks retained. |
| Cancellation during finalization | Verified in controlled test | Real session and database, synthetic noncooperative recognizer returns after cancellation. Only finalizing and cancelled events, no persisted item. Native computation termination is not claimed. |
| Queue priority, pressure and expiry | Verified for deterministic cases | Admission events, aged partial precedence, cancelled queue item, post-dispatch deadline, expired pre-dispatch item and stale follow-up window. Earlier real overload measurements retained. Sustained fairness under fleet overload remains unmet. |
| Artifact and account interruption | Verified in simulation | Interrupted folder traversal retained partial and orphan bytes and the next scan reported both. PG deletion interruption after durable denial blocked speech. Retry succeeded and subsequent retry returned 401. Fake worker integrity tests reject tamper, unavailable runtime and changed preload revision. No promotion or live rollback. |
| Frontend unit and browser regression | Verified locally | 57 Vitest passes, TypeScript and uninstrumented production build passed. Five existing browser programs passed against the instrumented build. Gate A 17 checks, language, muted playback, offline and 18 axe scans. Recording tests cover delayed permission, denial, timeouts, stale generation, duplicate ready, early final, paused state, overload during flush and fresh ticket after interruption. |
| Communication workflow breadth | Unmet | Browser coverage is partial. Add end-to-end export/deletion across storage faults, post-auth changes during device playback and a full paced browser-to-real-worker path. Partner and empirical personalization paths require separate authorization. |
| Critical module coverage >=90% | Unmet | Per-path statements and branches in the [coverage report](phase17-coverage.md). No pooling of frontend V8 and Istanbul. |
| First provisional <1 s and short final <3 s | Unmet | [Warm measurements](phase17-results.md#focused-hardening-follow-up--2026-12-13). The two-second capture threshold alone misses first response. Short-final acceptance also requires real microphone, devices and representative utterances. |
| 50 active real streams | Externally blocked and unmet | Existing protected maximum four. [Representative procedure and estimates](phase17-capacity.md). Scale controls and dedicated environment required. |
| Full reliability and security | Unmet | No proof for arbitrary transaction interleavings, backups, external provider interruption or production retention. Independent review and representative multi-host fault injection required. |
| WCAG 2.2 AA | Externally blocked for full evaluation | Ten incomplete color-contrast scans remain. Check contrast manually and verify real keyboard, screen reader, touch, motor and microphone recovery on physical devices with intended users. |
| AI and semantic effectiveness | Externally blocked | Deterministic fixtures are engineering evidence. Require authorized held-out dysarthric speech and independent meaning, WER, negation, quantity, entity, hallucination and multilingual judgments. |
| 99.9% pilot availability | Externally blocked | Requires an approved pilot, measured window, incident accounting and operational monitoring. Local recovery times cannot establish availability. |

### Race and measurement limits

The PG test exercises the actual locking function and actual cancellation on independent DB connections. It does not persist a real ASR final in that lock test. Earlier live replica tests are separate. The first observer used a cached activity view and did not reliably identify the waiting transaction. The revised test captures the backend PID at DELETE dispatch and checks pg_blocking_pids directly. The authorization decision serializes at the transaction fence. Cancellation cannot erase a prior commit or recall audio already handed to a device. SQLite rechecks before commit without PostgreSQL row locks. Keep SQLite local only.

The first Vitest audio stub omitted the chained connect return. Corrected the stub and its ticket typing. A first instrumented build erased exported TypeScript types. Instrumenting the original TypeScript AST and retaining types fixed the build. A worker metadata test initially assumed unavailable always meant boolean false. The existing metadata contract can return a diagnostic string. The corrected test checks explicit live identity and separately asserts missing-socket and transport error behavior. Preserve this compatibility caveat for future consumers.

[Owner decision proposed](decisions/0025-phase18-local-entry-proposal.md). Independent local CI and disposable staging checks are technically feasible. The current 13-17 prerequisites remain in force and no Phase 18 implementation began.
