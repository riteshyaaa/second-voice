# Baseline evaluation (Phase 0)

Date: 2026-12-03. This report separates **checks run now** from **archived inference measurements**. No physical microphone, Meta, Google TTS or CLARIS inference was executed. Browser recording used synthetic oscillator audio. All speech clips in the archived ASR benchmark are typical FLEURS speech, not dysarthric speech. They establish an engineering comparison only.

## Gate A final verification, 2026-12-04

| Check | Actual result | Limit |
|---|---|---|
| Direct Playwright Core/Chromium against isolated local Next 16.5.0 frontend + FastAPI/SQLite | **9/9 browser workflow checks passed**: registration/login, authenticated workspace, simulated MediaRecorder upload, missing-key ASR 409 with no stored audio, typed manual transcript, labelled reconstruction with original preserved, reject/edit/confirm, locked speech before and after edit, confirmed speech invocation and Stop, consented storage/revocation, board fallback, logout/protected route. | Synthetic Chromium microphone and speech invocation spy only; no physical microphone, audible output, real ASR or live TTS. The earlier Webcmd `Buffer` transport failure was bypassed using Playwright Core directly; it was not an application error. Disposable test accounts/data only. |
| Same focused browser script against newly built isolated Docker images and PostgreSQL | **9/9 passed** after response filter accounted for `localhost` vs `127.0.0.1` host aliases. | No live provider; frontend image was built with default `localhost:8000` API URL. Two earlier test attempts failed only because the test collector filtered on the wrong hostname, not because the app workflow failed. |
| Focused clean-backend `pytest -q tests/test_confirmation_gate.py tests/test_audio_consent.py` | **14 passed**, 6 deprecation warnings. Direct existing-message-without-confirmation returns `409 UNCONFIRMED`; consent and cleanup cases remain covered. | No live model. FastAPI `on_event` deprecation is future engineering debt. |
| `docker compose build backend frontend`; isolated `svgatea` db plus backend/frontend images | Both images built with dependency installation; PostgreSQL **healthy**, Alembic revision **`f140e919def2`**, backend Python **3.12.16**, frontend Node **v24.23.0**, backend `pip check` **no broken requirements**; host backend/frontend HTTP **200**, frontend-container-to-backend HTTP **200**. Default Compose service list is db/backend/frontend; inference absent. A subsequent frontend build after adding `.dockerignore` also passed. | Isolated test volume retained; no existing volume/database removed. The previous fresh/predecessor migration and restore experiments were reused, not repeated. Reverse-proxy limits, public deployment and production recovery remain unverified. |
| Gate A evaluation under accepted ADR 0003 | **VERIFIED FOR ENGINEERING DEVELOPMENT**; Phase 1 prerequisite satisfied. | Gates B/C **NOT VERIFIED**. Backup expiry pending owner decision. Live provider, physical device, comprehensive accessibility, target speakers, production security/reliability and real users remain mandatory at their assigned phases. |

The reusable browser check is `frontend/tests/phase0-gate-a-browser.cjs`. Install `playwright-core` in an isolated OS Temp prefix, set `PLAYWRIGHT_CORE_PATH` to that package directory and `CHROMIUM_PATH` to a local Chromium executable, then set `GATE_A_FRONTEND_URL` and `GATE_A_BACKEND_URL` to loopback test services and run `node frontend/tests/phase0-gate-a-browser.cjs`. The script creates disposable test credentials, uses Chromium's synthetic microphone flags, records only named check outcomes, and never needs live provider secrets. It is not a physical-device test. The isolated `svgatea` service containers were stopped after verification; its test PostgreSQL volume was retained, and no existing project volume was removed.

## Phase 0 blocker follow-up, 2026-12-04

| Check | Actual result | Limit |
|---|---|---|
| Reviewed 14-row remediation dry-run; explicit owner-authorized execution; independent `--verify-backup` comparison | **14 files removed; 14 row paths cleared; 0 failures; verified true; 0 remaining false-consent paths.** Users **5→5**, transcripts **21→21**. | Database-only safety backup remains in restricted local Temp; unknown external backups/replicas/exports and expiry policy are not verified. See [procedure](audio-consent-remediation.md). |
| Focused `pytest tests/test_upload_limits.py tests/test_audio_consent.py tests/test_audio_intelligence.py tests/test_account_deletion.py tests/test_remediation_utility.py -q --tb=short` | **34 passed, 1 skipped** | Synthetic valid/invalid audio and stub provider paths; Windows symlink creation privilege unavailable for one utility test. |
| Full `pytest -q --tb=short -p no:warnings` in `backend/`, after targeted Python dependency updates and legacy fixture correction | **161 passed, 1 skipped in 36.35 s** | First full attempt had 145 passed, 15 failed, 1 skipped because old tests sent invalid `RIFF....` placeholders or expected a deleted account token to work. Those fixtures/expectations were corrected; affected-module rerun was **46 passed**. A final upload-timeout test passed **6/6** standalone and in the final full run. No live inference. |
| `npm test -- --run`; `npm run build` | **36 passed in 7 files**; Next production build passed with 13 routes | No physical device or assistive-technology user. |
| Chromium local production build and isolated SQLite API, 375 px viewport | Settings/workspace: **0 unnamed buttons, 0 unlabeled inputs** in inspected state; high-contrast switch toggled; keyboard focus outline solid; recording button named; Speak disabled before confirmation. Workspace width **495 px before** layout fix, **360 px after** at 375 px viewport. | Automated DOM/keyboard checks only. No axe/WCAG conformance claim, real screen reader, 200% zoom, physical microphone or audible playback. Synthetic test account and session; no private recording uploaded. Initial registration with an `.example.test` address failed HTTP 422, so authenticated checks used a synthetic API account; registration UI success was not proven in this follow-up. |
| `pip-audit` installed-environment scan before/after three targeted updates | **89 findings/9 packages → 71 findings/7 packages**. `python-multipart`, older `python-jose`, `dnspython` findings cleared; Starlette remains. | Mixed local environment contains extra research/dev packages. `pip check` still reports pre-existing `datasets`/`huggingface-hub` and `sse-starlette`/`starlette` conflicts. See [triage](security-advisory-triage.md). |
| `npm audit --omit=dev --json`; full `npm audit --json` | Production: Next critical and PostCSS high package entries. Full: 8 affected entries, 3 critical/2 high/3 moderate. | Major Next upgrade required for scanner-offered fix; advisory-specific exposure review remains incomplete. |
| `git diff --check` | Exit 0; one CRLF normalization warning | Whitespace check only. |

The earlier isolated Docker/PostgreSQL fresh/upgrade/schema/restore evidence below was reused and **not rerun**. No currently configured Meta, cloud TTS, local ASR or restoration provider was available in the backend runtime. The [manual checklist](phase0-manual-verification.md) defines the remaining physical-device, provider and assistive-technology checks. Phase 0 remains **IN PROGRESS**.

## Phase 0 corrective verification on 2026-12-03

| Check | Actual result | Limit |
|---|---|---|
| `..\.venv\Scripts\python.exe -m pytest tests -q -p no:warnings` in `backend/` | **148 passed** in 78.62 s | Mock/provider-free suite; includes 12 new consent regressions and 2 migration-failure tests. Full run preceded the final TTS transport error wording change; its affected `test_audio_consent.py` and `test_cards.py` reran **17 passed**. |
| `npm test -- --run` in `frontend/` | **36 passed**, 7 files | Helper/component tests, no physical device. |
| `npx tsc --noEmit`; then `npm run build` in `frontend/` | Both passed; Next generated 13 pages | Run sequentially because Next rewrites generated types. |
| Docker Desktop Linux engine, `docker compose config --quiet`, isolated `secondvoice_phase0_verify` DB | Engine **29.9.2**, Compose valid, PostgreSQL **16.15** healthy | Only isolated project/volume; existing databases and volumes untouched. |
| `python -m alembic upgrade head` on fresh isolated DB; `python -m alembic check` | Head `f140e919def2`, 19 public tables; no new upgrade operations | PostgreSQL migration, no application data. |
| Isolated `sv_phase0_upgrade` DB at predecessor `06be52d7ad6f`, then `upgrade head` and `alembic check` | Reached head with no drift | Supported revision path only. |
| Isolated `sv_phase0_broken` DB with unknown revision; `python -m app.core.init_db` | Exit **1**; unknown revision stayed, one table stayed; no create/stamp fallback | Deliberate failure probe. |
| Isolated API `GET /healthz` | HTTP 200, `asr_live=false`, `asr_provider=dev-fallback`, `tts_provider=webspeech-fallback`; rebuilt final-code API container `sv_phase0_api_final` reached `healthy` and returned the same response | No real provider; browser workflow ran against the earlier Phase 0 image, final image received health smoke. |
| `pg_dump` of isolated app DB into `sv_phase0_restore`, read-only revision/user check | Restored revision `f140e919def2`, one test user | Logical copy/restore, not disaster-recovery timing or rollback proof. |
| Read-only SQLite consent inventory | `backend/secondvoice.db`: 14 false-consent rows with nonempty paths, 14 existing files; root DB: 0 | No audio opened, deleted or copied. Requires owner-approved remediation. |

Chromium via `webcmd` ran against the isolated API and Next dev server. Registration/login, manual typing, original transcript display, labelled rules-only reconstruction, editing, rejection and mandatory confirmation worked. Before confirmation and after editing/rejection, the Speak control was disabled and a speech invocation spy saw **zero** unauthorized utterances. After confirming an edit, synthesis returned that exact server-confirmed text and the spy saw exactly one matching utterance; Stop called `speechSynthesis.cancel`. A synthetic oscillator MediaStream drove actual browser MediaRecorder/WAV conversion. Default transient upload returned structured missing-key ASR 409 and kept no audio file; opt-in durable upload created one file and revocation removed it and cleared its database path. A simulated network abort left the original text visible and typing/board available. Board speech used the confirmed card phrase. This is automated browser proof with simulated audio and a speech spy, not a physical-microphone, audible-device or live-provider test.

Simulated provider failure tests showed ASR 502 with no retained request audio or new transcript, TTS 502 with its temporary file removed, missing cloud permissions 403 before external calls, invalid audio 415, and cancelled transcription closing the upload without a row or file. The no-key ASR browser path returned 409 and did not fabricate a transcript. The deterministic reconstruction fallback is explicitly `dev-fallback`; it is a suggestion, never acoustic evidence. No current provider credentials or atypical-speaker samples were used.

## Initial checks before corrective work (superseded where noted above)

| Command and location | Result | Scope |
|---|---|---|
| `..\.venv\Scripts\python.exe -m pytest tests -q -p no:warnings` from `backend/` | 133 passed, 33.22 s | Offline/mock and API regression, including confirmation gate; not current live provider validation |
| `npm test` from `frontend/` | 7 files, 32 tests passed | Vitest component/helper assertions |
| `npx tsc --noEmit` from `frontend/` | Exit 0 | TypeScript check |
| `npm run build` from `frontend/` | Exit 0, 13 Next.js routes generated | Production compilation/build, no browser usability proof |
| `docker compose ps` from repository root | Failed: Docker Desktop Linux engine pipe absent | No fresh containers, migrations, sidecar or API health claim |
| `docker compose config --quiet` from `backend/` | Exit 0 | Compose syntax/interpolation valid; daemon still unavailable |
| `..\.venv\Scripts\python.exe -m alembic heads` from `backend/` | `f140e919def2 (head)` | Migration chain metadata loads; no database migration was run |
| Disposable local Uvicorn on `127.0.0.1:18000`, then `GET /healthz` and `/openapi.json` | API started and stopped cleanly; health 200 with `asr_provider=dev-fallback`, `asr_live=false`, `tts_provider=webspeech-fallback`; OpenAPI 56 paths / 64 operations | Fresh SQLite audit database was deleted afterward; no real ASR or audio workflow claimed |
| `..\.venv\Scripts\python.exe -m pip check` from `backend/` | Failed: installed `datasets 5.1.0` expects `huggingface-hub>=1.31,<3`, installed `0.36.2`; `sse-starlette 3.6.0` expects `starlette>=0.49.1`, installed `0.41.3` | Existing local venv has extra packages; does not prove pinned project install is broken |
| `npm audit --omit=dev --json` from `frontend/` | 2 vulnerable package entries: `next` critical, `postcss` high; zero other severities | Registry advisory report for lockfile; exploit applicability and safe upgrade path need triage |

## Focused verification after Phase 0 safety correction

On 2026-12-03, `..\.venv\Scripts\python.exe -m pytest tests/test_confirmation_gate.py -q` from `backend/` passed **2/2** tests, including an inserted approved message with no confirmation event returning `409 UNCONFIRMED`. `npx vitest run tests/cards.test.ts tests/speech.test.ts` from `frontend/` passed **17/17** tests across 2 files, including server-confirmed text selection and missing-text refusal. `npx tsc --noEmit` exited 0. These are focused post-change checks; the 133/32 and Next build results above preceded this correction and are not claimed as a post-change full regression. Browser microphone and real speech playback were not exercised.

## Archived typical-speech ASR benchmark
Inputs: `infrastructure/bench-clips/{hi,en}/`, references in `infrastructure/bench-clips/refs.jsonl`, result rows in `docs/bench_meta.json`, `docs/bench_small.json`, `docs/bench_hindi.json`. These files are historical results, not a fresh provider run. Means below are **unweighted means of each row's recorded WER/CER and latency**, 8 clips per language/provider. The `bench_small` first Hindi latency includes model cold start, so its mean is not steady-state throughput.

| Archived engine | Hindi mean WER / CER / latency | English mean WER / CER / latency |
|---|---|---|
| Meta ASR | 0.1508 / 0.0986 / 4.59 s | 0.1003 / 0.0944 / 3.90 s |
| Local faster-whisper small | 0.6004 / 0.2159 / 23.85 s | 0.0730 / 0.0707 / 6.56 s |
| Local Hindi CT2 | 0.3323 / 0.1207 / 24.86 s | 0.0730 / 0.0776 / 21.71 s |

Reproduce this table from committed result rows in PowerShell:

```powershell
foreach ($file in 'docs/bench_meta.json','docs/bench_small.json','docs/bench_hindi.json') {
  $data = Get-Content $file -Raw -Encoding UTF8 | ConvertFrom-Json
  $data.rows | Group-Object language | ForEach-Object {
    [pscustomobject]@{file=$file; language=$_.Name; clips=$_.Count;
      mean_wer=($_.Group | Measure-Object wer -Average).Average;
      mean_cer=($_.Group | Measure-Object cer -Average).Average;
      mean_latency_s=($_.Group | Measure-Object latency_s -Average).Average}
  }
}
```

The historical [validation report](../validation-report.md) records real 2026-10-31 Meta calls and failure examples; [CLARIS evaluation](../claris-phase-10-evaluation.md) records 2026-11-04 engineering timing. Neither substitutes for current atypical-speaker evaluation. No speaker-level dysarthric performance, streaming latency, 50-session capacity, accessibility conformance, pilot availability, or model-adaptation gain has been measured.

## Next reproducible baseline step

The Docker migration/restore probe above is complete. When authorized provider access, physical microphone, and legitimate target-user data are available, run a dated real workflow without changing archived result files. Record clips/license, model version, hardware, cold/warm state, command, raw outputs, WER/CER/S/D/I, latency percentiles and failures. Keep target-user data private and speaker-disjoint. Do not change routing based on these typical-speech means alone.

## Phase 0 dependency closure checks, 2026-12-04

The older mixed root `.venv` still contains unrelated `datasets`/`sse-starlette` conflicts. A new Python 3.13 backend venv under OS Temp installed the declared `backend/requirements.txt` and a separate inference venv installed `inference/requirements.txt`; both returned **`No broken requirements found`** from `pip check`. Neither install altered the mixed environment. Both isolated venvs were upgraded to pip 26.3. The inference install proves package resolution and consistency, **not** checkpoint availability or CLARIS inference. The backend and inference are intentionally separate so their NumPy/Torch and research dependencies cannot contaminate the API runtime.

| Check | Result | Scope / limit |
|---|---|---|
| Clean backend `python -m pytest tests/test_restore_consent_guard.py tests/test_audio_consent.py tests/test_upload_limits.py tests/test_confirmation_gate.py -q` | **21 passed** | Restored-reference startup guard, consent, upload and confirmation regressions. |
| Clean backend full `python -m pytest tests -q -p no:warnings` after the dependency/test correction | **162 passed, 1 skipped** in 72.33 s | Skip requires Windows symlink privilege; mocked/provider-free suite. An initial clean full run had 161 passed, 1 failed, 1 skipped because an old test assumed the declared `faster-whisper` package was absent; that test now simulates a missing engine explicitly. |
| Frontend `npm test`, Next 16.5.0 `npm run build` | **36 passed**; production build and TypeScript passed, with all listed routes generated | React 18 support is deprecated but currently compatible; no live/provider claim. |
| `npm audit --omit=dev --json`; full `npm audit --json` | **0 production findings**; **6 development-only package entries** | Dev tools remain triaged in security-advisory-triage.md. |
| Clean backend and inference `pip-audit --path` | No FastAPI/Starlette findings. Backend **5 records / 3 packages** (`python-jose`, `ecdsa`, `pytest`); inference **16 records / 1 package** (`torch`) | Counts include alias/duplicate IDs. Torch sidecar is now opt-in and must not be enabled for staging/public deployment before upgrade review. |
| `docker compose config --quiet`; default and `--profile research` service list | Passed; default `db`, `backend`, `frontend`; research profile adds `inference` | Configuration only. The prior successful PostgreSQL migration/restore experiment was reused, not rerun. No new Linux image build was performed. |
| `docker compose build backend frontend` after dependency changes | **Blocked before build:** Docker API `npipe:////./pipe/dockerDesktopLinuxEngine` not found (`The system cannot find the file specified`) | Docker Desktop Linux engine was unavailable in this session. The earlier PostgreSQL experiment remains valid for the unchanged migration code, but updated Linux images are unverified; no volumes or databases were touched. |
| Headless Chromium against isolated local SQLite and Next 16 dev server | `/register`, `/login`, `/board`, `/communicate` rendered with the app shell; register had a form. Backend startup passed consent-integrity check; protected API calls returned 401. | This is a route-render smoke, **not** an authenticated communication or physical-device workflow. Webcmd Playwright navigation failed with `QuickJS transport delivery failed: 'Buffer' is not defined`; the headless Chromium fallback supplied the bounded render evidence. No recording contents, credentials or live providers used. |
| Read-only restricted backup inspection and ACL read-back | SQLite integrity `ok`; 14 false-consent paths, **0 corresponding files**, 5 users, 21 transcripts. ACL now explicit owner/SYSTEM/Administrators only. | Backup retains sensitive metadata; owner must decide expiration. The active DB was already independently verified with 0 false-consent paths after remediation. |

No AI effectiveness or public-release claim follows from these checks. At this earlier checkpoint ADR 0003 awaited review; the accepted Gate A decision and new image/browser evidence are recorded at the top of this file.
