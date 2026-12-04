# Phase 0 repository audit

Date: 2026-12-03. Scope: local working tree at `C:\Users\RITESH YADAV\desktop\muse_voice`. Existing untracked `Microsoft/`, `pip/`, `backend/dbg_probe.py`, `frontend/tsconfig.tsbuildinfo` were preserved. The original audit matrix below is historical and superseded where the dated Phase 0 updates or [baseline](baseline-evaluation.md) say so; it was not rerun in full.

**Gate A closure, 2026-12-04:** The owner accepted [ADR 0003](decisions/0003-readiness-gates-proposal.md). Direct Playwright Core resolved the prior browser-bridge `Buffer` blocker; authenticated Next 16 checks passed 9/9 on both isolated local and updated Linux images, with synthetic audio and a speech spy. Docker image builds, isolated PostgreSQL head `f140e919def2`, runtime versions, `pip check`, health/connectivity and default-disabled inference passed. Phase 0 is **VERIFIED FOR ENGINEERING DEVELOPMENT**, while target-speaker effectiveness (Gate B) and live provider, physical device, comprehensive accessibility, operational backup/recovery and release security (Gate C) are unverified. The earlier closure paragraph below records the state before this accepted decision; no full audit was repeated.

## Focused closure update, 2026-12-04

The old Next/PostCSS and Starlette package findings were corrected with Next 16.5.0, PostCSS 8.5.34/8.5.23 and FastAPI 0.165.1/Starlette 1.10.0 in both backend and inference manifests. A clean backend install passed `pip check` and 162 tests (1 Windows symlink skip); a separate clean inference install passed `pip check` without a live model run. Frontend 36 tests, Next 16 production build, production npm audit with zero findings and bounded headless Chromium route rendering passed. The full development npm audit still has six findings; backend JWT/ecdsa and research Torch advisories remain. The Torch service is opt-in through Compose `research` profile. The old mixed root `.venv` conflicts were caused by extra packages and were not treated as application dependency failures. See [security triage](security-advisory-triage.md).

A restored legacy database could silently revive old false-consent path references. API startup now refuses those references before serving; the restricted database-only backup still has 14 historical paths but no corresponding files and is ACL-restricted to owner/SYSTEM/Administrators. Its expiry requires an owner decision. The earlier gate proposal has since been accepted as recorded above. Physical-device, live-provider, manual assistive-technology and target-speaker evidence remain unverified.

## Dated update, 2026-12-04

- **Historical privacy remediation:** The owner authorized the reviewed 14-row plan. The utility removed all 14 identified files, cleared all 14 paths, returned zero failures, and an independent backup comparison verified unchanged user/transcript counts. See [remediation evidence](audio-consent-remediation.md). The older text below describes the pre-execution state.
- **Account deletion:** The account endpoint now explicitly removes owner-scoped rows including User, CalibrationClip and RestorationJob, deletes owned audio/derivative/TTS paths under a safe root, blocks shared other-user paths, and lets a file failure be retried. Cross-user and partial-failure tests passed. The deleted token returns 401. Active storage is covered; external backups/replicas need policy and inventory.
- **Hostile upload:** Pure ASGI middleware limits actual raw/multipart body bytes, read time, concurrent uploads and processing time before Starlette spools files. Multipart count/field checks, 60-second audio and bounded decoding reject malformed or excessive input. Focused tests passed. A reverse proxy must also cap body size, request rate, idle time and worker concurrency; Starlette advisories were subsequently corrected in the focused closure update above.
- **Accessibility and truthful copy:** Settings no longer presents inactive retention radios, fake weight reset or a false calibration completion. Browser checks found labelled controls and visible focus; a 375 px workspace overflow was fixed and rechecked. Manual screen-reader, contrast measurement, zoom and physical-user checks remain. See [checklist](phase0-manual-verification.md).
- **Security:** The first pass updated multipart/JWT and DNS dependencies. The later focused closure update resolved the Next/PostCSS/Starlette package findings; remaining JWT/dev-tool/Torch and deployment risks are in [triage](security-advisory-triage.md). No live provider key is configured in the backend runtime.

## Phase 0 corrective audit, 2026-12-03

- **Audio root cause:** Both the raw upload and multipart transcription routes wrote durable files and let `AudioAsset.consent_stored` default to false. The browser took the raw route even when its keep-audio choice was false; typing uploaded a fabricated one-byte WAV. This was durable storage with incorrect metadata, not merely request-scoped processing. The new raw route requires explicit storage permission; the default transcription route is transient, closes multipart upload on success/failure/cancel, and stores only metadata plus transcript. Manual typing has no fake audio. Revocation and retention cleanup remove originals and derivatives. TTS output files are temporary. See [ADR 0002](decisions/0002-phase0-audio-lifecycle.md).
- **Historical exposure (pre-execution):** A read-only inventory found 14 false-consent rows with 14 existing files in `backend/secondvoice.db`; none in the root SQLite database. The 2026-12-04 authorized remediation above supersedes this inventory.
- **Speech safety:** Chromium synthetic-input workflow covered typing, reconstruction, edit, reject, confirmation, browser fallback, stop and board speech. A spy observed zero speech for unconfirmed/rejected text and only the server-confirmed edited text after confirmation. Physical microphone and audible playback were not checked.
- **Database:** Docker engine 29.9.2 and isolated PostgreSQL 16.15 were available. Fresh migration and supported predecessor upgrade reached `f140e919def2`, `alembic check` found no drift, copied database restored at that revision, and an invalid revision made startup exit 1 without table creation or stamping. The unsafe fallback was removed in Phase 0 because it prevented credible migration verification.
- **Provider/error paths:** No Meta, Whisper, CLARIS or cloud TTS inference was performed. The browser observed missing-key ASR 409 and a simulated network interruption with preserved original text and board access. Simulated ASR/TTS provider failures and cancellation have focused tests. Configured cloud paths now require separate per-request permission. Labelled deterministic reconstruction and browser TTS remain available; neither is live model proof.
- **Remaining high risks:** Backup/replica expiration and physical-device/screen-reader/target-user evidence remain open. The Next and Starlette package findings were later corrected; release remains blocked for the other documented security and evidence gaps. Phase 0 stays IN PROGRESS.

## Verification matrix

| Area | Code or historical evidence | Current verification and gap |
|---|---|---|
| Architecture/API | `backend/app/main.py` mounts auth, sessions, transcription, reconstruction, language, memory, feedback, speech, settings, evaluation, cards, restoration. API client paths mostly match. | Unit/API suite passes; disposable local API health 200 and OpenAPI 56 paths/64 operations. Formal client-contract diff pending. |
| Auth/authorization | JWT bearer dependency and owner-filtered queries in most API routes; bcrypt. | Cross-user tests pass in suite; production token lifetime/revocation and destructive export/deletion semantics need audit. |
| Audio | 15 MB limit, MIME allowlist logic, local file storage, quality assessment, derivative lineage. | No real microphone/browser upload here; MIME is trusted too broadly, body is read before size rejection. |
| AI | Meta ASR/Spark/Wonder adapters, conditional Whisper, guard/uncertainty/personalization code. | Mock/offline tests pass; historical live results exist, but current credentials/provider contracts were not tested. |
| Database | SQLAlchemy models and Alembic 0001–0015; startup upgrades PostgreSQL and create_all for local SQLite. | Alembic metadata reports `f140e919def2 (head)`; fresh local SQLite API startup passed; PostgreSQL migration/upgrade pending Docker. |
| Frontend/accessibility | Workshop and board implement large controls and typing path; settings include font/contrast/motion UI. | Vitest/build pass; manual keyboard/screen-reader/mobile/WCAG audit pending; some controls are decorative or misleading. |
| Deployment | Compose declares PostgreSQL/API/inference/frontend, health checks and volumes. | `docker compose config --quiet` passed; `docker compose ps` failed because Docker Desktop Linux engine pipe is absent; no fresh container health proof. |
| Tests | 23 backend `test_*.py` modules and 7 frontend test files; `backend/tests/conftest.py` also configures the suite. | The initial run passed 133 backend and 32 frontend tests; TypeScript and Next production build passed before the focused speech fix. Post-fix focused checks are in the baseline report. Test mix includes mocks; live E2E coverage is not established. |

## Prioritized findings

### Critical

1. **Browser fallback previously used mutable edit text; corrected and checked with Chromium synthetic input.** The server now returns confirmed text/language and the browser uses only those values. Editing/rejection clears approval; in-flight response version checks prevent stale speech. The browser spy observed no unconfirmed utterance and the confirmed edited string exactly. Physical device speech and manual accessibility remain unverified. Coordinated frontend/backend deployment remains necessary.
2. **Audio was written with `consent_stored=false`; new writes and identified legacy files corrected.** Root cause, transient-vs-durable distinction, cleanup and test results are in the corrective audit and dated update above. Backup/replica scope remains an operational check.

### High

3. **Account wipe previously retained identity; corrected in Phase 0.** `api/settings.py::delete_all` now deletes the User and explicitly covers CalibrationClip/restoration rows with owner checks and file cleanup. Cross-user and retry tests passed; external backups/replicas remain outside active-storage proof.
4. **Some UI claims describe absent behavior.** `frontend/app/settings/page.tsx` says local phoneme weights/adaptations exist and declares calibration complete after a checkbox, without recording or training. Retention radio controls are not wired to the backend. Landing copy suggests trained acoustic adaptation and on-device processing despite server/cloud paths. Remove or clearly label claims after UX review.
5. **Production configuration is permissive.** `core/config.py` has a development JWT default and 30-day tokens; `frontend/lib/api.ts` stores tokens in localStorage; Compose publishes database credentials as fixed development values and lacks TLS. Deployment doc asks for a real secret/proxy, but startup only warns. A public deployment needs fail-closed mandatory config, token/session strategy, TLS, and secrets management.
6. **Hostile-upload bounds were added; infrastructure verification remains.** The request middleware checks streamed bytes rather than trusting Content-Length and caps concurrency/deadlines. Both routes validate decoded audio before persistence; multipart field/file limits and bounded decoding have tests. Shared reverse-proxy limits need deployment evidence; patched Starlette was installed in the later closure update.
7. **Package security follow-up remains.** The dated [triage](security-advisory-triage.md) records the corrected Next/PostCSS/Starlette stack and clean installs. Dev-tool, JWT/ecdsa and optional Torch findings remain with reachability limits and release decisions. The mixed local Python environment has extra packages; the declared backend install is clean.

### Medium

8. **Current language claims diverge.** `core/config.py::SUPPORTED_LANGUAGES` lists ten codes; README/product copy mainly support English/Hindi/Hinglish, and TTS voice selection falls back to English for unrecognized language. Restrict advertised languages to measured support and make unsupported behavior explicit.
9. **Operational primitives are single-process.** Auth and route rate limits use process memory; no distributed job system, Redis, readiness dependency checks, metrics, or public TLS setup is present. Multi-replica/availability claims require Phase 13/16 evidence.
10. **CLARIS status may be stale.** The Nov 2026 note says vocoder checkpoint unavailable. The [upstream CLARIS repository](https://github.com/Yash-Kumar-tech/CLARIS-Inference) currently documents vocoder assets; actual checkpoint availability, license, compatibility, and performance require fresh verification before changing the app's evidence-only claim. No waveform capability is claimed here.
11. **Documentation counts and diagrams drift.** `docs/testing.md` says 90 backend tests; README says about 133/26 while current runs are 133/32. The original architecture diagram predates derivative/calibration/restoration tables. Keep historical docs, but point new sessions to this dated v3 snapshot.

### Low

12. The four pre-existing untracked artifacts listed above are outside normal source scope; do not delete without ownership review. Several empty `__init__.py` files and inline API/service logic exist, but avoid refactoring them without a concrete need.

## External-provider verification

The previously consulted [Meta model pages](https://ai.meta.com/tools/muse/) identify Muse Spark 1.3, Wonder, Image and Voice Transcribe. That confirms product names, **not** this repository's exact model IDs, endpoint paths, request/response schemas, access rights or pricing. Historical `docs/model-integrations.md` and `docs/validation-report.md` record earlier live probes; current contracts remain unverified in this session. The [CLARIS upstream repository](https://github.com/Yash-Kumar-tech/CLARIS-Inference) is research software; its present assets and license must be checked independently before production use.

## Pending Phase 0 checks

The owner-authorized legacy remediation, account deletion and hostile-upload engineering checks are complete in active local storage. Test physical microphone and audible playback, current provider paths with authorized access, manual assistive technology, backup/replica expiration, and compatible security updates. Isolated Docker migration, restore and synthetic browser checks are complete. Do not call Phase 0 VERIFIED while the remaining mandatory evidence is incomplete.
