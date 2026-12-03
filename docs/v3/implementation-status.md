# Implementation status

Updated: 2026-12-03. Status vocabulary: NOT STARTED, IN PROGRESS, IMPLEMENTED, VERIFIED, BLOCKED, DEFERRED. Existing v2/CLARIS code is historical implementation, not v3 phase verification. No Phase 1–20 work began in this task.

## Current baseline

- Backend 133/133 pytest; frontend 32/32 Vitest; TypeScript and Next build passed. Disposable local API health and OpenAPI passed (56 paths, 64 operations). Compose config and Alembic head metadata passed; Docker engine unavailable, so containers and PostgreSQL migrations remain pending.
- Archived FLEURS typical-speech ASR means: [baseline](baseline-evaluation.md). No atypical-speech or adaptation result.
- Critical: browser fallback speech has a focused code/test correction but lacks real-browser verification; audio storage with a false consent flag remains open. See [audit](repository-audit.md).

## Phase tracker

### Phase 0 — Audit

- **Priority:** M / critical. **Dependencies:** Existing repository. **Status:** IN PROGRESS.
- **Completed tasks:** Initial architecture/source/docs audit, prioritized findings, archived benchmark aggregation, local backend/frontend/type/build checks, disposable local API health/OpenAPI, Compose configuration and Alembic head metadata, persistent framework, focused confirmation-path correction and regression tests.
- **Remaining tasks:** Live browser edit-after-confirm/microphone/provider, Docker/migrations/backup/restore, accessibility and security checks; resolve audio-consent issue and verify data deletion; review residual security advisories.
- **Files created or modified:** AGENTS.md and docs/v3/ documentation; `backend/app/api/speech.py`, `backend/tests/test_confirmation_gate.py`, `frontend/app/communicate/[sessionId]/page.tsx`, `frontend/lib/api.ts`, `frontend/lib/cards.ts`, `frontend/tests/cards.test.ts`, and `frontend/tests/speech.test.ts`. No schema change.
- **Tests executed and actual results:** Initial pytest 133/133, Vitest 32/32, TypeScript and Next build passed; after the focused fix, confirmation tests 2/2, speech/card tests 17/17, TypeScript passed. Initial local API health 200, OpenAPI 56 paths/64 operations; Compose config passed; Alembic head `f140e919def2`. Docker failed (engine absent); pip check found two extra-venv conflicts; npm audit reported two vulnerable package entries. Full post-change regression and live browser check pending.
- **Benchmark results:** Archived FLEURS typical speech only; no fresh inference. See baseline-evaluation.md.
- **Known limitations:** No real user, microphone, current provider, container or migration validation this session.
- **Blocking issues:** Docker daemon absent; provider access and atypical data not established; browser confirmation fix not live-verified; audio-consent conflict open.
- **Next recommended action:** Resolve explicit audio storage consent and retention semantics, then run a real browser confirmation/fallback check and isolated Docker/PostgreSQL migration and deletion checks.
- **Acceptance criteria status:** PARTIAL. See [phases/phase-00-audit.md](phases/phase-00-audit.md).

### Phase 1 — Foundation

- **Priority:** M / high. **Dependencies:** 0. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-01-foundation.md](phases/phase-01-foundation.md).

### Phase 2 — Audio

- **Priority:** M / high. **Dependencies:** 0–1. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-02-audio.md](phases/phase-02-audio.md).

### Phase 3 — Data

- **Priority:** M/R / high. **Dependencies:** 0, 2; dataset permission. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-03-data.md](phases/phase-03-data.md).

### Phase 4 — ASR

- **Priority:** M/R / high. **Dependencies:** 2–3 evidence. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-04-asr.md](phases/phase-04-asr.md).

### Phase 5 — Adaptation

- **Priority:** M/R / high. **Dependencies:** 3–4, consent, held-out data. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-05-adaptation.md](phases/phase-05-adaptation.md).

### Phase 6 — Safety

- **Priority:** M / critical. **Dependencies:** 0–1, 4 evidence as available. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-06-safety.md](phases/phase-06-safety.md).

### Phase 7 — Streaming

- **Priority:** M / medium. **Dependencies:** 1, 4, 6; provider streaming proof. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-07-streaming.md](phases/phase-07-streaming.md).

### Phase 8 — Languages

- **Priority:** M / high. **Dependencies:** 3–4, 6. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-08-languages.md](phases/phase-08-languages.md).

### Phase 9 — Speech

- **Priority:** M/O / high. **Dependencies:** 6, 8; voice-owner consent for banking. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-09-speech.md](phases/phase-09-speech.md).

### Phase 10 — Accessibility

- **Priority:** M / critical. **Dependencies:** 0, 6, 9. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-10-accessibility.md](phases/phase-10-accessibility.md).

### Phase 11 — Offline

- **Priority:** M/R / medium. **Dependencies:** 10, 14. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-11-offline.md](phases/phase-11-offline.md).

### Phase 12 — Partner

- **Priority:** M/O / medium. **Dependencies:** 10, 11, 14. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-12-partner.md](phases/phase-12-partner.md).

### Phase 13 — Backend scale

- **Priority:** M where measured / medium. **Dependencies:** 1, 7, 14, load evidence. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-13-backend.md](phases/phase-13-backend.md).

### Phase 14 — Security

- **Priority:** M / critical. **Dependencies:** 0; continuous. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-14-security.md](phases/phase-14-security.md).

### Phase 15 — MLOps

- **Priority:** M if models trained / medium. **Dependencies:** 3–5, 13. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-15-mlops.md](phases/phase-15-mlops.md).

### Phase 16 — SRE

- **Priority:** M / high. **Dependencies:** 1, 7, 13. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-16-sre.md](phases/phase-16-sre.md).

### Phase 17 — QA

- **Priority:** M / critical. **Dependencies:** Critical paths from all prior phases. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-17-qa.md](phases/phase-17-qa.md).

### Phase 18 — CI/staging

- **Priority:** M / high. **Dependencies:** 13–17. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-18-cicd.md](phases/phase-18-cicd.md).

### Phase 19 — Pilot

- **Priority:** M for usefulness claims / high. **Dependencies:** 10, 14, 17–18; participants. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-19-pilot.md](phases/phase-19-pilot.md).

### Phase 20 — Release

- **Priority:** M / medium. **Dependencies:** 17–19 evidence. **Status:** NOT STARTED.
- **Completed tasks:** None in v3; prior v2/CLARIS code may be reusable.
- **Remaining tasks:** All v3 requirements and phase acceptance checks.
- **Files created or modified:** None for implementation; the phase plan exists.
- **Tests executed and actual results:** None for this phase.
- **Benchmark results:** None for this phase.
- **Known limitations:** Acceptance not evaluated.
- **Blocking issues:** Prerequisites and external needs in linked phase plan are not yet revalidated.
- **Next recommended action:** Start only after Phase 0 direction and relevant safety gates are addressed.
- **Acceptance criteria status:** NOT EVALUATED. See [phases/phase-20-release.md](phases/phase-20-release.md).

## Major feature status

| Feature | Present code | v3 evidence status |
|---|---|---|
| Server confirmation gate | Yes | IMPLEMENTED; direct 409 test and focused browser-text helper tests pass; live browser invariant still unverified |
| Audio quality and derivatives | Yes | IMPLEMENTED in v2; atypical-speech validation pending |
| Meta ASR and conditional Whisper | Yes | IMPLEMENTED in v2; historical typical-speech live benchmarks only |
| CLARIS speech-to-unit evidence | Yes | IMPLEMENTED as research; no waveform claim |
| Acoustic adaptation | Calibration table only | NOT STARTED; UI copy is not evidence |
| Streaming, PWA, partner mode | No | NOT STARTED |
| Public production readiness | No | BLOCKED by critical findings and unverified deployment |
