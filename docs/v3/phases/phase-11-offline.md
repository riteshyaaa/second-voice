# Phase 11 — Offline/PWA

**Priority/class:** M/R / medium. **Prerequisites/dependencies:** 10, 14. **Status:** IN PROGRESS under [ADR 0018](../decisions/0018-phase11-offline.md).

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

2026-12-12. Independent public writing and a six-choice seed board are implemented. [Results](../phase11-results.md) include the capability matrix, storage inventory, 16 engineering checks, evidence and outstanding work. Follow the [installation and device procedure](../phase11-manual.md) before relying on a specific device.

Frontend changes cover app/manifest.ts, app/write and app/sw.js route handlers, lib/offline.ts, public waveform icons, Header, account settings, communication session, auth/API helpers, Next headers, Docker packaging and auth/Phase 11 tests. FastAPI main middleware and the Phase 1 foundation test cover no-store. No database or package changes.

Before acceptance, verify device continuity, manual accessibility and the full interruption matrix. Obtain separate approval for any local speech authority and a private storage policy before implementing account-bound IndexedDB, local deletion and conflict-safe sync. Keep full Phase 10 and 14 dependencies. No Phase 12 entry.
