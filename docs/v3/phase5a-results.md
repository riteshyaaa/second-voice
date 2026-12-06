# Phase 5A — implementation and verification

Date: 2026-12-06. Scope: **contextual personalization and optional calibration only**, under owner-approved [ADR 0008](decisions/0008-phase5-personalization-milestones-proposal.md). No Phase 5B jobs, trainers, personal model registry or Phase 5C acoustic adaptation were implemented. No Phase 6 work, push or deployment.

## Implemented over existing components

- Reused `personalization_service`, vocabulary/correction/memory/revision tables, preferences, the recorder, audio upload/retention/revocation, authentication, Phase 4 ASR facade, reconstruction and confirmation gate.
- Legacy evaluation demo now accepts validated JSON. Its default is local text rules; it does not call a provider without request-level cloud permission. Saved personal context additionally requires the new `cloud_personalization` preference (default false). The old query-string transcript contract is intentionally retired to avoid text in URLs. The frontend already used JSON.
- `use_personalization` controls use of existing context, independently of `learning_enabled` (new explicitly saved corrections) and `use_history`. Existing contextual behavior is retained by default, but users can disable it without losing baseline communication. Context permissions apply to ASR, reconstruction and clarification history.
- Retrieval reads at most 256 candidate rows per relevant source. ASR hints prioritize explicit keywords, selected language, keyword overlap, use counts and recency, with at most 20 terms/1,000 characters. When a cloud route is permitted but private-context permission is absent, saved hints are conservatively omitted even if a local fallback ultimately runs. Explicit request keywords are still request content.
- Reconstruction selects approved, relevant vocabulary/corrections and saved phrases. Provisional vocabulary, AI-origin vocabulary, rejected/unconfirmed corrections and orphaned learning events cannot establish a reusable mapping. A cloud clarification request rebuilds its candidate from the original transcript without private mappings when cloud personal-context permission is absent; this also prevents a locally personalized earlier suggestion from crossing that boundary. Hindi script is preserved; Hinglish matching includes English/Hindi, not arbitrary other languages. These deterministic rules are not evidence-optimized routing or robust Hinglish claims.
- Owner-scoped correction creation, review, confirmed editing and removal work end to end. Correction rows are authoritative; editing/removal clears matching derived events, including matching legacy snapshots. Vocabulary/memory deletion removes associated revision snapshots. Separately saved matching entries or approved communication history remain distinct sources, explained in the UI.
- Profile review includes schema version 1, a content/consent fingerprint, source provenance and `acoustic_model_trained: false`. Existing per-entry revisions remain available. This is a current contextual snapshot, not model lineage or a neural artifact registry.
- Calibration uses existing original `AudioAsset` records and owner checks. Samples have a checksum, language, prompt, explicit confirmed reference, confirmation timestamp, separate training permission and consent-update timestamp. New and historical training permission defaults false. Granting permission never starts training. Research permission is never inferred.
- The optional `/calibration` screen supports everyday English/Hindi/Hinglish or user-selected prompts, recording/pause/resume/stop/discard, playback, editable references, explicit confirmation, authorized storage, progress and return to saved samples. Stop whenever ready; browser recording stops at 55 seconds and the existing server limit is 60 seconds. No fixed recording count, reminders or training progress is presented.
- Training permission can be withdrawn while retaining an independently authorized recording. Storage revocation/expiry clears dependent reference text, checksum and training permission. Sample deletion removes its stored original/derivatives using existing cleanup/retry behavior. Account deletion includes calibration, corrections and preferences.
- Replaced fabricated vocabulary model/version/count/cache-purge claims and nonfunctional switches with real saved state, controls and errors. Existing direct phrase shortcuts, explicit device speech and export remain available. Learned/reconstructed suggestions still require server confirmation before speech.

## Verification evidence

| Check | Actual result | Limits |
|---|---|---|
| Existing focused personalization/privacy suite | 25 passed | Deterministic/API fixtures |
| First new Phase 5A tests | 10 passed | Before four additional regression cases |
| First full backend `python -m pytest tests -q -p no:warnings` | **216 passed, 1 skipped**, 50.35 s | Before the final unconfirmed-suggestion guard |
| Final full backend `python -m pytest tests -q -p no:warnings` | **217 passed, 1 skipped**, 33.3 s | Includes unconfirmed-suggestion guard; before the narrow cloud clarification privacy fix |
| Final affected backend `pytest tests/test_phase5a.py tests/test_adaptation.py tests/test_profile.py tests/test_audio_consent.py -q -p no:warnings` | **35 passed**, 11.87 s | Includes cloud clarification privacy fix and relevant consent/confirmation coverage |
| Frontend `npm test -- --run` | **40 passed**, 8 files | Existing recorder, speech, auth, candidate and API unit tests |
| Frontend `npx tsc --noEmit` and `npm run build` | Passed | React 18/Next 16 deprecation warning remains |
| Existing browser harness plus Phase 5A extension | **16 passed** | Chromium synthetic microphone, speech spy, disposable SQLite account; no physical mic/audible output or screen-reader user study |
| PostgreSQL 17 migration | Upgrade from `f140e919def2` to `0016_phase5a`, historical consent checks, downgrade/re-upgrade all passed; **0 schema differences** | Isolated local synthetic database; existing user databases untouched |
| SQLite explicit migration | Passed fixture upgrade and idempotence; historical references remain unconfirmed and training permission false | Existing SQLite requires explicit migration, not `create_all` |

The first full backend run had one outdated database stub failure in an ASR abstention unit test. It now stubs contextual retrieval while preserving its abstention assertion; new Phase 5A tests cover actual profile database queries. Browser iterations corrected two asynchronous/label locator assumptions. PostgreSQL's first harness launch held an inherited output pipe; the isolated server was stopped and the harness fixed, then the actual migration checks passed. No application guard was weakened to pass these checks.

New regression coverage includes cloud request/context permissions, including cloud clarification after a local personalized candidate; bounded approved-only language-aware retrieval; orphan/rejected/unconfirmed exclusion; opt-out baseline ASR with a labelled fake provider; correction review/edit/forget and ownership; storage and reference consent; default-disabled training/research; consent withdrawal; checksums; duplicate audio; source expiry; cross-user denial; retryable deletion; account deletion; historical migration safety. Existing confirmation and privacy suites remain intact.

## Reproduce

No dependency or model download was added. Use the existing backend Python 3.13 environment and frontend installation. The isolated faster-whisper runtime is unchanged.

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest tests/test_phase5a.py tests/test_adaptation.py -q
..\.venv\Scripts\python.exe -m pytest tests -q -p no:warnings
# PostgreSQL: use an authorized database; ordinary startup also uses Alembic.
..\.venv\Scripts\python.exe -m alembic upgrade head
# Existing SQLite only: stop the app, make a private backup, then explicitly select it.
..\.venv\Scripts\python.exe scripts/migrate_phase5a_sqlite.py --database C:\private\secondvoice.db
cd ..\frontend
npm test -- --run
npx tsc --noEmit
npm run build
```

Run the browser harness against disposable backend/frontend processes, with no provider key, restoration disabled, and private temporary database/audio paths. Set `PLAYWRIGHT_CORE_PATH` to an existing Playwright installation, `CHROMIUM_PATH` to local Chromium, `GATE_A_FRONTEND_URL`/`GATE_A_BACKEND_URL` to those processes and `PHASE5A_BROWSER=1`; run `node tests/phase0-gate-a-browser.cjs`. No browser dependency was added to the product. The observed run used frontend `127.0.0.1:13000`, backend `localhost:8000` and an explicit matching CORS origin.

For the PostgreSQL check, an isolated PostgreSQL 17 cluster on localhost port 15545 contained only synthetic fixture records. Run Alembic to `f140e919def2`, insert a generic-consented legacy clip and preference, upgrade to head, assert training=false/reference-confirmed=null/cloud-context=false, compare metadata with server defaults, then downgrade/re-upgrade. The test cluster was stopped. Do not downgrade a real calibration database merely to repeat this test: dropping columns removes its new consent/reference metadata.

## Limits, privacy and readiness

- **No new real inference comparison, neural training, adapter, held-out target evaluation or accuracy/calibration result.** Existing Phase 4 local inference and typical-speech baseline remain dated evidence. Contextual unit fixtures test mechanics; they do not measure speaker benefit or replace WER/CER evaluation.
- Calibration consent is purpose-specific per sample; this implementation is not a versioned grant ledger, training authorization lock, dataset partition manager, job system or model lifecycle. Those are 5B requirements. Recheck current consent, source retention, ownership and checksum before any future preparation/training; an old export or stored flag cannot grant future use.
- Saved samples support returning to completed references; partially recorded audio is never persisted automatically. Review/edit a reference before submission; correcting a saved reference currently requires removing the sample and recording/reviewing it again. This avoids silently altering a previously confirmed label.
- There is no voice identity/authentication or voice cloning. User ownership derives from authentication, not similarity of speech. Unauthorized account access could expose profile text; existing authentication remains necessary. Future acoustic models introduce extraction/memorization risks and require separate evaluation, access controls and revocation handling.
- Deletion verifies active storage. Backup/replica expiry, physical-device/screen-reader validation, public release and operational controls remain Gate C work. No existing backup or unrelated database was changed.
- Limits of 100 saved calibration records, 256 retrieval candidates, bounded text hints and short recordings are transparent engineering limits, not effectiveness thresholds. No GPU is needed for 5A. No new dependency or paid resource was introduced.
- **5B may proceed as the next separately scoped Gate A engineering task** under accepted ADR 0008, with labelled test trainers only. It has not begun here. **5C remains blocked** by authorized target recordings, a verified trainable checkpoint, appropriate compute, separate validation/final datasets and required evidence. Acoustic model activation remains prohibited. Gates B/C remain unverified; Phase 6 has not begun.
