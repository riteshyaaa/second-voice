# API Reference (`/api/v1/*`)

## Local review and history

All paths below require the signed-in owner. See [local workflow](v3/decisions/0030-local-voice-review.md).

- POST `/api/v1/audio/sessions/{id}/audio` accepts optional `expected_retention_days` (1–365) alongside required storage consent. A change returns 409 RETENTION_CHANGED before storage. Transcription retains both engine candidates in evidence. `selected_candidate` identifies the source. A secondary-only result carries uncertainty. An empty recognition can return ASR_ABSTAINED.
- POST `/api/v1/reconstruction` with `local_only:true` chooses local rules even with a cloud key. Omitting it preserves the existing external consent check. The inline `review` matches GET `/api/v1/reconstruction/questions/{suggestion_id}` with questions, answers, unresolved_blockers, personal_choices, audio_url and review_revision. A choice is optional text, never acoustic evidence.
- POST to the questions URL with `/answer` appended. Send question_id, kind, optional value, draft and review_revision. A select value is an option ID. Responses include updated review fields, recorded answer, preview_status (ready, unchanged, manual or skipped) and nullable preview_text. Apply edits deliberately. Replace the revision after each answer.
- POST `/api/v1/confirmation` with suggestion_id, final_text, language and the current review_revision. Revision is optional for older clients. A mismatched revision on either write returns 409 STALE_REVIEW. Preserve the editor and refresh the review. Only approved IDs can synthesize reconstructed messages.
- GET `/api/v1/history/messages?limit=20` returns items with id, text, source, language, created_at and session_id, newest first. Pass next_before as before until null. Limit is 1–50. Results require the owner's matching confirmation binding.

## Phase 5B adaptation infrastructure

All routes require the account bearer token. `GET /api/v1/adaptation/eligibility` reports the count of saved training-permission flags and `real_training_available:false`; the count is not verified dataset eligibility or an acoustic suitability score. `GET /jobs`, `GET /jobs/{id}`, `POST /jobs/{id}/cancel`, and `GET /models` return only owner-scoped status/metadata. `DELETE /models/{id}` removes a private test artifact and is retryable; `POST /models/deactivate` selects baseline. Activation and rollback endpoints fail closed. No API returns source paths, private manifests, reference transcripts, raw logs or model bytes.

In development/test only, `POST /datasets` accepts `{train:[clip IDs],validation:[clip IDs],final_test:[clip IDs]}` and returns a revision/counts. `POST /jobs` accepts the strict versioned `TrainingConfig` defined in `app/services/adaptation.py`; `POST /jobs/{id}/execute` runs the fixed `test_only` worker. Production rejects those test operations. These endpoints do not train a model or enable personalized inference. See [Phase 5B lifecycle](v3/phase5b-lifecycle.md) for states and an example configuration.

Phase 14 replaces JWTs. Sign in again. Non-browser clients use Authorization: Bearer <opaque secret>. Browser clients must request X-SV-Browser: 1 on register and login, include credentials, and send the returned public access_token digest as X-SV-Session with the matching HttpOnly cookie. Require token_type=session before storing any marker. Use an allowed same-site frontend and an explicit Origin on cross-origin calls. POST /api/v1/auth/logout revokes this session. Expect 401 on expiry or restart, 403 for disallowed origins, 413 for excessive bodies and 429 for local limits. Passwords are limited to 72 UTF-8 bytes. See [session and stream contract](v3/phase14-results.md). POST /api/v1/account/data adds preferences, sessions, transcripts, calibration, datasets, jobs and model metadata. [Export limits and deletion](v3/phase14-inventory.md).

Phase 1 errors use
`{"error":{"code":"NOT_FOUND","message":"Resource not found","request_id":"...","retryable":false,"details":[...]},"detail":"..."}`.
`details` is optional and validation entries contain only `field` and `type`, never input values.
`detail` preserves the previous string/object contract for existing clients. HTTP status remains authoritative;
common codes distinguish authentication (401), authorization/consent (403), missing resources (404),
validation (422), rate limiting (429), provider failures (502), timeout (504) and internal errors (500).
Responses carry the server generated `X-Request-Id` and legacy `X-Trace-Id` when emitted through request middleware;
the `error.request_id` is available for internal 500 handling. No stack trace or provider response body is public.
`GET /healthz` is liveness/provider configuration and reports selected ASR artifact/runtime readiness, process-local inference-success count and circuit-open state; it never proves recognition quality. `GET /readyz` checks database connectivity and reports
whether research inference is configured. Neither endpoint proves live inference quality.

## Auth
- `POST /api/v1/auth/register {email, password, display_name}` → `{access_token}`
- `POST /api/v1/auth/login` → `{access_token}`
- `GET /api/v1/auth/me`

## Sessions & audio
- `POST /api/v1/audio/sessions {title, language}` → session
- `POST /api/v1/audio/sessions/{id}/audio?pause_tolerance_s=4` (raw supported audio bytes, `X-Audio-Storage-Consent: true`, ≤15 MB) → `{audio_id, duration_s, mime, audio_quality, rerecord_suggested}`
- `GET /api/v1/audio/sessions/{sid}/audio/{aid}` (Phase 8: replay the original recording; ownership + retention checked)

## Communication cards (Phase 9)
- `GET /api/v1/cards?category=&favorites=` (12 seeded defaults, emoji + verified native labels) · `POST /api/v1/cards` · `PATCH /api/v1/cards/{id}` · `DELETE /api/v1/cards/{id}`
- `POST /api/v1/cards/{id}/speak` requires the current owner’s exact JSON `{phrase, language}` after explicit review. Missing or stale review returns 409 for an owned card. Other owners receive 404. Selection alone must never call this endpoint.
- `POST /api/v1/cards/{id}/illustrate` → 409 `IMAGE_UNAVAILABLE` until a verified provider is wired
- `GET /api/v1/sessions` · `GET /api/v1/sessions/{id}` (full audit trail; items carry `audio_quality`)

## Audio quality (Phase 1, see `phase-1-audio-intelligence.md`)
Phase 2 accepts signature-matched, decodable WAV PCM, MP3, Ogg Vorbis and FLAC at 8–96 kHz, mono/stereo, ≤60 seconds. Raw WebM/Opus and MP4/AAC are unsupported by the server; the browser converts its recordings to WAV. Filename and MIME alone never establish format. A mismatched/corrupt container returns 415, excessive size/duration returns 413, and processing timeout returns 504. Upload bounds also apply before multipart parsing. Storage consent remains separate from request-only processing.

Every upload is assessed on decoded mono PCM. `audio_quality` retains legacy keys and adds `source_characteristics` (container, codec, source rate/channels, estimated duration and any container warning), `representation`, `dc_offset`, `background_floor_rms_estimate`, `speech_activity_fraction_estimate`, `discontinuity_count_estimate`, `measurement_basis`, and `speech_activity` with padded `regions_s`, `uncertain`, `audio_discarded:false`, method and parameters. A WAV with a four-byte RIFF length undercount and complete chunk data is repaired only in the decoding copy. Peak, RMS, clipping, duration and DC offset are measurements; SNR, floor, activity and discontinuity are estimates. `snr_db` can be null when no meaningful quiet/active contrast exists. The regions never crop submitted audio or stop recording. `pause_tolerance_s` accepts 0.2–10 seconds, defaults to 2 and only changes activity grouping. Quality advice is optional; quiet or brief speech does not require a rerecord.

## Transcription (Muse Voice Transcribe)
Phase 4 configuration may select `PRIMARY_ASR_PROVIDER=local-whisper` with a complete local CTranslate2 `LOCAL_ASR_MODEL` directory; `meta-asr` remains the default. `LOCAL_FALLBACK_ENABLED=false` by default. `SECOND_ASR_ENABLED` and `SECOND_ASR_PROVIDER` retain conditional analysis-only behavior. `ASR_TIMEOUT_S`, `ASR_MAX_CONCURRENT`, `ASR_CIRCUIT_FAILURES` and `ASR_CIRCUIT_RESET_S` bound calls. Configuration/artifact readiness does not prove inference success. See [local setup](v3/phase4-local-asr.md).

`allow_external_processing` is per-request permission for any Meta audio transfer; local recognition does not require it. A selected unsupported language returns 422 `ASR_UNSUPPORTED_LANGUAGE`, missing local artifacts/runtime return 503 `ASR_MODEL_UNAVAILABLE`, and timeout/busy/circuit/provider failures carry specific structured codes. A configured Meta key without this permission returns 403 unless the explicitly configured local fallback can run. No failed provider yields a fabricated transcript. The selected language is kept in the application record; detected language may appear in candidate evidence as a separate observation. `hinglish` uses automatic Whisper language detection and is not a validated Hinglish-quality claim.
- `POST /api/v1/transcription {audio_id, language_hint, keywords[]}` → `{transcript_id, text_original, language, provider, detection, audio_quality, rerecord_suggested, uncertainty[]}` (evidence package persisted on the transcript row)
  - 409 `ASR_FALLBACK_NO_KEY` when no `META_API_KEY` — use manual entry.
- `POST /api/v1/transcription/manual?audio_id=&language= with JSON {typed_text}` (labelled `manual-entry`; stores a `manual_entry` evidence package)
- `POST /api/v1/transcription/file?session_id=&language_hint=&pause_tolerance_s=` (multipart request-only upload + transcribe, also returns `audio_quality`; closes the upload spool)
- Stored ASR evidence includes `audio_representation` with original source, the provider-declared input representation and normalization version where known, plus explicit false segmentation/enhancement/restored-audio flags. Provider entries also label their input representation; unknown provider inputs remain `unknown`.
- Evidence now also carries source-labelled `candidates[]` with original provider text, model ID/revision when known, language, optional word timestamps, raw provider confidence or segment log probabilities, and `routing_decisions[]`. `comparison` includes word differences, missing-word groups, number/capitalized-token/negation flags. These are review prompts; no correctness probability is calibrated. The original transcript column and authorized original recording are never overwritten by secondary output.
- `POST /api/v1/transcription/compare {audio_id, language_hint, keywords[], force_secondary?}` (Phase 2) → `{primary, secondary|null, comparison{verdict: single|agree|disagree|both_empty, word_diffs[], meaning_divergence[], language_match}, evidence_package, uncertainty[]}` (Phase 3; analysis-only, not stored)

## Reconstruction (Muse Spark, evidence-first)
- Phase 6 engineering: `candidates[]` carry source labels and guard messages for review; guarded provider proposals abstain and preserve `original_text`. Lexical flags cover question form, names, pronoun/direction/refusal changes, medication context and content changes. Flags are review prompts, not correctness scores. Guard-passing alternatives and labelled deterministic fallback remain available. The Spark JSON request is capped at 32 KiB; its HTTP response is capped at 32 KiB while streaming, before JSON parsing. Output structure and completion tokens are bounded.
- `POST /reconstruction` creates a nonconfirmable `processing` suggestion row before provider work. A client disconnect cancels the in-process provider task and marks the row `cancelled`; a newer request for the same owner/transcript cancels earlier work in that server process. An older result is rejected with 409 `STALE_RECONSTRUCTION` and recorded as `superseded`. Cross-process provider cancellation and remote compute/billing termination are not proven. The browser aborts and ignores late results. Pending/cancelled/failed/superseded rows cannot be confirmed.
- `POST /api/v1/reconstruction {transcript_id, user_request}` → suggestion with `original_text, proposed_text, explanation, changed_words[], alternatives[], needs_clarification, clarification_question, abstained, meaning_risk, provider` + `context_used[]` (Phase 6) + `evidence_for[], evidence_missing[], uncertainty_reasons[]` (Phase 7; persisted on the suggestion row and shown in session history)
- `POST /api/v1/reconstruction/alternatives {transcript_id, count}`
- `POST /api/v1/reconstruction/clarify/{suggestion_id}` (Muse Wonder when routed, labelled fallback otherwise)

## Confirmation & feedback (user authority)
- Confirming an explicitly rejected `suggestion_id` returns 409 `SUGGESTION_REJECTED`; stale or otherwise nonpending suggestions return 409. Confirmation uses a conditional pending-to-accepted/edited transition, so duplicate or racing requests cannot authorize a second revision. The server derives the stored `source` from the exact final text, ignoring a client-supplied provenance label. The owner may confirm the original through `transcript_id`. The browser requires the edit-specific action when visible text differs from the proposal. Speech uses the stored exact `ApprovedMessage.final_text` and still requires the server confirmation event. No schema or migration changed.
- `POST /api/v1/confirmation {suggestion_id?, transcript_id?, final_text, language, source, save_as_learning?, force?}` → `{approved_message_id}` (Phase 8: 409 `CLARIFICATION_PENDING` while blockers stand; `force: true` overrides with audited `forced_over`)
- `GET /api/v1/reconstruction/questions/{suggestion_id}` → `{questions[{id, target, question, options[{id, label, source}], allows, severity, reason}], answers, unresolved_blockers[], audio_url}` · `POST .../answer {question_id, kind: select|type|saved_phrase|skip, value?}`
- `POST /api/v1/feedback {suggestion_id?, final_text, kind: edit|reject|accept, save?}`
- `GET /api/v1/feedback/stats` (personalization dashboard incl. Phase 5 profile + Phase 6 reuse/false-personalization metrics)

### Phase 7A streaming protocol v1

`POST /api/v1/audio/sessions/{session_id}/stream-ticket` requires the normal bearer token and owner access; it returns a 60-second purpose-scoped ticket. Connect to `WS /api/v1/audio/sessions/{session_id}/stream` with exact configured Origin and subprotocols `sv-stream-v1`, `ticket.<ticket>`. The connection returns `session_ready` with opaque `session_id`, `generation`, `event_seq`, format `pcm_s16le`, sample rate 16000, and limits. Client JSON events use `v:1`, `type`, `session_id`, and `generation`; `audio_chunk` adds increasing `seq` and base64 PCM bytes. Supported client types: `start` (`format`, `sample_rate`, `language`, `pause_tolerance_s`, `allow_external_processing`), `audio_chunk`, `pause`, `resume`, `ping`, `finalize`, `cancel`. Server types: `session_ready`, `processing_state`, `chunk_ack` (including duplicate flag), `provisional_transcript` (revision, time interval, provider/model, unconfirmed stable segments), `final_transcript` (existing transcript ID and original text), `recoverable_error`, `terminal_error`, `pong`, `cancelled`. All server events carry monotonically increasing `event_seq` and the session generation. The client rejects stale IDs/generations/event sequences.

During `finalize`, an active local provisional inference may continue until its native call releases the single model lock. The server waits up to 25 seconds; if that work does not finish, it emits a terminal `ASR_BUSY` error and the user can restart or use batch recording, typing, or the board. Cancelling a coroutine does not guarantee native computation stops. Stream tickets expire after 60 seconds and are single-use within one worker; expired replay records are pruned without clearing unexpired records. Cross-worker replay coordination remains a deployment requirement.

Maximum decoded audio is 60 seconds / 1,920,000 bytes, chunk 32,000 bytes, JSON message 45,000 bytes after receipt; idle close is 30 seconds. A chunk sequence gap is terminal; a duplicate sequence is acknowledged without adding audio. The server never trusts ownership claims in messages. Streaming audio is request-only, even when the batch storage option is selected. Finalization creates pathless audio metadata plus a transcript; reconstruction and confirmation use the existing HTTP endpoints. There is no resume token: on loss, restart and record again or use batch/typing/board. A proxy frame-size limit is required before public deployment. Native inference cancellation and cross-worker connection limits are not proven by this API.
- `GET /api/v1/learning` · `DELETE /api/v1/learning/{id}` · `GET /api/v1/learning/patterns` (Phase 5: recurring user-approved correction pairs with counts, sources, `ambiguous` flag)

## Speech · Phase 9

Under /api/v1, authenticated except the fixed public examples. Reauthenticate after upgrading. Old tokens lack the account and access-purpose binding.

- GET /speech/voices?language=hi returns candidate names and registry. GET /languages embeds the same registry under tts. Device inventory is browser-only.
- POST /speech/synthesize accepts approved_message_id, optional provider (device or configured, default configured for legacy callers), voice (cloud candidate or empty), speed (0.5–2), allow_external_processing (strict boolean, default false) and optional expected_provider (google or azure). The workspace pins the named cloud provider. Device requests use empty voice and apply controls locally. No caller text. Only en, hi and hinglish, 1–1000 nonblank characters. Confirmations include a digest covering owner, message, source IDs, source status, exact words and language. Reconfirm legacy unbound text via new review.
- POST /speech/preview uses language instead of approved_message_id. Clients must migrate from WAV or tone to JSON and render the returned fixed sample only. Extra text rejected. GET /speech/examples/{key} is a fixed device-only public catalog with no arbitrary text.
- POST /speech/authored requires final_text, language and confirm=true. This explicit vocabulary shortcut creates a durable approved account message and event. POST /cards/{id}/speak requires exact reviewed phrase and language for stale-card rejection. Both use device speech only.
- Successful synthesis returns confirmed_text, confirmed_language, fallback, provider, voice, audio_url and tts_request_id. Device fallback=true means local authorization and empty URL. Cloud returns a WAV data URI. Fixed samples carry preview=true without request ID. No-store responses. GET /speech/audio/{id} returns 410 for owned records and 404 otherwise. Repeat via a new synthesis request.
- 401 invalid session, 403 missing external permission, 404 unknown or foreign approval, 409 missing or changed confirmation, provider or voice mismatch, 413 body too large, 422 invalid request, 429 busy, 502 invalid response or provider failure, 504 timeout.
- PATCH /preferences adds tts_provider (device default or configured), tts_pitch (0.5–2), tts_volume (0–1) and validates tts_speed (0.5–2), tts_voice (120 characters maximum, empty for automatic, checked against inventory at use). No stored external permission. POST /transcription/manual now accepts typed_text in JSON. Legacy query clients should migrate immediately to keep private text out of access logs.

## Language
- `GET /api/v1/languages` · `POST /api/v1/languages/detect?text=` → `{language, confidence_note, code_switch, spans[{lang: hi|mr|en, tokens[]}], languages_present[], ambiguous, script}` (Phase 4: Devanagari lexicons + ळ decide hi-vs-mr, never script alone)
- `POST /api/v1/languages/translate {text, target}` (explicit only; original preserved) → `{original, translated, provider, guard_warnings[]}` (Phase 4: cross-script number/negation checks, advisory)

## Vocabulary & memory
- `GET /api/v1/vocabulary?language=` (Phase 4 filter) · `POST /api/v1/vocabulary` · `PATCH /api/v1/vocabulary/{id}` (Phase 5: term/language/category/status; bumps version) · `GET /api/v1/vocabulary/{id}/revisions` + `POST /api/v1/vocabulary/{id}/rollback/{rev_id}` (Phase 6) · `DELETE /api/v1/vocabulary/{id}` (entries carry `source, status, version`)
- `GET/POST /api/v1/memory` · `PATCH /api/v1/memory/{id}` (Phase 5; bumps version) · `GET /api/v1/memory/{id}/revisions` + `POST /api/v1/memory/{id}/rollback/{rev_id}` (Phase 6) · `DELETE /api/v1/memory/{id}` · `POST /api/v1/memory/export` (entries carry `source, provenance, version`)

## Preferences & account
- `GET/PATCH /api/v1/preferences`
- `POST /api/v1/account/data` (export) · `DELETE /api/v1/account/data` (full wipe)

## Evaluation
- The legacy eight-category preservation report includes `additional_discrepancies[]` and a note that its `rate` is neither meaning correctness nor a calibrated probability. `guards.passed` on `/evaluation/compare` covers all current deterministic guard messages. These outputs use text fixtures, not target-speaker evaluation.
- `GET /api/v1/evaluation/compare?reference=&hypothesis=` (WER/CER + guard report)
- `POST /api/v1/evaluation/pipeline-demo {transcript}` (4-pipeline comparison)
- `POST /api/v1/evaluation/study {speakers: {name: {train[], test[]}}}` (Phase 11 offline speaker-separated personalization study; per-speaker + overall intent WER, corruption counts, cross-speaker leakage check)
- `GET /api/v1/evaluation/interaction` (Phase 11 UX metrics from own audit trail: edits/sentence, clarification rate, median confirm seconds, TTS success rate)
# Phase 3 research dataset tools

Phase 3 adds no HTTP endpoint or schema migration. Dataset registry, private manifest validation, split/leakage checks and ASR benchmarking run offline through `backend/scripts/phase3_dataset.py` and `backend/scripts/phase3_benchmark.py`. Research corpus audio and reference transcripts are not uploaded to the application API by these tools. See [dataset registry](v3/dataset-registry.md) and [evaluation method](v3/evaluation-methodology.md).

## Phase 5A contextual personalization and optional calibration (2026-12-06)

All routes below require authentication and scope records to the current user. They do not create a training job or acoustic model. See [verification and setup](v3/phase5a-results.md) and accepted [ADR 0008](v3/decisions/0008-phase5-personalization-milestones-proposal.md).

| Route | Contract |
|---|---|
| `GET/PATCH /api/v1/preferences` | Adds `use_personalization` (default true, preserves existing contextual behavior) and `cloud_personalization` (default false). Existing `learning_enabled` controls new explicit correction saves; `use_history` separately controls approved-message context. Turning off profile use excludes all stored personalization from recognition/reconstruction without disabling baseline communication. |
| `GET /api/v1/personalization/review` | Adds `profile_schema_version`, `profile_revision` (content/permission fingerprint), `acoustic_model_trained: false`, and owned correction rows/actions. Existing vocabulary/memory/revision review remains compatible. |
| `POST /api/v1/personalization/corrections` | `{original_text, corrected_text, confirmed: true}` stores an explicitly confirmed contextual spelling pair. Both texts must be non-empty; learning and contextual use must be enabled. No audio/acoustic learning. |
| `PATCH /api/v1/personalization/corrections/{id}` | `{corrected_text, confirmed: true}` replaces the owned correction, removing stale derived learning events. No original source transcript is changed. |
| `DELETE /api/v1/personalization/corrections/{id}` | Removes the owned correction and matching derived/legacy events. Independently approved history or other entries remain separate sources. Unknown/foreign IDs return 404. |
| `POST /api/v1/evaluation/pipeline-demo` | Validated JSON `{transcript, allow_external_processing?: false}` replaces the legacy query parameter. Defaults to local text rules, even when a key exists. Cloud mode requires per-request permission; personal context additionally requires `cloud_personalization`. This is a supplied-text illustration, not a real ASR benchmark. |
| `GET /api/v1/calibration` | Returns `{samples, limit: 100, note}` for the owner, after owner-scoped source expiry cleanup. Completed saved references can be reviewed on a later visit. |
| `POST /api/v1/calibration` | `{audio_id, prompt_text?, reference_text, language: en|hi|hinglish, storage_consent: true, reference_confirmed: true, training_consent?: false}`. Uses an owned retained original uploaded through the existing storage-consented audio API. Stores SHA-256/reference confirmation and consent timestamp. Missing consent/confirmation: 403; foreign/missing recording: 404; revoked/expired: 410; duplicate checksum or 100-record limit: 409. References are limited to 500 characters; original audio limits still apply. |
| `PATCH /api/v1/calibration/{id}/training-consent` | `{granted: boolean}`. Grant rechecks ownership, source retention, checksum and confirmed reference. Withdrawal retains independently authorized storage. Never starts training. |
| `DELETE /api/v1/calibration/{id}` | Deletes the owned sample and revokes stored original/derivatives. Retryable storage failures remain visible. Separate communication transcripts/approvals are preserved. |

Calibration responses include source audio ID, reference/prompt/language, checksum, storage/training choices, timestamps, status, `research_consent: false` and `acoustic_training: not_performed`. Historical generic consent does not grant training permission. Source storage withdrawal/expiry also clears reference/prompt/checksum and training permission. Account deletion covers these records. Export includes the contextual review; it is not a training manifest or consent grant.

ASR now selects at most 20 approved hints/1,000 characters from bounded candidates using explicit keyword relevance, selected language, use count and recency. Reconstruction similarly bounds relevant context and excludes provisional/rejected/unconfirmed sources. Vocabulary/memory deletion clears its revision snapshots. Private-context preference never replaces the existing per-request permission to process audio or text externally. Original transcript and server-side confirmation contracts remain unchanged.
Cloud clarification also rebuilds a candidate from the original transcript without saved personal mappings when cloud personal-context permission is absent, even if an earlier local suggestion used that mapping.

Migration `0016_phase5a` extends existing tables only. PostgreSQL uses Alembic; existing SQLite requires the explicit migration command documented in the results. No new runtime/training dependency. Dataset preparation, training, model registry and activation endpoints are **not implemented** (future 5B); real acoustic adaptation remains blocked (5C).
## Phase 8 language boundaries

`GET /api/v1/languages` retains legacy language/script lists and adds ASR capability evidence. Accepted hints do not certify support. `POST /api/v1/languages/detect?text=...` may return `unknown` and advisory spans. `POST /api/v1/languages/translate` accepts `{text,target,allow_external_processing:false}`; Spark is used only when the flag is true and credentials exist. It returns `original`, `translated`, `provider`, `translated_available`, `guard_warnings` and target; provider failure returns 502. The local phrasebook has limited exact matches. Exact translated text needs separate confirmation before speech. `PATCH /api/v1/preferences` validates `preferred_language` (`auto` or stored code), `output_language` and `script` (`native|roman|mixed`); storage of other codes is not verified ASR support. Transcription responses include `reported_language` separately from the selected language. Source transcript text remains unchanged.
`POST /api/v1/languages/transliterate` requires authentication and `{text,target_script:"native"|"roman"}`. It returns `{original,preview,available,source_script,target_script,note}`. The local map covers only exact known Hindi spellings; any unknown word or mixed script makes the preview unavailable. It does not replace an editor or authorize speech.

## Speech processing choices

Authenticated GET /api/v1/speech/options returns default_asr and arrays asr and reasoning. Each option has id, label, model, configured and external. Configuration does not imply live readiness.

- POST /api/v1/transcription and /transcription/compare accept optional asr_provider (local-whisper, meta-asr, openai, sarvam) and enhance_audio (boolean, default false). The same options are query parameters on /transcription/file and fields on the live start message. Explicit selection uses one final recognizer even on compare. Live partials stay local.
- POST /api/v1/reconstruction accepts reasoning_provider (local-rules, meta, openai, anthropic). Local-only with an external choice returns 422. An omitted provider preserves legacy routing.
- Each cloud operation requires its own allow_external_processing. Missing permission returns 403. Missing configuration or an unavailable recognizer returns 503. Invalid model drafts can return 502. No automatic substitution for explicit choices.
- Final transcription responses include processing (applied, gain_db, reason). Transcript evidence includes source_audio_sha256 for the received audio and processing metadata. Request-only audio cannot be replayed. [Operator settings](v3/decisions/0031-speech-options.md).
