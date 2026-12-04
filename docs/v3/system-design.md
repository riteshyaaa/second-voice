# Current system design (Phase 0 snapshot)

See `../architecture.md` for the original design and `repository-audit.md` for deviations. The active architecture is a modular monolith with an optional inference sidecar.

```mermaid
flowchart LR
  U[Browser Next.js] -->|JWT REST| A[FastAPI]
  A --> DB[(PostgreSQL or local SQLite)]
  A --> FS[(private audio files)]
  A -->|primary ASR / reasoning| M[Meta API]
  A -->|optional secondary ASR| W[Local Whisper]
  A -->|optional S2U units| C[CLARIS sidecar]
  A -->|optional TTS| T[Google / Azure / ElevenLabs]
  U -->|labelled fallback after confirmation| B[Browser speech]
```

`frontend/app/communicate/[sessionId]/page.tsx` handles record/type, review, clarification, confirm, and speak. `frontend/lib/api.ts` attaches bearer tokens. `backend/app/main.py` mounts `/api/v1` routes. `sessions.py` stores audio; `transcription.py` calls `asr_orchestration.py` and preserves transcript evidence; `reconstruction.py` retrieves approved context and calls guarded `reconstruction_service.py`; `feedback.py` creates approved messages and confirmation events; `speech.py` requires those events. `models.py` and Alembic define the data model. `inference/app.py` produces CLARIS units, not restored waveform audio.

When the user opts to keep a recording, the original audio is the strongest available record; otherwise it is request-scoped and the original transcript/evidence remains the durable record. ASR is interpretation, personal memory is user-approved context, and LLM output is a suggestion. The user's explicit confirmation is final authority. A generated candidate must never overwrite the original transcript or bypass the server speech gate.

Docker Compose starts PostgreSQL, FastAPI and Next.js by default. The internal CLARIS sidecar is opt-in under the `research` profile and remains disabled in the Gate A isolated stack because its Torch/model security and license review is incomplete. PostgreSQL/API migration and health checks passed on 2026-12-03, and the changed Linux images and authenticated synthetic browser workflow passed on 2026-12-04. Environment settings live in `backend/app/core/config.py` and `.env.example`; do not copy secrets into documentation. New audio writes follow [ADR 0002](decisions/0002-phase0-audio-lifecycle.md); historical suspect files follow the [remediation procedure](audio-consent-remediation.md).

Planned direction: strengthen existing service boundaries and transaction/consent semantics first. Add streaming, durable jobs, Redis, private object storage, and replicas only when requirements and measurements justify them. See [ADR 0001](decisions/0001-modular-monolith.md).

## Phase 1 foundation update, 2026-12-04

The modular monolith and `/api/v1` routes remain. FastAPI lifespan runs migration and active-storage consent integrity checks before service, starts the retention task, and disposes the SQLAlchemy engine on shutdown. `/healthz` reports process/provider configuration; `/readyz` checks a database connection. The request middleware assigns a server generated ID to `X-Request-Id` and the legacy `X-Trace-Id`. API errors use a stable top-level `error` envelope with a compatible `detail` field. Validation details contain field locations/types only. Application log records are JSON and exclude transcript, audio and raw provider response content.

Related DB writes in registration, confirmation, vocabulary learning and card speech share one commit. Failed dependencies roll back. ASR, reconstruction and TTS materialize owner-checked inputs, release read transactions during provider calls, and commit resulting rows afterward; TTS rechecks confirmation and ownership before recording success. This does not make provider calls transactional. Consented file upload compensates failed DB work by unlinking the new file; request-only audio is never retained. Deletion and revocation prefer privacy when file/DB operations diverge. The remaining recovery limits are in [ADR 0004](decisions/0004-phase1-boundaries-errors-transactions.md).

Configuration now distinguishes development/test/production. Production rejects SQLite, the default/short JWT secret, non-HTTPS CORS origins, missing selected cloud-TTS credentials and enabled research restoration. The existing ASR ABC/registry, reconstruction guards and TTS service dispatch remain the replaceable provider boundaries; no streaming, training queue or model lifecycle service was added in Phase 1.
