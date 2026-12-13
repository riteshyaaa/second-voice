# Phase 18A critical coverage | 2026-12-13 hardening

## Relationship to Phase 17

Phase 17 remains the acceptance method and source of truth. Its critical module inventory, at least 90% criterion, and statement and branch reporting remain in force. The two reports answer different questions.

| Dimension | Phase 17 evidence | Phase 18A gate |
|---|---|---|
| Backend instrumentation | coverage.py 7.18.0 branch mode | Same version and branch mode |
| Backend unit scope | Conservative unit context, selected by Phase 17's hook | Same context plus the focused Phase 18 security test module |
| Integration scope | Full pytest, isolated PostgreSQL integration, and an exact line and arc union reported separately | Excluded from the unit gate. Integration results remain in the results report |
| Frontend instrumentation | Vitest V8 source map counts plus five instrumented browser runs sampled from original source | Vitest V8 only for the gate |
| Frontend scope | Broader measured UI and libraries, browser instrumentation includes pages and event counters, with offline shell limitations documented | 14 named gate modules from lib, app and components. Browser hits do not count |
| Denominators | Per report column; backend total varies with measured context. Vitest and browser have independent counters and are never combined | Per critical module. Python statements use coverage.py executable-line opportunities, branches use branch arcs. TypeScript uses V8 statement and branch opportunities. No pooling or averaging across files |
| Missing coverage data | Phase 17 labels missing or uninstrumented data explicitly | Missing critical module fails the gate. Namespace package discovery makes unimported Python files appear with zero hits |

The Phase 18A percentage table below is for diagnosis. The unchanged 90% acceptance is applied independently to every critical module and each available measure. “No branch opportunities” is not a branch pass substitute for statement coverage. Mixed tests, PG tests and browser tests remain valuable regressions but do not increase the Phase 18A unit denominator.

Unit contexts from the complete 348-pass suite and separate Vitest V8 summary. Mixed tests, browser and staging hits excluded. The initial clean report missed adaptation_evaluation.py because it was never imported. Re-rendered the saved branch data over all app Python files. Namespace package discovery now includes unimported files. The 64-test fast run independently verified all 40 modules appear. Collection order affects hits. Use the full-suite context for comparison.

The development regression check passed. Strict acceptance failed for 37 modules. Only three frontend libraries passed both dimensions. Numbers below are statement / branch percentages.

| Module | Before | After |
|---|---|---|
| API auth | 0 / 0 | 22.45 / 30.00 |
| Core security | 0 / 0 | 42.72 / 50.00 |
| Coordination | 0 / 0 | 15.79 / 25.00 |
| Calibration | 0 / 0 | 17.33 / 20.83 |
| Streaming API | 6.94 / 0.70 | 8.56 / 2.82 |
| Speech API | 0 / 0 | 5.04 / 10.00 |
| Model lifecycle | 0 / 0 | 8.45 / 11.29 |

## Module counts

Module | Unit statements | Unit branches
---|---:|---:
app/api/auth.py | 22.45% (11/49) | 30.00% (3/10)
app/core/security.py | 42.72% (44/103) | 50.00% (24/48)
app/core/deps.py | 0.00% (0/63) | 0.00% (0/28)
app/core/coordination.py | 15.79% (15/95) | 25.00% (6/24)
app/core/telemetry.py | 40.96% (34/83) | 83.33% (10/12)
app/api/settings.py | 0.00% (0/98) | 0.00% (0/20)
app/api/sessions.py | 0.00% (0/146) | 0.00% (0/40)
app/api/calibration.py | 17.33% (13/75) | 20.83% (5/24)
app/api/transcription.py | 6.51% (11/169) | 7.14% (3/42)
app/api/streaming.py | 8.56% (37/432) | 2.82% (4/142)
app/asr_worker.py | 60.84% (87/143) | 70.00% (28/40)
app/services/asr_socket.py | 65.38% (34/52) | 100.00% (6/6)
app/services/asr_providers.py | 13.38% (40/299) | 12.90% (8/62)
app/services/asr_orchestration.py | 51.46% (88/171) | 48.15% (26/54)
app/services/audio_service.py | 0.00% (0/334) | 0.00% (0/112)
app/services/uncertainty_service.py | 22.81% (13/57) | 17.65% (6/34)
app/api/feedback.py | 0.00% (0/137) | 0.00% (0/60)
app/api/reconstruction.py | 0.00% (0/163) | 0.00% (0/38)
app/services/reconstruction_service.py | 60.08% (149/248) | 62.93% (73/116)
app/api/speech.py | 5.04% (7/139) | 10.00% (3/30)
app/services/tts_service.py | 2.67% (2/75) | 0.00% (0/28)
app/api/cards.py | 0.00% (0/88) | 0.00% (0/40)
app/api/adaptation.py | 0.00% (0/84) | 0.00% (0/18)
app/services/adaptation.py | 0.00% (0/533) | 0.00% (0/190)
app/services/adaptation_evaluation.py | 0.00% (0/60) | 0.00% (0/24)
app/research/lifecycle.py | 8.45% (12/142) | 11.29% (7/62)
lib/api.ts | 39.49% (62/157) | 46.67% (70/150)
lib/auth.ts | 100.00% (5/5) | 100.00% (2/2)
lib/audio.ts | 57.42% (89/155) | 41.18% (21/51)
lib/playback.ts | 57.28% (59/103) | 61.67% (37/60)
lib/streaming.ts | 90.91% (170/187) | 83.49% (91/109)
lib/offline.ts | 0.00% (0/11) | 0.00% (0/4)
lib/cards.ts | 100.00% (19/19) | 100.00% (18/18)
lib/candidates.ts | 100.00% (16/16) | 100.00% (6/6)
app/board/page.tsx | 0.00% (0/94) | 0.00% (0/66)
app/communicate/page.tsx | 0.00% (0/17) | 0.00% (0/8)
app/communicate/[sessionId]/page.tsx | 0.00% (0/740) | 0.00% (0/608)
components/CorrectionReview.tsx | 0.00% (0/30) | 0.00% (0/10)
app/sw.js/route.ts | 0.00% (0/3) | n/a
app/write/route.ts | 0.00% (0/1) | n/a

Below 90%: 37 missing: 0
Unit regressions: []
