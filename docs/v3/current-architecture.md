# Current architecture: observed v3 Phase 0 baseline

This is an inventory of present code, not a target design. See [system design](system-design.md) for the request flow and [repository audit](repository-audit.md) for readiness gaps.

| Boundary | Current implementation | Verification level on 2026-12-03 |
|---|---|---|
| Browser | Next.js 14 App Router, React 18, TypeScript, Tailwind. Workshop, board, history, learning, vocabulary, settings and auth pages. `lib/api.ts` uses bearer token in localStorage. | Source inspected; Vitest 32/32, TypeScript and production build passed. Real browser/microphone pending. |
| API | FastAPI 0.115, `/api/v1` routers, JWT dependency, SQLAlchemy session per request, request trace header, in-memory rate limits. | Source inspected; backend pytest 133/133. Live server pending. |
| Data | PostgreSQL 16 in Compose; local SQLite; 15 Alembic migrations, head `f140e919def2`. Models cover user, session/audio/derivatives, transcript/evidence, suggestion, approval/confirmation/TTS, vocabulary/learning, cards, calibration and restoration job. | Model/migration source inspected; fresh PostgreSQL migration not rerun because Docker daemon unavailable. |
| Audio/ASR | Browser recorder/WAV conversion; private file storage; quality analysis; Meta ASR primary; conditional local faster-whisper secondary. | Source/tests plus dated historical live results. No fresh provider call or mic session. |
| Reconstruction | Personalization retrieval, Muse Spark structured suggestions, deterministic guards, Muse Wonder clarification path, immutable transcript row. | Source/tests; no fresh external reasoning call. |
| Speech | Server TTS gate requires confirmation event; Google/Azure/ElevenLabs integrations and labelled tone/browser fallback. | Source/tests; real Google TTS not established. Browser fallback safety gap recorded in audit. |
| CLARIS | Internal inference sidecar returns speech-to-unit evidence. No verified restored waveform in current application. | Source/historical research; sidecar not started here. |

No Redis, durable worker, object store, streaming WebSocket, PWA, partner mode, acoustic adaptation training/activation, or production monitoring is present. `CalibrationClip` is a schema placeholder, not a trained personal model. The frontend currently contains simulated calibration and other capability copy that must not be treated as evidence.
