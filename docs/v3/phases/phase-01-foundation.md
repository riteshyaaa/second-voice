# Phase 1 — Architecture and core engineering

**Priority/class:** M / high. **Prerequisites/dependencies:** Phase 0 Gate A engineering development readiness (verified 2026-12-04). **Status:** VERIFIED for Phase 1 engineering acceptance, 2026-12-04; Gates B/C remain open.

## Objective and technical requirements

Keep a modular monolith and separate inference workers before unnecessary microservices. Organize authentication, user/speaker profile, audio, ASR, orchestration, evidence, reconstruction, semantic safety, personalization, adaptation, TTS, boards, real-time, background work, evaluation, and observability. Improve centralized/environment-specific config, typed replaceable providers, dependency injection, exception/error schemas, request validation/correlation, API versioning, transactions, boundaries, and graceful shutdown. Record major choices in ADRs. Preserve behavior, independent testability, migration from fresh and supported existing databases, and avoid duplication.

## Existing components to reuse

FastAPI modules, config, Alembic.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Typed boundaries, errors, transactions, migration compatibility. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

No v3 Phase 1 implementation has begun. The 2026-12-03 Phase 0 correction removed the PostgreSQL create/stamp fallback because it prevented trustworthy Phase 0 migration verification; fresh and predecessor upgrades, schema drift, fail-closed invalid revision and restore now have isolated PostgreSQL evidence. Reusable components remain the `/api/v1` routers, Pydantic schemas, SQLAlchemy dependency, settings, provider/service boundaries, trace header, Alembic revisions and tests. Phase 1 concerns such as broader transaction boundaries and consistent error schemas remain to be evaluated only after its prerequisite gate opens.

**Earlier prerequisite review (superseded below):** The 14 historical false-consent files were removed under explicit owner authorization, and account deletion and hostile upload engineering checks were added. At that checkpoint, the all-Phase-0-evidence gate still required backup expiration, physical microphone/device speech, live provider and manual assistive-technology review. **Changed implementation files for Phase 1:** none. **Phase 1 tests/benchmarks:** none; Phase 0 corrective checks do not count as Phase 1 acceptance.

**Accepted gate update, 2026-12-04 (supersedes the earlier prerequisite paragraph):** ADR 0003 replaces all-Phase-0-evidence-before-Phase-1 with Gate A because target-speaker, live-provider, physical-device, full accessibility and production backup/security evidence depends on later implementation phases. Gate A is verified by corrected active privacy and confirmation safety, clean installs/regression, previous safe PostgreSQL migration experiments, authenticated Next 16 synthetic browser checks and current isolated Linux image smoke. The later requirements remain mandatory at Gate B/C as mapped in ../acceptance-criteria.md; critical safety/privacy findings still block work immediately. Phase 1 may begin **in a separate task**. No Phase 1 code, test or benchmark was produced here.

## Phase 1 implementation and acceptance, 2026-12-04

The earlier paragraphs record the prerequisite history. This section records the subsequent Phase 1 task. The focused assessment found split commits in registration, confirmation/learning, vocabulary and card speech; a cross-user transcript learning path; read transactions open across slow providers; mixed API errors and raw provider exception text; production defaults without a hard environment guard; deprecated startup hooks; and sparse readiness/log structure. Existing `/api/v1` routers, Pydantic schemas, SQLAlchemy models/session dependency, Alembic, ASR ABC/registry, TTS dispatch, audio consent flow, confirmation gate and frontend API module were reused. No model/schema migration or new infrastructure was introduced.

The related row writes now commit atomically. Ownership is enforced for transcript-only feedback learning. Read transactions are released before ASR, reconstruction and confirmed TTS provider work; TTS rechecks ownership and the confirmation event before persisting completion. Upload, transient multipart, revocation and deletion keep their explicit file handling. The new error envelope, correlation headers, safe validation details, production configuration guard, configured Meta timeout, JSON application logs, FastAPI lifespan and `/readyz` are in [ADR 0004](../decisions/0004-phase1-boundaries-errors-transactions.md). `detail` and `/api/v1` remain compatible. The frontend accepts either error shape.

**Measured checks:** focused changed-path backend tests 42 passed; clean backend full suite **169 passed, 1 skipped**; frontend Vitest **38 passed**, `tsc --noEmit` passed and Next 16 production build passed. The existing authenticated browser script passed **9/9** after the local test origin was aligned; it used synthetic microphone input and a speech spy, not physical audio. The first full backend attempt had 3 failures: one exception propagation change was reverted, and two old tests were updated to assert intentional error redaction. A global Python 3.15 attempt failed due its incompatible bcrypt install; all accepted Python results use the clean Phase 0 backend environment. No Phase 0 migration/backup experiment was rerun. No live ASR/TTS/CLARIS call or AI benchmark was performed.

**Acceptance:** existing verified flows and server confirmation gate passed regressions and browser checks; transaction failures, API contracts, configuration, ownership and consent have focused checks; service boundaries remain independently testable via the existing ASR provider registry and service tests. Phase 1 criteria are **VERIFIED for engineering**. A DB commit failure after file unlink can leave missing media referenced by a retryable row; restoration interruption can leave a stale `running` job. Those cross-resource recovery limits are documented in ADR 0004 and technical debt. The current development frontend emitted an existing navigation hydration warning during the browser run. These are follow-up work, not evidence for Gate B or C. Phase 2 may begin under Gate A; Phase 2 capabilities have not begun here.
