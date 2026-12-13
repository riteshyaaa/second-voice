# Phase 17 critical-module coverage | 2026-12-13

**Gate unmet.** The [original specification](master-prompt.md), [acceptance criteria](acceptance-criteria.md) and [testing strategy](testing-strategy.md) set at least 90% coverage and require defining the critical modules. They do not enumerate an exact historical file list or specify a single branch/statement formula. The list below is the engineering assessment scope for this pass. Neither high totals nor high coverage in a different module compensate for missed critical paths. Review statement and branch gaps separately.

All named backend rows are in scope. On the frontend include the communication pages, board, history, login, register, calibration, vocabulary, settings, private route guard, audio player, waveform, correction review, candidates, personalization controls, and the library modules for auth, API, audio, recorder, playback, cards, display, language, candidates, stages, alignment and offline. Include both offline routes and their embedded scripts even where instrumentation is missing. Other measured frontend rows are shown for context. No original criterion is narrowed by this working list.

Each cell is **statement % / branch %** rounded to one decimal. A dash means no branch opportunities. Unmeasured means that run did not produce a file denominator. Zero means the instrumented denominator exists but the run recorded no hits.

- Python coverage.py 7.18.0 branch mode. Unit is a conservative pytest execution context selected in scripts/phase17_coverage.py. It excludes startup, collection, mixed API files and the cancellation integration case. Full pytest includes collection, unit, local SQLite integration, synthetic providers and fixtures. PG integration separately instruments scripts/phase17_postgres.py in a fresh PostgreSQL 16 database. Union uses identical backend sources and coverage.py arc and line sets, never averages or adds percentages. Namespace modules absent from a particular process report are unmeasured there. App-wide totals refer to that column's measured scope. Worker subprocesses, Playwright API requests and live Docker ASR are not included.
- Vitest 4.1.12 V8 maps to original source. Include lib/**/*.ts, app/**/*.tsx and components/**/*.tsx. Browser counters use istanbul-lib-instrument 6.0.3 directly on the original TS/TSX AST before Next transforms. Original source paths and counter IDs survive minification. No production source maps or application changes for instrumentation. Test-only copies use ts-nocheck on instrumented source. The actual working tree passed TypeScript and a separate production build.
- Five existing Chrome workflows share one instrumented build. Aggregate per-file counter hits across those runs only. Collect statement and branch bits from loopback documents every 500 ms and at browser close. No audio, DOM, credentials or transcript payloads are part of the coverage files. This sampling is a lower bound, particularly across rapid navigation. First-party client pages, components and libraries totaled **1,538/2,172 statements (70.8%) and 925/1,461 branches (63.3%)**. Vitest measured **487/2,207 (22.06%) and 300/1,465 (20.47%)**. Baseline Vitest was 14.46% / 14.63% before new recording tests and source changes. Different counters and scopes prevent combining browser and Vitest coverage.
- Offline shell script strings, service worker and server routes are outside browser counters. The offline workflow checked private storage isolation, reload, service interruption and reconnect behavior separately. Zero on the offline library in Vitest does not quantify the inline code. Browser results also include simulated ASR events. Neither browser coverage nor the test doubles establish recognition accuracy.

See [reproduction](phase17-runbook.md#focused-hardening) and [criterion assessment](phase17-verification.md#hardening-assessment).

Final pytest **335 passed, 2 Windows symlink skips** in 202.25 s. The previous Linux pass for both skips is retained separately. Full pytest 5,861/7,009 statements and 1,505/2,178 branches. PG integration alone measured 2,258/6,796 and 158/2,112. The checked union measured **6,006/7,009 (85.7%) and 1,557/2,178 (71.5%)**. A repeated merge command reported a missing intermediate file after coverage.py had consumed it. We independently compared all 63 JSON file records, verifying the exact union of executed lines and branch arcs. The runbook uses distinct data basenames. The original 82.5% / 68.1% baseline excluded PG integration. Compare the full pytest column for the closer match.

Highest remaining risks include queue and lease failures during API finalization, denied confirmation paths in api/feedback.py, real provider errors, reauthorization after interruption, private history and account controls, and offline script isolation. Extend live worker and API coverage without persisting payloads. Browser-level recovery tests remain essential even when unit statement coverage exceeds 90%.

## Backend

| app/ module | Unit | Full pytest | PG integration | Union |
|---|---:|---:|---:|---:|
| api/auth.py | 0.0 / 0.0 | 85.7 / 60.0 | 59.2 / 20.0 | 85.7 / 60.0 |
| core/security.py | 0.0 / 0.0 | 77.7 / 58.3 | 45.6 / 12.5 | 87.4 / 70.8 |
| core/deps.py | 0.0 / 0.0 | 68.3 / 50.0 | 81.0 / 78.6 | 90.5 / 92.9 |
| core/coordination.py | 0.0 / 0.0 | 24.2 / 0.0 | 90.5 / 79.2 | 90.5 / 79.2 |
| core/telemetry.py | 41.0 / 83.3 | 96.4 / 91.7 | 69.9 / 83.3 | 96.4 / 91.7 |
| api/settings.py | 0.0 / 0.0 | 87.8 / 80.0 | 67.3 / 35.0 | 92.9 / 95.0 |
| api/sessions.py | 0.0 / 0.0 | 90.4 / 75.0 | 20.5 / 0.0 | 90.4 / 75.0 |
| api/calibration.py | 0.0 / 0.0 | 94.7 / 79.2 | 26.7 / 0.0 | 94.7 / 79.2 |
| api/transcription.py | 6.5 / 7.1 | 82.2 / 59.5 | 16.0 / 0.0 | 82.2 / 59.5 |
| api/streaming.py | 6.9 / 0.7 | 73.6 / 64.1 | 12.0 / 0.0 | 73.6 / 64.1 |
| asr_worker.py | 60.8 / 70.0 | 84.6 / 70.0 | 0.0 / 0.0 | 84.6 / 70.0 |
| services/asr_socket.py | 65.4 / 100.0 | 98.1 / 100.0 | unmeasured | 98.1 / 100.0 |
| services/asr_providers.py | 13.4 / 12.9 | 70.6 / 41.9 | 29.8 / 0.0 | 70.6 / 41.9 |
| services/asr_orchestration.py | 51.5 / 48.1 | 81.3 / 72.2 | 18.7 / 0.0 | 81.3 / 72.2 |
| services/audio_service.py | 0.0 / 0.0 | 88.3 / 73.2 | 19.8 / 3.6 | 88.3 / 73.2 |
| services/uncertainty_service.py | 22.8 / 17.6 | 89.5 / 82.4 | 10.5 / 0.0 | 89.5 / 82.4 |
| api/feedback.py | 0.0 / 0.0 | 83.2 / 70.0 | 16.8 / 0.0 | 83.2 / 70.0 |
| api/reconstruction.py | 0.0 / 0.0 | 87.1 / 68.4 | 14.1 / 0.0 | 87.1 / 68.4 |
| services/reconstruction_service.py | 60.1 / 62.9 | 98.4 / 93.1 | 15.7 / 0.0 | 98.4 / 93.1 |
| api/speech.py | 0.0 / 0.0 | 87.8 / 70.0 | 64.7 / 36.7 | 92.1 / 73.3 |
| services/tts_service.py | 0.0 / 0.0 | 94.7 / 85.7 | 26.7 / 0.0 | 94.7 / 85.7 |
| api/cards.py | 0.0 / 0.0 | 89.8 / 77.5 | 26.1 / 0.0 | 89.8 / 77.5 |
| api/adaptation.py | 0.0 / 0.0 | 81.0 / 55.6 | 41.7 / 0.0 | 81.0 / 55.6 |
| services/adaptation.py | 0.0 / 0.0 | 79.4 / 63.2 | 28.5 / 5.3 | 80.7 / 64.7 |
| services/adaptation_evaluation.py | 0.0 / 0.0 | 90.0 / 75.0 | unmeasured | 90.0 / 75.0 |
| research/lifecycle.py | 0.0 / 0.0 | 90.8 / 82.3 | 0.0 / 0.0 | 90.8 / 82.3 |
| Measured scope | 9.3 / 11.0 | 83.6 / 69.1 | 33.2 / 7.5 | 85.7 / 71.5 |

## Frontend

| Source | Vitest V8 | Browser Istanbul |
|---|---:|---:|
| app/board/page.tsx | 0.0 / 0.0 | 76.3 / 63.6 |
| app/calibration/page.tsx | 0.0 / 0.0 | 75.5 / 63.1 |
| app/communicate/[sessionId]/page.tsx | 0.0 / 0.0 | 73.1 / 70.4 |
| app/communicate/page.tsx | 0.0 / 0.0 | 93.8 / 87.5 |
| app/history/page.tsx | 0.0 / 0.0 | 41.7 / 33.3 |
| app/learn/page.tsx | 0.0 / 0.0 | 78.6 / 88.2 |
| app/login/page.tsx | 0.0 / 0.0 | 94.1 / 66.7 |
| app/onboarding/page.tsx | 0.0 / - | 100.0 / - |
| app/page.tsx | 0.0 / 0.0 | 65.0 / 79.2 |
| app/register/page.tsx | 0.0 / 0.0 | 93.8 / 25.0 |
| app/settings/page.tsx | 0.0 / 0.0 | 35.9 / 46.4 |
| app/sw.js/route.ts | unmeasured | unmeasured |
| app/vocabulary/page.tsx | 0.0 / 0.0 | 49.3 / 62.5 |
| app/write/route.ts | unmeasured | unmeasured |
| components/AudioPlayer.tsx | 0.0 / 0.0 | 0.0 / 0.0 |
| components/CandidatesPanel.tsx | 0.0 / 0.0 | 62.5 / 61.9 |
| components/CorrectionReview.tsx | 0.0 / 0.0 | 89.7 / 100.0 |
| components/DiffView.tsx | 0.0 / 0.0 | 80.0 / 83.3 |
| components/Footer.tsx | 0.0 / - | 0.0 / - |
| components/Guide.tsx | 0.0 / - | 100.0 / - |
| components/Header.tsx | 0.0 / 0.0 | 79.6 / 64.3 |
| components/PersonalizationControls.tsx | 0.0 / 0.0 | 44.4 / 50.0 |
| components/RequireAuth.tsx | 0.0 / 0.0 | 100.0 / 100.0 |
| components/Skeleton.tsx | 0.0 / 0.0 | 0.0 / 0.0 |
| components/StageStepper.tsx | 0.0 / 0.0 | 100.0 / 100.0 |
| components/Waveform.tsx | 0.0 / 0.0 | 94.6 / 80.0 |
| lib/align.ts | 93.1 / 100.0 | 89.7 / 87.5 |
| lib/api.ts | 39.5 / 47.3 | 69.4 / 52.0 |
| lib/audio.ts | 57.4 / 41.2 | 80.0 / 52.9 |
| lib/auth.ts | 100.0 / 100.0 | 0.0 / 0.0 |
| lib/candidates.ts | 100.0 / 100.0 | 75.0 / 16.7 |
| lib/cards.ts | 100.0 / 100.0 | 84.2 / 61.1 |
| lib/design-system.ts | 0.0 / - | 100.0 / - |
| lib/display.ts | 22.2 / 25.0 | 88.9 / 87.5 |
| lib/language.ts | 100.0 / 100.0 | 83.3 / 66.7 |
| lib/offline.ts | 0.0 / 0.0 | unmeasured |
| lib/playback.ts | 57.3 / 61.7 | 75.7 / 61.7 |
| lib/stages.ts | 100.0 / 97.4 | 14.3 / 0.0 |
| lib/streaming.ts | 90.9 / 83.5 | 64.2 / 59.6 |
| Vitest scope | 22.1 / 20.5 | separate |
