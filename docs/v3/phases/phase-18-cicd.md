# Phase 18 — CI/CD/deployment

**Priority/class:** M / high. **Prerequisites/dependencies:** 13–17. **Status:** 18A IN PROGRESS, 18B BLOCKED. [Accepted ADR 0025](../decisions/0025-phase18-local-entry-proposal.md) permits independent local engineering.

## Objective and technical requirements

GitHub Actions for Python lint/type/tests, frontend lint/type/tests/build, integration, dependency/secret/container scans, images, migrations and configured deployment. Improve Docker with multistage/non-root/resources/health/minimal deps/persistent storage. Separate local/test/staging/production. Evaluate affordable frontend/API/Postgres/Redis/object storage/inference/GPU/monitoring. Configure TLS/reverse proxy for streaming, backups/restore, migration/verification/rollback/cost. Do not provision paid resources or deploy destructively without explicit approval. Prove clean reproducibility, CI gates, staging smoke, secret hygiene, backup/restore and documented rollback.

## Existing components to reuse

Docker, backup scripts.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Green pipeline, staging smoke, migration/restore/rollback. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

### 18A local work

Validate locked builds, restricted runtime, migration ownership, TLS and streaming, storage reconciliation, fault recovery and application rollback in disposable projects. Keep strict quality gates red on missing evidence. See [2026-12-13 implementation and verification](../phase18-results.md).

### 18B external verification

Require original dependencies, hosted green pipeline, independently reviewed security, authorized target infrastructure, trusted domain and certificate lifecycle, protected secrets, durable tested recovery, deployment automation, measured capacity, reliability and cost. No infrastructure or public release authorized. Preserve all requirements above.

### Focused hardening | 2026-12-13

Candidate source isolation, five rebuilt targets, direct non-root PostgreSQL and negative rollout checks completed locally. See [results](../phase18-results.md), [advisories](../phase18-vulnerabilities.csv) and [coverage](../phase18-coverage.md). Image and coverage acceptance still fail. 18B remains blocked.
