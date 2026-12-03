# Phase 6 — Evidence reconstruction and semantic safety

**Priority/class:** M / critical. **Prerequisites/dependencies:** 0–1, 4 evidence as available. **Status:** NOT STARTED.

## Objective and technical requirements

Extend structured outputs, source-labelled candidates, alignment/provenance, changed-word display, vocabulary retrieval, candidate ranking, contradiction, similarity/NLI where justified, entity/number/negation/time/intent/language checks. Apply stronger safeguards for medication, dosage, consent/refusal, pain/emergency, relationships, money, and location. On weak evidence show original, uncertainty, supported alternatives, accessible clarification, editing, typing and board routes; do not invent missing words as fact. Separate instructions, memory, transcripts, and acoustic evidence against injection. Preserve and strengthen server-side confirmation, with tests for negation/entity changes, provenance, reject/edit/clarify, and adversarial bypass.

## Existing components to reuse

Guards, candidates, clarification, confirmation gate.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Meaning/entity and injection regression suite, immutable provenance. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

No v3 implementation work has begun. Existing components listed above are reusable but do not satisfy v3 acceptance criteria by themselves.

**Changed implementation files:** none for v3 Phase 6. **Database changes:** none. **Phase-specific tests and benchmarks:** pending unless recorded in ../baseline-evaluation.md. Replace this section with actual dated files, test commands/results, measurements, security/accessibility checks and unresolved issues as work progresses.
