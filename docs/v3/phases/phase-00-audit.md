# Phase 0 — Complete repository audit

**Priority/class:** M / critical. **Prerequisites/dependencies:** Existing repository. **Status:** IN PROGRESS.

## Objective and technical requirements

Inspect relevant directories, source, models, APIs, migrations, configuration, tests, and docs. Audit architecture, backend, frontend, AI, schema, contracts, authentication/authorization, vulnerabilities, accessibility, dependencies, performance, coverage, dead code/duplication, provider claims, and deployment. Run the app and suites where possible; verify real microphone, upload, real and secondary ASR, reconstruction, clarification, confirmation, TTS, personalization, persistence, deletion, migrations, and Docker. Establish a reproducible baseline with legitimate data. Record bugs, limitations, unfinished work, risks and debt with critical/high/medium/low priorities. Deliver `repository-audit.md`, `current-architecture.md`, `technical-debt.md`, `baseline-evaluation.md`, `implementation-roadmap.md`, `acceptance-criteria.md`, `implementation-status.md`. Document direction before major implementation.

## Existing components to reuse

All current code/docs/tests.

## Actionable implementation plan

1. Keep the source-to-claim matrix in `../repository-audit.md` current: confirm each major API, data store, provider path, UI flow and fallback against code and a targeted check. Record file-level evidence and priority for each discrepancy.
2. Reconcile audio storage consent, retention and deletion semantics. Decide whether the current upload is temporary processing or authorized persistent storage; prove that the API, database flag, UI and cleanup agree. Do not treat a false consent flag as permission.
3. Exercise confirmation, rejection, edit-after-confirm, card and browser fallback with a real browser and device speech; record whether every spoken string equals user-confirmed or explicitly authored text. Keep the direct 409 API regression.
4. When Docker is available, start an isolated stack, run fresh PostgreSQL migrations and upgrade from a supported existing schema, then test upload, transcription, reconstruction, clarification, confirmation, TTS and account data deletion. Record provider/mocks separately and preserve private data.
5. Run targeted authorization, hostile-upload, secret/dependency and manual keyboard/screen-reader/mobile checks. Confirm advisory applicability before changing dependencies. Recompute benchmarks only with licensed, documented data and versions.
6. Update the baseline, debt, status and build log with exact commands, results, blockers and acceptance disposition. Keep Phase 0 IN PROGRESS until the required live and safety evidence exists.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Reproducible baseline, prioritized findings, documented blockers. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

Phase 0 evidence is in ../repository-audit.md and ../baseline-evaluation.md. Initial backend 133/133, frontend 32/32, TypeScript and Next build passed on 2026-12-03. A disposable local API returned health 200 and 56 OpenAPI paths/64 operations; Compose config and Alembic head metadata passed. A focused speech-gate correction now returns server-confirmed text for browser/card fallback, clears local approval after edit/reject, and passes 2/2 backend confirmation tests, 17/17 frontend speech/card tests, and TypeScript. These checks do not constitute a real browser safety demonstration. Docker, PostgreSQL migration, current provider, real microphone, consent, deletion, security and accessibility verification remain pending.

**Changed implementation files:** `backend/app/api/speech.py`, `backend/tests/test_confirmation_gate.py`, `frontend/app/communicate/[sessionId]/page.tsx`, `frontend/lib/api.ts`, `frontend/lib/cards.ts`, `frontend/tests/cards.test.ts`, `frontend/tests/speech.test.ts`. **Database changes:** none. **Phase-specific tests and benchmarks:** focused results are recorded in ../baseline-evaluation.md; no fresh AI benchmark. **Acceptance:** partial. **Next:** resolve consent/storage semantics and verify the browser gate and migrations before closing Phase 0.
