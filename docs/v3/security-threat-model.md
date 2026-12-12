# Initial security threat model

**2026-12-12 | Phase 13 update.** PostgreSQL compromise or rollback can revive credentials or deleted authority. Purge credential and ticket state before restore and reconcile durable denials. Do not accept arbitrary forwarded client addresses. Protect database access, socket and files as one trust domain. Lock timeout denies authority. Recheck on publication. Missed notifications cannot confer authorization. [Evidence and reproduction](phase13-results.md).

2026-12-12 ? [Phase 14 prioritized findings](phase14-results.md) supersede historical authentication assumptions. Trust boundaries include the JS origin, HttpOnly cookie, browser marker, worker, process registry, database and filesystem, provider response streams, proxy and backups. Account switching, stolen credentials, corrupt storage references and asynchronous revocation are separate threats. Treat the [inventory](phase14-inventory.md) and [future partner design](phases/phase-12-partner.md) as review inputs. No public release assurance.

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

## Phase 12A boundary and 12B prerequisites · 2026-12-12

The anonymous document contains reviewed public copy only. Do not interpolate user data into its template. Only the local draft uses textContent. The worker caches only the static document. Health probes contain no words. Browser settings and physical viewing on shared devices are risks. Clear the screen before handoff. The account route renders React text, stores cards through owner APIs and displays locally without granting audio permission. Confirmation creates a separate history record. Removing a card does not erase previous history. Device playback requires an authenticated server check and exact response binding. No new cloud consent or history policy. A matched request cannot prove that a person read the UI. Existing browser bearer-token risks, remote logout and granular history controls remain Phase 14 work.

### Private partner mode is blocked

Before 12B obtain explicit owner approval, finish applicable Phase 10/11 work and demonstrate Phase 14 controls. Following [OWASP authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), deny by default and check each resource on each request. Apply [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) to exclude content and credentials. Require evidence for each item.

- Owner initiates an invitation, reviews recipient identity and selects explicit scope and time limit. Require distinct authenticated partner identity and owner acceptance of a join. If justified, QR carries only a short-lived single-use opaque challenge. Test replay, guessing, misdelivery and wrong-account redemption.
- Limit access to selected, still-confirmed messages for that session. No raw inputs, history browsing, private boards, drafts, rejected proposals, speech delegation, training or default retention. Verify isolation, consent changes, provider restrictions and stale reference rejection on every delivery.
- Show active recipient, expiry and accessible end control. Test immediate server revocation on stop, expiry, logout and either account deletion, including open channels, reconnect and concurrent sends. Fail closed when status is unknown. Never queue for later sharing. Return to local writing on failure. Warn that recipients could retain what they saw.
- Audit invitation, acceptance, access decisions, termination and deletion using minimal identifiers with restricted access and retention. Test export, erasure, backup expiry, cache exclusion, log redaction, session security, TLS, abuse limits and independent privacy review. Help is a display phrase only. No automatic contact or emergency service.
