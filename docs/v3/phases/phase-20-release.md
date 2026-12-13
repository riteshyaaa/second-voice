# Phase 20 — Documentation/portfolio/release

**2026-12-14.** [ADR 0028](../decisions/0028-public-source-boundary.md) separates public source from private evaluation materials. Remote publication remains on hold pending history resolution.

**Priority/class:** M / medium. **Prerequisites/dependencies:** 17–19 evidence; accepted ADR 0003 Gate C before any public deployment or release claim. **Status:** IN PROGRESS. Internal 20A preparation complete in scope under [ADR 0027](../decisions/0027-internal-preview.md).

## Objective and technical requirements

Maintain README, diagrams/system/API/ER, setup/deployment/security/privacy, model/dataset cards, evaluation/benchmarks, accessibility, troubleshooting, contribution guide, ADRs, runbooks, limits, release notes and demo. Demo original speech, real ASR, evidence/uncertainty/clarification, confirmation, synthetic speech, validated personalization, offline fallback, infrastructure/monitoring and measured benchmarks. Resume claims use only completed verified work; no invented users, accuracy, availability or latency.

## Existing components to reuse

README/docs/demo.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Truthful release and interview artifacts. Gate C additionally requires no unacceptable unresolved security/privacy risk, authorized live-provider and physical-device workflow evidence, comprehensive accessibility, backup/recovery/expiry, production monitoring and reliability, and real-user evaluation appropriate to claims. Gate B evidence is mandatory for any atypical-speech effectiveness claim. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

2026-12-13 · [20A package](../preview/README.md). Updated README, documentation, local ignores and Phase 17 browser runner with Phase 11 outage coordination. No schema or application runtime changes. [Regression](../preview/regression.md) and [measurements](../preview/benchmarks.md) cover synthetic UI and local fixture workflows. Validated personalization, physical speech and access, coverage, security, operational and real-user requirements remain open. [Checklist](../preview/next.md). Full Phase 20 incomplete.
