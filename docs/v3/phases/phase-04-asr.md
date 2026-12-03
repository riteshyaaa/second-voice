# Phase 4 — Advanced multi-model ASR

**Priority/class:** M/R / high. **Prerequisites/dependencies:** 2–3 evidence. **Status:** NOT STARTED.

## Objective and technical requirements

Retain provider abstraction. Evaluate current Meta Muse, Whisper/faster-whisper, Wav2Vec2, multilingual and streaming models, and legally suitable specialized models. Support primary/secondary/personalized paths, configurable quality/language/resource-aware routing, N-best and word evidence where genuinely exposed, alignment, disagreement, timeouts, circuit breakers, and explicit fallbacks. Avoid running all models for all clips. Route with measured accuracy/latency/cost; clarify or abstain when evidence is weak. Calibrate uncertainty from evaluation data; arbitrary scores are not probabilities. Provider failure must be bounded; every transcript identifies source; low-confidence text never becomes automatically confirmed speech.

## Existing components to reuse

ASRProvider, orchestration, Meta, Whisper.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Measured routing, source labels, bounded outage behavior. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

No v3 implementation work has begun. Existing components listed above are reusable but do not satisfy v3 acceptance criteria by themselves.

**Changed implementation files:** none for v3 Phase 4. **Database changes:** none. **Phase-specific tests and benchmarks:** pending unless recorded in ../baseline-evaluation.md. Replace this section with actual dated files, test commands/results, measurements, security/accessibility checks and unresolved issues as work progresses.
