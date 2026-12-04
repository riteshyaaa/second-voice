# Current architecture: observed v3 Phase 0 baseline

This is an inventory of present code, not a target design. The table records the initial audit; the Phase 0 corrective update below supersedes its pending Docker/browser statements. See [system design](system-design.md) and [repository audit](repository-audit.md).

**2026-12-04 package and deployment update:** The current frontend is Next **16.5.0** with React 18.3.1 and direct PostCSS 8.5.34; backend and optional inference now use FastAPI **0.165.1** / Starlette **1.10.0** in separate dependency environments. The default Compose stack includes DB, backend and frontend; the Torch/CLARIS inference sidecar is opt-in under the `research` profile due unresolved advisories and model/license checks. Backend startup also checks for non-consented retained audio references and fails closed on a restored legacy database. The table below records the older audit versions; current validation is in [baseline](baseline-evaluation.md).

**Gate A current validation:** The Next 16 authenticated workflow passed 9/9 synthetic browser checks on both local and newly built Linux images. The isolated container stack had healthy PostgreSQL, Alembic head `f140e919def2`, working frontend/backend HTTP and no inference service by default. This establishes an engineering baseline only; physical, live-provider and effectiveness behavior remains unverified.

## Phase 0 corrective update, 2026-12-03

The browser defaults to request-only transcription and offers separate per-request choices to keep audio and to use cloud ASR, reasoning or TTS. The API persists original/derivative audio only after an explicit storage-consent header, offers owner-checked revocation, and purges expired consented audio. Transient multipart uploads are closed and leave only pathless metadata and transcript on success. Typed input creates no fake WAV. Synthesis returns request-scoped audio in a data URL or confirmed text for labelled browser speech; it does not retain new TTS files. PostgreSQL startup runs Alembic and fails on migration error; SQLite remains a local/test `create_all` path. An isolated PostgreSQL 16.15 stack and synthetic-input Chromium path were exercised; physical microphone, live providers and manual accessibility were not.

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
