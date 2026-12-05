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

## Phase 2 audio path, 2026-12-04

The browser's MediaRecorder captures until the user stops or cancels. Its AudioContext converts the result to mono 16 kHz PCM WAV, choosing a stronger channel when stereo averaging would nearly cancel the signal. Cancellation stops tracks, meter and timer and sends no upload. The raw endpoint requires storage consent; the multipart endpoint processes request-only audio. The existing upload middleware bounds bytes, admission and concurrency before parsing. Both routes verify signature, declared container, codec metadata, source rate/channels/duration and WAV chunk completeness. A bounded decoder yields mono PCM; quality analysis records measurements and estimates, with conservative pause-aware activity regions that never cut the audio. ASR still receives the complete submitted recording.

The original `AudioAsset` keeps authorized bytes. A WAV with a four-byte RIFF undercount and complete chunk data is repaired only in a decoding copy, with a source warning. The existing `AudioDerivative` stores normalized PCM with source ID, method/version, configuration, warning, creation time, quality and duration/RMS/clipping comparison. Typed ASR evidence names the original source, each provider's declared input representation and any normalization version; segmented, enhanced and restored waveform use is explicitly false in the routine path. No gain, denoising, filter or restored waveform is selected for routine ASR. Missing/failed derivatives leave the original route available. Derivatives inherit source consent, retention, revocation, deletion and ownership checks. No schema or infrastructure change was introduced. [ADR 0005](decisions/0005-phase2-conservative-audio-processing.md) records limits and alternatives; [evaluation](audio-evaluation-phase2.md) distinguishes synthetic processing checks from target-speaker evidence.

## Phase 3 research evaluation path, 2026-12-05

The offline `backend/app/research/phase3.py` and `backend/scripts/phase3_*.py` tools do not mount an API route, write user database rows, or run in the default service. A public JSON registry records candidate dataset terms with fail-closed permission flags. Authorized research audio, JSONL manifests, derivatives and sample-level reports stay in private storage outside the checkout; Git and root Docker context omit the expected restricted directories. The manifest validator calls the existing Phase 2 audio probe and optional normalizer. A separate private normalized derivative records a source checksum and processing version while the original remains unchanged. Deterministic speaker/session/utterance split checks prevent known leakage modes. A provider-independent runner accepts one pre-existing local provider, records model/config/runtime metadata, and keeps per-sample text private; its public projection contains aggregates only. The app's consented `AudioAsset` lifecycle is not reused as a research-dataset consent substitute: dataset terms control research files, and user audio remains under ADR 0002. [ADR 0006](decisions/0006-phase3-private-dataset-evaluation.md) records the boundary. Gate B remains unverified.
