# Phase 0 repository audit

Date: 2026-12-03. Scope: local working tree at `C:\Users\RITESH YADAV\desktop\muse_voice`. Existing untracked `Microsoft/`, `pip/`, `backend/dbg_probe.py`, `frontend/tsconfig.tsbuildinfo` were preserved. Source and historical docs were inspected; automated suites and build were run. A focused confirmation-path correction followed the audit; see the build log. Live integration, browser accessibility, migration and security-tool passes remain pending.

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

1. **Browser fallback could speak text that differed from confirmed text; code path corrected, live browser proof pending.** The prior `frontend/app/communicate/[sessionId]/page.tsx` kept `approvedId` after confirmation and used mutable `edit` in its fallback. The audited correction returns `confirmed_text`/`confirmed_language` from the gated server synthesis path, uses those values for browser fallback and card speech, fails closed if confirmed text is absent, and clears local approval after edits or rejection. In-flight response version checks prevent older requests from starting speech after edit, reject or Stop. Focused API/helper tests pass; a real browser edit-after-confirm regression is still required before marking the end-to-end invariant VERIFIED. The frontend and backend need coordinated deployment because an older backend lacks these new response fields and the new frontend will stop speech rather than guess.
2. **Audio is written when `consent_stored` is false.** `api/sessions.py` calls `save_audio` then creates `AudioAsset(... consent_stored=False)`. The upload API does not take affirmative storage consent. This conflicts with the stated consent principle; storage policy and actual UI flow need reconciliation. Code-evidenced; privacy review pending.

### High

3. **The account wipe does not delete the account.** `api/settings.py::delete_all` deletes several related tables but not `User`, so the JWT subject/account and login identity remain. It also does not explicitly list `CalibrationClip` or restoration rows, relying on DB cascade semantics after bulk deletes; SQLite behavior may differ. Verify residual rows/files and define whether wipe means account deletion or data-only deletion.
4. **Some UI claims describe absent behavior.** `frontend/app/settings/page.tsx` says local phoneme weights/adaptations exist and declares calibration complete after a checkbox, without recording or training. Retention radio controls are not wired to the backend. Landing copy suggests trained acoustic adaptation and on-device processing despite server/cloud paths. Remove or clearly label claims after UX review.
5. **Production configuration is permissive.** `core/config.py` has a development JWT default and 30-day tokens; `frontend/lib/api.ts` stores tokens in localStorage; Compose publishes database credentials as fixed development values and lacks TLS. Deployment doc asks for a real secret/proxy, but startup only warns. A public deployment needs fail-closed mandatory config, token/session strategy, TLS, and secrets management.
6. **Upload validation is insufficient for hostile files.** `sessions.py` reads the entire body before `save_audio` checks 15 MB. `audio_service.validate_audio` accepts any `audio/*` MIME and duration probing returns `0.0` on decode failure. Validate decoded format and size before durable storage; bound decoding resources.
7. **Production dependency advisories need triage.** `npm audit --omit=dev --json` reported a critical `next` package entry and a high `postcss` entry against the current lockfile; the suggested `next` fix is a major upgrade. The advisory list is broad and applicability to the app has not been established. Do not claim a specific exploit path without review. The local Python venv also has two conflicts in extra packages (`datasets`/`huggingface-hub`, `sse-starlette`/`starlette`), which may not affect the pinned application install.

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

Start Docker and verify health, clean/fresh and upgrade migrations, backup/restore, and API smoke in an isolated environment. Run real browser mic/upload/review/confirmation/fallback tests. Verify current Meta and optional local ASR only with authorized credentials/models, and label unavailable cases. Run automated dependency/secret/container scans, manual accessibility checks, and targeted residual-data deletion probes. Do not call Phase 0 VERIFIED until these gaps and the critical findings are resolved or explicitly accepted for a restricted non-production scope.
