# Phase 11 — Offline/PWA

**Priority/class:** M/R / medium. **Prerequisites/dependencies:** 10, 14. **Status:** NOT STARTED.

## Objective and technical requirements

Use Next.js-compatible installable PWA, offline shell/service worker, IndexedDB for authorized boards/phrases/user text, device TTS where available, connectivity indicator, safe sync/conflict handling and local deletion. Distinguish online AI; investigate local ASR only if hardware/models make it practical. Never cache recordings/transcripts without authorization or expose private data via shared caches/devices. Test configured basic use offline, graceful AI failure, dedupe sync, logout protection.

## Existing components to reuse

Board, saved phrases, browser TTS.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Authorized local data, offline basic use, safe sync/logout. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

No v3 implementation work has begun. Existing components listed above are reusable but do not satisfy v3 acceptance criteria by themselves.

**Changed implementation files:** none for v3 Phase 11. **Database changes:** none. **Phase-specific tests and benchmarks:** pending unless recorded in ../baseline-evaluation.md. Replace this section with actual dated files, test commands/results, measurements, security/accessibility checks and unresolved issues as work progresses.
