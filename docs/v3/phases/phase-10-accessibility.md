# Phase 10 — Accessible experience

**Priority/class:** M / critical. **Prerequisites/dependencies:** 0, 6, 9. **Status:** IN PROGRESS. Independent engineering permitted by [ADR 0017](../decisions/0017-phase10-accessibility.md).

## Objective and technical requirements

Audit frontend first, then design consistent mobile-first desktop/tablet/mobile UI with large recording controls, clear states, original/suggestion/uncertainty, accept/edit/reject/clarify/confirm/speak, replay/stop, quick board and typing. Provide contrast/font/motion/timing options, large targets, keyboard/screen-reader/switch access, visible focus, ARIA forms, one-handed practicality, simple/advanced modes. Target WCAG 2.2 AA; no color-only information or forced onboarding. Run automated and manual accessibility checks; seek consenting user/professional feedback where possible.

## Existing components to reuse

Workshop, board, design tokens.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Keyboard/screen-reader/mobile checks toward WCAG 2.2 AA. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

2026-12-12. [Inspection register](../phase10-findings.md) preceded implementation. The communication workspace, board, navigation, guide, settings and shared controls now support device layout choices, account display preferences, separate evidence and review, manual and live capture controls and local written communication. No schema or endpoint change.

[Engineering results](../phase10-results.md) include files, risks, regression counts, performance observations and individual acceptance decisions. Apply the [design guidelines](../accessibility-guidelines.md) and complete the [owner protocol](../phase10-manual.md) before reassessment. Keep all original criteria and earlier evidence obligations. No full verification or Phase 11 authorization.
