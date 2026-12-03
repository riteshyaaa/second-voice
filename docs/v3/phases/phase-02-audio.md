# Phase 2 — Advanced audio intelligence

**Priority/class:** M / high. **Prerequisites/dependencies:** 0–1. **Status:** NOT STARTED.

## Objective and technical requirements

Improve capture, format/size/duration validation, sample/channel/volume normalization, noise/clipping/silence/quality analysis, adaptive VAD, streaming buffers and configurable segmentation. Evaluate FFmpeg, Librosa, PyTorch audio, Silero/WebRTC VAD, and suitable denoisers against real needs. Preserve low-volume speech and long pauses; never aggressively remove atypical speech. Retain original audio and derivative provenance. Compare original and enhanced audio before production routing. Reject invalid/oversized uploads safely; guide users without blame. Score processing consistency and retention/consent.

## Existing components to reuse

Recorder, audio_service, audio_intelligence, derivatives.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Safe validation, atypical pause protection, original/derivative comparison. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

No v3 implementation work has begun. Existing components listed above are reusable but do not satisfy v3 acceptance criteria by themselves.

**Changed implementation files:** none for v3 Phase 2. **Database changes:** none. **Phase-specific tests and benchmarks:** pending unless recorded in ../baseline-evaluation.md. Replace this section with actual dated files, test commands/results, measurements, security/accessibility checks and unresolved issues as work progresses.
