# Phase 10 — Accessible experience

2026-12-29. Removed Simple mode at the owner's request. The workshop and settings no longer offer its toggle. Existing browser preferences for Simple mode are cleared when display settings load. Larger controls remains available in Settings for users who want larger touch targets.

2026-12-29. [Recording commands](../decisions/0035-recording-commands.md) add hands-free control and visible listening status. Button controls remain available. Testing with speakers with atypical speech, false triggers, device support and motor accessibility remain open.

2026-12-29. [Workshop navigation](../decisions/0034-workshop-navigation.md) keeps recording controls available across signed-in tools. The status bar announces stage changes separately from the timer. It offers a direct return to review without moving focus when a result arrives. Screen reader and participant evaluation remain open.

2026-12-29 · [Word review and replay](../decisions/0033-communication-trials.md) support keyboard selection, replacement and local review timing. Real-user speed and accessibility outcomes remain open.

The simplified workshop uses a centered recording control, direct speech language settings and optional typing. Accept suggestion and Save changes confirm the current wording. Save to vocabulary keeps a reusable phrase independently of speech approval. The design prioritizes a consistent reading order across screen sizes over simultaneous recording and playback panels. Usability with intended speakers still requires participant evaluation.

**2026-12-28 · Gate A engineering.** Keyboard preview, saved wording, retaining the editor, replay revocation and confirmed history exercised in Chrome. Physical accessibility testing remains open. [Details and limits](../decisions/0030-local-voice-review.md).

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

2026-12-27. The [public header and shortcuts](../decisions/0029-frontend-redesign.md#public-header-and-shortcuts) include checks for all three animations with reduced motion toggled. Reviewed the mint sample edit in light, dark, high contrast and enlarged text modes. The icons are decorative and have visible text alternatives.

2026-12-27. The [symbol and motion revision](../decisions/0029-frontend-redesign.md#symbols-and-navigation) keeps labels visible and retains custom card symbols. A Chromium check verifies the Write shortcut responds to changes in reduced motion. A separate local speech stub exercised the decorative playback animation. Participant review of symbol recognition remains open.

2026-12-27. The [sample edit](../preview/message-review.png) uses stationary buttons, a single example message and keyboard focus on the selected word. Local Chromium checks covered rapid clicks with motion enabled and height stability across step changes. A light default retains saved appearance choices and the self-contained offline writer. See [test coverage and remaining limits](../decisions/0029-frontend-redesign.md#local-verification).

2026-12-27. The [navigation revision](../decisions/0029-frontend-redesign.md#navigation-and-composition) adds section tracking, a compact menu at enlarged account text sizes, responsive workspace layouts and login visibility controls. Chromium review exposed a tablet overflow in the account illustration. The fix confines the rotation to the inner drawing and extends login reflow coverage. Screen reader announcements and motor comfort still need participant review.

2026-12-27. The [motion revision](../decisions/0029-frontend-redesign.md#motion) adds a keyboard-accessible pause button and a still fallback. The browser suite checks reduced motion and selection of each walkthrough step. Physical device motion comfort remains unverified.

2026-12-27. [Interface refresh and test evidence](../decisions/0029-frontend-redesign.md) adds public reflow, menu focus, sample consistency and confirmation checks to the existing workflow. Physical devices, assistive technology, listening and intended-user review remain outstanding.

2026-12-12. [Inspection register](../phase10-findings.md) preceded implementation. The communication workspace, board, navigation, guide, settings and shared controls now support device layout choices, account display preferences, separate evidence and review, manual and live capture controls and local written communication. No schema or endpoint change.

[Engineering results](../phase10-results.md) include files, risks, regression counts, performance observations and individual acceptance decisions. Apply the [design guidelines](../accessibility-guidelines.md) and complete the [owner protocol](../phase10-manual.md) before reassessment. Keep all original criteria and earlier evidence obligations. No full verification or Phase 11 authorization.

## 2026-12-28 · Gate A engineering

The workshop separates model choices, cloud permissions and original replay. [Speech choices and remaining evaluation](../decisions/0031-speech-options.md).
