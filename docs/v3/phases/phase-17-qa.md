# Phase 17 — Quality engineering

**2026-12-28 · Gate A engineering.** Protected regression and synthetic browser checks cover the Windows local path. Run Python suites sequentially because the test database is shared. [Details and limits](../decisions/0030-local-voice-review.md).

**Hardening follow-up, 2026-12-13.** [Assessment](../phase17-verification.md#hardening-assessment), [module coverage](../phase17-coverage.md), [warm measurements](../phase17-results.md#focused-hardening-follow-up--2026-12-13) and [50-session plan](../phase17-capacity.md). Added recorder race guards, session checks, deterministic scheduler and storage tests, PG lock tests and separate browser counters. Remaining work includes target latency, critical coverage, representative scale, accessibility and independent evidence. Phase 18 remains outside scope.

**Priority/class:** M / critical. **Prerequisites/dependencies:** Critical paths from all prior phases. **Status:** IN PROGRESS.

## Objective and technical requirements

Backend unit/integration/API/DB/auth/provider/worker tests; frontend component/interaction/state/accessibility/responsive/offline tests; real E2E with Playwright/equivalent for registration, microphone/upload, ASR, reconstruction, clarification, confirmation, playback, vocab, boards, offline, partner, personalization, export/deletion. AI checks: WER/meaning, negation, numbers, entities, multilingual, uncertainty, hallucination, injection, disagreement, poor audio. Load via k6/Locust for users/streams, throughput, percentiles, resources, DB/provider sustained behavior. Simulate outages, network/worker/DB/Redis failures, duplicates, expiry, interrupted uploads/storage. Never report mocks as live validation. Critical workflows, gate, security and release tests must pass; record blockers and real numbers.

## Existing components to reuse

Pytest/Vitest, scripts.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

E2E, AI, accessibility, security and load evidence. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

**2026-12-13** [ADR 0024](../decisions/0024-phase17-engineering.md) permits independently testable work only. [Measurements and capacity](../phase17-results.md), [fault, security, regression and coverage findings](../phase17-verification.md), [load runbook](../phase17-runbook.md).

Implemented worker preload option, coalescing of superseded provisional windows, disconnect and deadline checks, generation-specific lease cancellation, deterministic queue tests, isolated browser fixture and incremental load and replica fault drivers. No migration. Four real English workflows completed concurrently once. Latency and critical coverage remain below requirements. Continue with high-risk race coverage, representative capacity and failure testing, manual accessibility and independent empirical evaluation. No Phase 18 entry.

**Accepted capacity verification assignment, 2026-12-06:** [ADR 0013](../decisions/0013-phase7-capacity-verification-proposal.md) assigns Phase 17 verification of the unchanged original **50 concurrent streaming sessions** requirement after Phase 13 distributed coordination and scalability controls. Test planning must retain actual active workflows, audio ingestion and ASR concurrency as a declared representative workload, the original `<1 s` first-partial and `<3 s` short-final thresholds, reliability/error results, p50/p95/p99, resource use and cleanup. A connected-idle-only test does not satisfy the requirement. Gate C stays blocked until all applicable original capacity, latency, reliability, security, privacy and effectiveness requirements pass.

## 2026-12-28 · Gate A engineering

Added synthetic provider, API and Chrome coverage. Cloud transport is mocked. See the build log for the quiet CPU comparison. [Speech choices and remaining evaluation](../decisions/0031-speech-options.md).

2026-12-28 - [Meta launcher](../decisions/0031-speech-options.md) verified with an opt-in synthetic Chrome batch recording and live text suggestion. The offline tests continue to run without vendor keys. Target-speaker evaluation remains open.
