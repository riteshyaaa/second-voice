# Phase 0 — Complete repository audit

**Priority/class:** M / critical. **Prerequisites/dependencies:** Existing repository. **Status:** VERIFIED FOR ENGINEERING DEVELOPMENT (Gate A); Gate B/C evidence remains mandatory at assigned phases.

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
6. Update the baseline, debt, status and build log with exact commands, results, blockers and acceptance disposition. Under accepted ADR 0003, verify Gate A before Phase 1 while retaining live/device, effectiveness, accessibility, backup and release checks as mandatory Gate B/C work in their implementation phases. Reopen Gate A for any discovered critical active-storage privacy or confirmation-safety defect.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Reproducible baseline, prioritized findings, documented blockers. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. `VERIFIED FOR ENGINEERING DEVELOPMENT` applies only to Gate A; do not mark AI effectiveness or public release verified until Gate B/C criteria have dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

Phase 0 evidence is in ../repository-audit.md and ../baseline-evaluation.md. On 2026-12-03 the durable-audio/false-consent root cause was corrected for new requests, with request-only transcription, explicit storage permission, revocation, retention cleanup and separate cloud-processing permission. PostgreSQL startup was made fail-closed because its create/stamp fallback invalidated migration evidence. Isolated Docker/PostgreSQL fresh and supported upgrade migrations, drift check, invalid-revision failure and database copy/restore passed. Chromium verified the typed and synthetic-MediaRecorder workflow, review/edit/reject/confirmation, server-confirmed browser/board speech invocation, Stop, upload choices and network failure. Backend 148 tests and frontend 36 tests passed; TypeScript passed. On 2026-12-04 the owner-authorized remediation removed the 14 historical files and cleared paths; account deletion, upload limits, focused accessibility fixes and Python security updates were implemented. No physical microphone, audible output or current provider inference was performed. Next/Starlette advisories, backup policy and manual assistive-technology/provider evidence remain open.

**Changed implementation files:** audio/transcription/reconstruction/speech/cards/restoration/session/settings API modules, audio and restoration services, upload middleware, PostgreSQL initializer, frontend communication/API/settings/copy, remediation utility and focused tests; exact record in ../build-log.md. **Database changes:** no schema migration; the authorized historical SQLite row paths were cleared and their files removed. **Phase-specific tests and benchmarks:** exact checks in ../baseline-evaluation.md; no fresh AI benchmark. This earlier checkpoint was partial; the accepted Gate A addendum below supersedes its Phase 1 prerequisite conclusion.

**Closure follow-up, 2026-12-04:** The Next/PostCSS and backend/inference Starlette advisories were addressed with supported versions, separate clean Python 3.13 installs and a pinned frontend lockfile. Backend full regression 162 passed/1 skipped, frontend 36 passed, Next 16 production build passed, and production npm audit found zero entries. A startup integrity guard rejects restored databases containing non-consented audio references. The historical database-only backup was ACL-restricted and read-only inspected; its expiry is proposed but requires an owner decision. The optional Torch inference sidecar has new scanner findings and is opt-in only. Current full Phase 0 acceptance still lacks physical microphone/speaker, live provider, manual assistive technology and target-speaker evidence. ADR 0003 proposes separating engineering readiness from AI effectiveness and public release; **no Phase 1 gate or acceptance criterion has changed**. Exact evidence and limits are in ../baseline-evaluation.md and ../security-advisory-triage.md.

**Gate A acceptance addendum, 2026-12-04 (supersedes the earlier proposed-gate sentence):** The owner accepted ADR 0003 and the prerequisite mapping in ../acceptance-criteria.md. Direct Playwright Core verified the authenticated Next 16 workflow **9/9 locally and 9/9 in the built Linux image stack**, with only synthetic browser audio and a speech spy. The focused backend confirmation/consent suite passed **14/14**. Docker engine 29.9.2 built both updated images; an isolated Postgres container was healthy, the backend reached Alembic `f140e919def2`, Python 3.12.16/Node 24.23.0 were observed, `pip check` and HTTP connectivity passed, and inference was absent by default. The earlier fresh/predecessor migration and restore tests were reused. **Gate A is VERIFIED FOR ENGINEERING DEVELOPMENT; Phase 1 may begin in a separate task.** Gate B target-speaker effectiveness and Gate C physical-device, provider, full accessibility, backup/replica policy and release security are NOT VERIFIED and remain mandatory in their assigned phases. No Phase 1 implementation was performed.
