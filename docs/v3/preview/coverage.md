# Critical unit coverage · 2026-12-13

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
