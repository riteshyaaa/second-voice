# API Reference (`/api/v1/*`)

Auth: `Authorization: Bearer <JWT>`. Phase 1 errors use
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
- `POST /api/v1/cards/{id}/speak` (tap IS the confirmation → standard synthesis path, gate intact)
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
- `POST /api/v1/transcription/manual?audio_id=&manual_transcript=&language=` (labelled `manual-entry`; stores a `manual_entry` evidence package)
- `POST /api/v1/transcription/file?session_id=&language_hint=&pause_tolerance_s=` (multipart request-only upload + transcribe, also returns `audio_quality`; closes the upload spool)
- Stored ASR evidence includes `audio_representation` with original source, the provider-declared input representation and normalization version where known, plus explicit false segmentation/enhancement/restored-audio flags. Provider entries also label their input representation; unknown provider inputs remain `unknown`.
- Evidence now also carries source-labelled `candidates[]` with original provider text, model ID/revision when known, language, optional word timestamps, raw provider confidence or segment log probabilities, and `routing_decisions[]`. `comparison` includes word differences, missing-word groups, number/capitalized-token/negation flags. These are review prompts; no correctness probability is calibrated. The original transcript column and authorized original recording are never overwritten by secondary output.
- `POST /api/v1/transcription/compare {audio_id, language_hint, keywords[], force_secondary?}` (Phase 2) → `{primary, secondary|null, comparison{verdict: single|agree|disagree|both_empty, word_diffs[], meaning_divergence[], language_match}, evidence_package, uncertainty[]}` (Phase 3; analysis-only, not stored)

## Reconstruction (Muse Spark, evidence-first)
- `POST /api/v1/reconstruction {transcript_id, user_request}` → suggestion with `original_text, proposed_text, explanation, changed_words[], alternatives[], needs_clarification, clarification_question, abstained, meaning_risk, provider` + `context_used[]` (Phase 6) + `evidence_for[], evidence_missing[], uncertainty_reasons[]` (Phase 7; persisted on the suggestion row and shown in session history)
- `POST /api/v1/reconstruction/alternatives {transcript_id, count}`
- `POST /api/v1/reconstruction/clarify/{suggestion_id}` (Muse Wonder when routed, labelled fallback otherwise)

## Confirmation & feedback (user authority)
- `POST /api/v1/confirmation {suggestion_id?, transcript_id?, final_text, language, source, save_as_learning?, force?}` → `{approved_message_id}` (Phase 8: 409 `CLARIFICATION_PENDING` while blockers stand; `force: true` overrides with audited `forced_over`)
- `GET /api/v1/reconstruction/questions/{suggestion_id}` → `{questions[{id, target, question, options[{id, label, source}], allows, severity, reason}], answers, unresolved_blockers[], audio_url}` · `POST .../answer {question_id, kind: select|type|saved_phrase|skip, value?}`
- `POST /api/v1/feedback {suggestion_id?, final_text, kind: edit|reject|accept, save?}`
- `GET /api/v1/feedback/stats` (personalization dashboard incl. Phase 5 profile + Phase 6 reuse/false-personalization metrics)
- `GET /api/v1/learning` · `DELETE /api/v1/learning/{id}` · `GET /api/v1/learning/patterns` (Phase 5: recurring user-approved correction pairs with counts, sources, `ambiguous` flag)

## Speech (confirmed text ONLY)
- `GET /api/v1/speech/voices?language=`
- `POST /api/v1/speech/synthesize {approved_message_id, voice?, speed?}` → `{audio_url, provider, fallback}`
  - 409 `UNCONFIRMED` if no confirmation row — the server-side gate.
  - 409 `VOICE_UNSUPPORTED` with `supported_voices` list.
- `GET /api/v1/speech/audio/{tts_id}` (WAV)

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
- `GET /api/v1/evaluation/compare?reference=&hypothesis=` (WER/CER + guard report)
- `POST /api/v1/evaluation/pipeline-demo {transcript}` (4-pipeline comparison)
- `POST /api/v1/evaluation/study {speakers: {name: {train[], test[]}}}` (Phase 11 offline speaker-separated personalization study; per-speaker + overall intent WER, corruption counts, cross-speaker leakage check)
- `GET /api/v1/evaluation/interaction` (Phase 11 UX metrics from own audit trail: edits/sentence, clarification rate, median confirm seconds, TTS success rate)
# Phase 3 research dataset tools

Phase 3 adds no HTTP endpoint or schema migration. Dataset registry, private manifest validation, split/leakage checks and ASR benchmarking run offline through `backend/scripts/phase3_dataset.py` and `backend/scripts/phase3_benchmark.py`. Research corpus audio and reference transcripts are not uploaded to the application API by these tools. See [dataset registry](v3/dataset-registry.md) and [evaluation method](v3/evaluation-methodology.md).
