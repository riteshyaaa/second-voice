# Current architecture: observed v3 Phase 0 baseline

**2026-12-29.** [ADR 0035](decisions/0035-recording-commands.md) adds opt-in recording commands. The loopback option sends short PCM phrases to authenticated POST `/api/v1/speech/command` for local Whisper only. The API returns a command or null without writing audio or transcription records. Browser recognition is a separate choice. Final commands dispatch existing capture actions. Browser service consent is independent of the audio and text provider permissions.

**2026-12-29.** [ADR 0034](decisions/0034-workshop-navigation.md) moves workshop ownership to the shared layout. The current session keeps its recorder, live socket, requests and review state during signed-in navigation. Only the activity controls render outside Communicate.

**2026-12-29.** [ADR 0033](decisions/0033-communication-trials.md) adds optional `check_short` to batch transcription. With explicit Meta selection and external processing consent, a short or empty reading can request a local Whisper comparison. Stored evidence feeds reconstruction. Matched spelling corrections enter the review revision. Word changes and unsaved batch replay stay in the browser until confirmed or cleared. The research CLI uses private inputs outside application storage.

**2026-12-28.** [Local voice review](decisions/0030-local-voice-review.md) starts the same API on loopback with a dedicated SQLite profile and local CPU recognizer. The review response combines current personal choices, content-bound answers and a revision. Clarification only proposes edits. Confirmation checks the active suggestion and binds exact text. History pages read those bindings. No new database tables.

**2026-12-14.** [Private benchmark inputs](preview/publication.md) stay outside source, Docker build contexts and runtime images. Only authorized local probes access them separately.

**2026-12-13 · Phase 20A.** [Current local topology and sequence](preview/architecture.md). Earlier baseline sections describe historical configurations. No runtime or schema change.

**2026-12-13 | Phase 17 hardening.** Login identity is rechecked at SQLAlchemy commit for local SQLite as well as shared PG. PG retains its transaction lock and deletion retry path. Fixed previews explicitly check the same fence after rendering. LiveRecorder accepts one generation per instance, filters stale and out-of-state transcripts, and preserves failure during an overloaded flush. Reconnection uses a fresh recorder and ticket. No schema, inference, consent or speech confirmation changes. [Test boundaries](phase17-verification.md#hardening-assessment).

## Phase 17 local engineering | 2026-12-13

[ADR 0024](decisions/0024-phase17-engineering.md). PostgreSQL replicas derive a lease token from the authenticated session key, numeric communication session and random stream generation. POST /api/v1/audio/sessions/{session_id}/stream-cancel accepts a JSON generation from session_ready. Same login required. Owner and binding scoped DELETE of stream and recording leases in one transaction fences subsequent publication under the existing share lock. Returns lease_released on success, 404 for absent or mismatched leases and 409 on single-process SQLite. It cannot undo committed rows or stop native CPU work. Peers detect loss on authorization or heartbeat. Browser still uses in-band cancel. Restart all replicas together after draining old generations.

SV_ASR_PRELOAD=1 initializes the pinned worker before readiness, default off. Loaded and verified remain separate. Later partials allow a 250 ms finalize signal to supersede dispatch. Full PCM and final evidence paths stay intact. Worker checks disconnect and timeout again on completion. [Measured boundaries](phase17-results.md).

**2026-12-12 | Phase 13 update.** PostgreSQL mode supersedes the historical single-process description for the tested paths. SQLite retains single-worker development semantics. See the linked inventory for durable state, transient coordination, private request data, model ownership and shutdown limits. [Evidence and reproduction](phase13-results.md).

2026-12-12 ? [Phase 14 authentication and lifecycle](phase14-results.md) supersedes historical JWT and SQLite initialization descriptions. One API process owns opaque sessions and tickets. The browser uses a cookie plus a public session marker. No new service or private offline data store.

**Phase 11 addition, 2026-12-12.** Production Next registers a root worker. The public /write route bypasses authenticated layouts and uses only public phrases and in-memory text. Its credential-free health probe cannot authorize account functions. FastAPI responses use no-store. [Mode matrix and storage inventory](phase11-results.md) distinguish browser writing, backend inference and cloud access.

This is an inventory of present code, not a target design. The table records the initial audit; the Phase 0 corrective update below supersedes its pending Docker/browser statements. See [system design](system-design.md) and [repository audit](repository-audit.md).

**2026-12-04 package and deployment update:** The current frontend is Next **16.5.0** with React 18.3.1 and direct PostCSS 8.5.34; backend and optional inference now use FastAPI **0.165.1** / Starlette **1.10.0** in separate dependency environments. The default Compose stack includes DB, backend and frontend; the Torch/CLARIS inference sidecar is opt-in under the `research` profile due unresolved advisories and model/license checks. Backend startup also checks for non-consented retained audio references and fails closed on a restored legacy database. The table below records the older audit versions; current validation is in [baseline](baseline-evaluation.md).

**Gate A current validation:** The Next 16 authenticated workflow passed 9/9 synthetic browser checks on both local and newly built Linux images. The isolated container stack had healthy PostgreSQL, Alembic head `f140e919def2`, working frontend/backend HTTP and no inference service by default. This establishes an engineering baseline only; physical, live-provider and effectiveness behavior remains unverified.

**Phase 1 update, 2026-12-04:** The observed architecture now has the error envelope, request correlation, production settings guard, lifespan/readiness, JSON application logging, atomic related row writes and released read transactions around selected provider calls described in [ADR 0004](decisions/0004-phase1-boundaries-errors-transactions.md). The historical table below remains the original Phase 0 inventory; its older package versions and pending-browser language are superseded by the dated updates above and [Phase 1 evidence](phases/phase-01-foundation.md).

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
# Phase 6 hardening addendum, 2026-12-06

Reconstruction now records a `processing` suggestion before inference. The existing transcript row remains original evidence; suggestion rows distinguish pending, cancelled, superseded and failed work, and `ApprovedMessage` plus `ConfirmationEvent` record the exact confirmed speech authorization. A same-process owner/transcript task registry cancels older provider coroutines, while the persisted suggestion ordering rejects stale results across workers. Client disconnect monitoring cancels the server task; HTTPX closes its streamed response on cooperative cancellation. Native or remote provider computation and billing are not proven stopped. The Spark transport caps response bytes while streaming, and the service validates its structure before use. The speech route still loads the exact owner-approved message and confirmation event.

This reuses the existing owner joins, consent preferences, approved context retrieval, ASR evidence, clarification, typed message and board paths. No new table, queue, streaming protocol or Phase 7 subsystem was introduced. Provider task cancellation is per process; database row ordering is the cross-process stale-result barrier. A separate editable draft revision journal remains open design debt if later workflows need durable preconfirmation edits.
## Phase 8 architecture update, 2026-12-06

The existing ASR registry exposes accepted hints and capability evidence; transcription keeps reported utterance language distinct from user selection. `language_service` returns unknown lexical states and a separate NFC/whitespace display/model policy. Phase 3 scoring retains its own policy. Explicit translation is a permissioned request into an editable draft. Browser recognition, advisory script and confirmed speech choices are separate; the server confirmation event still authorizes exact speech text. No migration, provider, model or infrastructure was added. See [ADR 0015](decisions/0015-phase8-language-evidence-and-consent.md).

## Phase 9 speech update · 2026-12-12

This supersedes the baseline speech row. [ADR 0016](decisions/0016-phase9-speech.md) adds purpose and account-bound authentication, exact event binding and single-controller browser playback. [Provider inventory](tts-capabilities.md) lists local device selection and optional consented Google/Azure batch paths. No placeholder, retained playback or automatic cloud failover. [API](../api.md) and [results](phase9-results.md) record migration and limits.

## Phase 10 client · 2026-12-12

The shared layout uses semantic Tailwind colors, local system font fallbacks, skip navigation and a native settings dialog. No remote font stylesheet is required. The Header restores account display choices through preferences. Four validated browser layout values are separate from authentication and contain no messages. The workspace retains Recorder, LiveRecorder, review and playback services. Typed Show message is ephemeral component state. Explicit typed speech uses the authored endpoint with an exact response check. Board selection uses the existing card contract. Generated text still requires a bound approval. See [design](accessibility-guidelines.md) and [results](phase10-results.md).

## Phase 12A · 2026-12-12

[ADR 0019](decisions/0019-phase12a-boards.md) separates the static bilingual /write document from account /board. Native controls compose a local draft and explicitly display it. Existing cards and workspace favorites require separate review before POST /cards/{id}/speak. No partner or synchronization service. See the [boundary](security-threat-model.md#phase-12a-boundary-and-12b-prerequisites--2026-12-12).

## Phase 15A | 2026-12-12

The offline Python [lifecycle tool](phase15-runbook.md) reads a code-pinned CT2 bundle or owner-filtered adaptation rows and files. Synthetic reports stay separate from private storage. No API, worker, runtime selector, DB schema, training or speech changes. The distributed worker still checks model.bin at startup. Offline checks cover the three companion files too. Private publication uses exclusive staging and atomic hard links. Uncertain commits leave files for review.

## Local observability | 2026-12-12

[Monitoring architecture](monitoring-architecture.md) extends existing request IDs, PostgreSQL coordination and isolated CPU worker with bounded process aggregates, a ticket-scoped join, protected /ops and a terminal dashboard. /livez separates process availability from DB readiness. The public provider hints remain for offline clients. Detailed counters require operator access. No telemetry tables, training, promotion or production collector. See [operating limits](phase16-results.md).

## Phase 18A | 2026-12-13

The Phase 13 staging overlay adds a standalone web service and non-root nginx edge on loopback. Only the proxy reaches both the edge and internal networks. Two single-process production-mode APIs share private audio, a read-only socket mount and PostgreSQL coordination. The worker has no network or DB credentials. The migration job holds a PostgreSQL advisory lock. Production API startup checks the Alembic head. [Evidence](phase18-results.md).

### Phase 18A focused hardening | 2026-12-13

The hardened overlay uses local postgres and nginx image targets, UID 70 for new database volumes, non-root API and worker, and explicit non-creating read-only baseline mounts. Production deployment is still unauthorized. [Current evidence](phase18-results.md).

## Speech choices · 2026-12-28

The workshop reads an authenticated configuration catalog. Batch, retry and live final processing converge on transcription and ASR orchestration. Optional gain runs on the normalized recognition copy. Local spelling hints are recomputed from approved corrections. Text adapters receive transcript evidence and separately authorized context. Existing review and confirmation remain mandatory for speech. See [ADR 0031](decisions/0031-speech-options.md).


### 2026-12-30 · Local Hindi recognition (ADR 0036)

The optional local-tinyasr provider sends 16 kHz mono PCM to an isolated Node WebAssembly worker. It returns Hindi word timestamps and no confidence score. The local launcher discovers the verified assets in models/tinyasr. The API also accepts explicit local-whisper for Hindi comparisons.
