# Phase 19 — Real-user evaluation

2026-12-29 · [Trial inputs and scenario bank](../communication-trials.md) are available for review. The 19B no-go remains in force. No enrollment or data collection.

**Priority/class:** M for usefulness claims / high. **Prerequisites/dependencies:** 10, 14, 17–18; participants. **Status:** IN PROGRESS. Dependencies above apply in full to 19B.

## Objective and technical requirements

Design ethical voluntary pilot with consent/privacy; seek people with dysarthria/atypical speech, speech-language and accessibility professionals, and consented communication partners. Test everyday needs/preferences/questions/information/clarification, no-ASR paths, noise, and interrupted connectivity. Measure task completion, time, recognition/correction/clarification, meaning, satisfaction, barriers, control and reliability against suitable baselines. Distinguish actual observations from assumptions; no fabricated participant feedback or clinical inference from engineering benchmarks.

## Existing components to reuse

Study harness, existing measures.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Consented observations, task outcomes, transparent limits. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

2026-12-13 ? [ADR 0026](../decisions/0026-phase19-preparation-proposal.md) allows 19A internal preparation only. [Results, files and measurements](../phase19-results.md) document the engineering rehearsal and draft methods. No schema or application changes. No participant claims.

19B remains blocked. Require the [execution checklist](../phase19b-checklist.md) and all original requirements above. Preserve voluntary consent and privacy, distinguish actual observations from assumptions, document limitations prominently and constrain product readiness claims to evidence. Use actual findings to prioritize improvements.
