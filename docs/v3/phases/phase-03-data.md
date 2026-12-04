# Phase 3 — Atypical speech research/data pipeline

**Priority/class:** M/R / high. **Prerequisites/dependencies:** Phase 0 Gate A, Phase 2, dataset permission. **Status:** NOT STARTED. This phase supplies Gate B evidence; Gate B is required before effectiveness claims, not before beginning the research.

## Objective and technical requirements

Investigate UA-Speech, TORGO, Speech Accessibility Project, Indic atypical speech/DAU-KDAH, and FLEURS. Verify source, license, use/redistribution limits, speaker demographics, language, characteristics, recording conditions, and training/evaluation suitability. Do not fetch or redistribute restricted data without authorization; keep sensitive data out of public Git. Build versioned manifests, normalization, metadata validation, train/validation/test splits, speaker-disjoint generalization and held-out personalization evaluation, and leakage detection. Benchmark legally accessible providers with WER, CER, substitution/deletion/insertion, speaker/language scores, latency, and resource use. Document typical-speech limitations. Deliver registry, preprocessing, harness, cards/licensing docs, reproducible baselines. If access is blocked, record it; never relabel typical speech as dysarthric validation.

## Existing components to reuse

Existing evaluation harness, FLEURS clips.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Licensed registry, splits/leak checks, per-speaker metrics. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

No v3 implementation work has begun. Existing components listed above are reusable but do not satisfy v3 acceptance criteria by themselves.

**Changed implementation files:** none for v3 Phase 3. **Database changes:** none. **Phase-specific tests and benchmarks:** pending unless recorded in ../baseline-evaluation.md. Replace this section with actual dated files, test commands/results, measurements, security/accessibility checks and unresolved issues as work progresses.
