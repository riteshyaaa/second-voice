# Phase 12 — Board and partner mode

**Priority/class:** M/O / medium. **Prerequisites/dependencies:** 10, 11, 14. **Status:** IN PROGRESS. 12A engineering only. 12B blocked.

## Objective and technical requirements

Extend categories, favorites/frequency, cards, vocabulary, shortcuts, search, quick needs, text, editing/organization and optional user-controlled contextual suggestions. Provide large partner display and, if justified, temporary authorized QR/session join with confirmed-only sharing, revocation, expiry, indicators and termination. Never expose raw audio, private transcripts/history by default; do not claim emergency-service contact without implementation. Test no-ASR use and cloud independence, partner authorization and revocation.

## Existing components to reuse

Cards and tap-to-speak.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

No-ASR communication, confirmed-only revocable partner sharing. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

2026-12-12. [ADR 0019](../decisions/0019-phase12a-boards.md) permits only independent board work. Selection now opens review. The original tap speech implementation remains behind explicit confirmation. [Results and files](../phase12a-results.md) cover no-ASR presentation, exact speech authorization, private separation and tests. No schema changes.

12B requires [security evidence](../security-threat-model.md), explicit approval and remaining prerequisites. Keep all original requirements above including organization, frequency, contextual option review, revocation and expiry. See [manual checks](../phase10-manual.md). Overall acceptance pending.
