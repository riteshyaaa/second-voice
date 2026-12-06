# Phase 7 — Real-time streaming

**Priority/class:** M / medium. **Prerequisites/dependencies:** 1, 4, 6; provider streaming proof. **Status:** NOT STARTED.

## Objective and technical requirements

Use appropriate browser audio APIs and WebSockets or justified equivalent for partial/final transcripts and low-latency streaming. Provide push-to-talk, adjustable pauses, manual completion, start/pause/resume/stop/cancel, reconnect, chunk dedupe/sequence, heartbeat, backpressure, bounded buffers, session timeouts and interruption recovery. Model IDLE→RECORDING→TRANSCRIBING→REVIEWING→CONFIRMED→SPEAKING→COMPLETE plus failure/cancel/reconnect. Mark partials clearly; never speak partial/unconfirmed text. Isolate hot path from background jobs. Measure first partial/final/reconstruction/first audio/end-to-end latency and capacity. Require real microphone, no duplicate finals, support slow pauses, no post-cancel speech, and size limits.

## Existing components to reuse

Recorder, ASR providers, session API.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

State machine, reconnect/dedupe, real mic and latency measures. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

No v3 implementation work has begun. Existing components listed above are reusable but do not satisfy v3 acceptance criteria by themselves.

**Changed implementation files:** none for v3 Phase 7. **Database changes:** none. **Phase-specific tests and benchmarks:** pending unless recorded in ../baseline-evaluation.md. Replace this section with actual dated files, test commands/results, measurements, security/accessibility checks and unresolved issues as work progresses.

## Prerequisite assessment, 2026-12-06

The accepted roadmap still requires Phase 6 before Phase 7. Phase 6A engineering controls can be verified without target-speaker effectiveness, while Phase 6B meaning-preservation evidence is still unavailable. Phase 7 transport/state/sequence/backpressure infrastructure is independently testable without asserting ASR or reconstruction accuracy; target-speaker streaming effectiveness is not. [ADR 0011](../decisions/0011-phase7-engineering-dependency-proposal.md) proposes Phase 7A/7B scheduling with every original criterion preserved. It requires owner approval before any dependency change or Phase 7A implementation. **Phase 7 remains NOT STARTED.**
