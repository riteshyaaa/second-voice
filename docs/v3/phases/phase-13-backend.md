# Phase 13 — Production backend/distributed systems

**Focused runtime verification | 2026-12-12.** Focused Linux runtime checks passed following the container deletion fix. Earlier Docker availability blocker cleared. Remaining verification includes long-running job coverage, artifact recovery, representative scheduling and deployment controls. No change to acceptance thresholds. [Runtime evidence](../phase13-results.md).

## Phase 14 prerequisite decision, 2026-12-12

Engineering authorized under [ADR 0021](../decisions/0021-phase13.md). Full security acceptance remains open. [Phase 14 results](../phase14-results.md) apply to one worker. Require shared authoritative expiration and revocation, atomic ticket consumption, global user and ingress limits, connection ownership, fail-closed partitions, generation fencing, job and file cleanup coordination and deletion propagation. Exercise restart, replay, stale confirmations, revocation during work, worker loss and isolation before capacity claims. Keep the existing cap and Phase 17 target.

**Priority/class:** M / critical for distributed streaming; medium for other measured scale work. **Prerequisites/dependencies:** 1, functional Phase 7A streaming and security/privacy requirements in 14. **Status:** IN PROGRESS.

## Objective and technical requirements

Improve versioned REST/WebSockets, error schemas, pagination, idempotency, request IDs/limits/validation/docs/cancellation. Use Redis for distributed limits, ephemeral streaming state, job coordination or suitable non-sensitive caching when needed. Evaluate Celery/Dramatiq/equivalent; move training, long audio, evaluation, retention, artifacts, deletion and backup work to durable workers with state, bounded retries/backoff/jitter, failed-job handling, idempotence, cancellation, health and concurrency limits. Improve DB integrity/indexes/queries/pool/isolation/FKs/migrations/slow-query/backup. Evaluate private encrypted S3-compatible storage, scoped/signed access, lifecycle and deletion. Design stateless replicas; separate hot inference/training; bounded queues. Avoid Kubernetes/Kafka/microservices without evidence. Prove cross-replica consistency, limits, durable jobs, dedupe, bounded failures, access control and measured load.

## Existing components to reuse

FastAPI, Postgres, Compose.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Durable jobs, replica consistency, private storage, load report. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

[Implementation, tests and limits](../phase13-results.md) | [State and job lifecycle](../phase13-state.md) | [Local runbook](../phase13-local.md).

Complete the remaining provider interruption, artifact reconciliation, cancellation, load and release-security matrix before accepting this phase. Preserve every original criterion.

**Accepted capacity assignment, 2026-12-06:** Under [ADR 0013](../decisions/0013-phase7-capacity-verification-proposal.md), Phase 13 owns distributed session coordination and scalability implementation: global admission limits, cross-worker ticket replay protection, cancellation coordination, and horizontal scaling. The current single-process four-connection limit remains the supported boundary until implemented and verified. This phase does not change or satisfy the original 50-concurrent-streaming-session target; Phase 17 owns its verification after these controls exist. All original latency, reliability, security and effectiveness requirements remain in force.
