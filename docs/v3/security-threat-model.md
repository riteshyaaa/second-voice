# Initial security threat model

**2026-12-12 · Phase 11.** Treat persistent workers, restored pages, shared settings, tokens and mutable caches as separate risks. See [storage, controls and residual risks](phase11-results.md#storage-and-risks). A compromised delivery origin or local device remains outside the protection of the writing page. Keep Phase 14 mandatory.

Status: initial Phase 0 model, not a penetration test. Assets: private voice/audio, transcripts and intended messages, JWTs, vocab/history, future calibration/model/voice artifacts, provider credentials. Trust boundaries: browser ↔ API, API ↔ database/files, API ↔ external models/TTS, API ↔ optional inference sidecar, future partner/offline/worker paths.

| Threat | Current observation | Required control/evidence |
|---|---|---|
| Unauthorized speech / meaning change | Browser fallback reads mutable edit state after confirmation | Bind playback to immutable approved text; direct bypass and cancel tests |
| Cross-user reading | Routes often filter by `user_id` | Exhaustive per-resource tests, including derivatives, jobs, TTS, exports |
| Unconsented audio retention | Upload saves file while `consent_stored=false` | Explicit storage/third-party consent and deletion lifecycle |
| Token theft/reuse | 30-day JWT, localStorage, no observed revocation | Production auth/session design, rotation/revocation and XSS defense |
| Malicious upload/resource exhaustion | Body read before size check; broad `audio/*` acceptance | Request bound, content decoding/limits, timeout and malware review |
| Injection to LLM/provider | Transcripts and memory enter prompts | Separate trusted instructions/data, validation, adversarial tests |
| Secrets and transport | Dev secret fallback, fixed Compose DB password, TLS external | Fail-closed prod config, secret store, TLS and proxy verification |
| Dependency compromise | npm audit reports critical Next and high PostCSS package entries | Triage reachability and upgrade compatibility; scan images and Python locks |
| Sensitive telemetry | Trace IDs exist, no telemetry policy yet | No raw audio/transcript/PII in logs, metrics or error tracking |
| Data deletion gaps | Wipe leaves User row; dependent cleanup unclear | Residual DB/file/cache/backup tests and retention disclosure |

Future streaming, Redis, partner sharing, offline caches and personal models add new trust boundaries; update this model before implementation. Review applicable legal obligations before public use, without asserting compliance from feature presence.
