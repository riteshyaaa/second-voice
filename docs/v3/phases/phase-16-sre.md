# Phase 16 — Observability/SRE

**Priority/class:** M / high. **Prerequisites/dependencies:** 1, 7, 13. **Status:** IN PROGRESS under [ADR 0023](../decisions/0023-phase16-observability.md).

## Objective and technical requirements

Evaluate OpenTelemetry, Prometheus, Grafana, structured logs, tracing/error tracking. Measure request/error rates, p50/p95/p99, streaming/connectivity, queues/jobs/providers, DB/CPU/memory/GPU, ASR/reconstruction/TTS latency, gate violations and cost. No raw audio/transcript/PII in monitoring. Add liveness/readiness/dependency checks, alerts, graceful shutdown, runbooks, recovery and measured SLOs. Failures must be traceable without exposing private content.

## Existing components to reuse

Trace IDs, healthz, logs.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Privacy-safe metrics, readiness, runbooks, measured SLO. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

### 16A | Independent instrumentation, 2026-12-12

Local engineering implemented on Phase 1, functional 7A, focused 13 and offline 15A. Verify bounded events and histograms, authorization and redaction, cold health without inference, cross-replica joins, real worker resource and queue measurements, logical cancellation, faults, recovery and local alert simulations. See [results and changed files](../phase16-results.md), [architecture](../monitoring-architecture.md), [runbook](../observability-local.md) and [reference](../metrics-alerts.md). No schema changes. No new collector. No frontend controls changed.

### 16B | Production and empirical evidence, pending

Keep all original dependencies and requirements above. Require representative availability, latency, load, shutdown and recovery evidence, independently controlled monitoring and retention, live provider cost and operational evaluation, applicable GPU and model monitoring, and original Phase 7, 13 and 15B obligations. Production and clinical claims remain blocked. This adjustment does not open Phase 17.
