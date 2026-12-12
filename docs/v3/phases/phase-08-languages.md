# Phase 8 — Multilingual/code-switch communication

**Priority/class:** M / high. **Prerequisites/dependencies:** 3–4 and 6; verified Phase 7 engineering transport/privacy/confirmation subset may be reused for independently testable language controls per accepted [ADR 0014](../decisions/0014-phase8-engineering-entry.md). **Status:** IN PROGRESS, engineering subset only.

## Objective and technical requirements

Improve identification, hints/selection, code switching, mixed scripts, useful transliteration, normalization, multilingual vocabulary, language-aware routing/reconstruction/uncertainty and TTS pronunciation. Preserve chosen language; translate only explicitly and confirm separately. Evaluate English, Hindi and Hinglish independently. Add other Indian languages only with suitable models and evidence; unsupported languages must be transparent. Preserve names and critical entities.

## Existing components to reuse

language_service, hints, multilingual UI.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Separate en/hi/hinglish measures and critical-entity retention. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

**Engineering subset implemented, 2026-12-06:** The communication workspace now offers explicit English, Hindi and Hinglish selection, saves the selected preference, and prevents switching language while a recording or reconstruction is active. The selection remains separate from the ASR-reported language; recognition no longer silently overwrites the user's selected language. Batch and streaming paths receive the selected hint. Hinglish is routed to automatic ASR language detection because the existing local Whisper contract has no native Hinglish language ID. Translation remains explicit and separately confirmed; no automatic translation was added. The helper presents an unknown provider language as unsupported instead of relabelling it as English. The existing transcript, reconstruction and exact confirmation flow remain in place.

**Files changed:** `frontend/app/communicate/[sessionId]/page.tsx`, new `frontend/lib/language.ts`, new `frontend/tests/language.test.ts`, and this plan. **Database/API:** none; the existing preferences API stores the selection. **Phase-specific test:** the helper tests verify the three offered routes, Hinglish auto routing and transparent unknown-language labelling. Full frontend tests, TypeScript and production build results are recorded in the build log.

This is interface/routing engineering, not a language-quality evaluation. No new local inference, model, translation engine, transliteration or pronunciation feature was added. English, Hindi and Hinglish accuracy, code-switch detection quality, mixed-script handling, names/entity preservation, meaning preservation, communication effort and TTS pronunciation remain unverified. No other Indian language is claimed. Phase 8 overall remains IN PROGRESS; empirical effectiveness requires authorized, held-out evidence and Gate B where applicable.

## 2026-12-06 engineering continuation

[ADR 0015](../decisions/0015-phase8-language-evidence-and-consent.md), [capability registry](../language-capabilities.md) and [dated results](../phase8-results.md) record the scope, local inference, checks and limits. The UI now offers automatic detection; it separates speech language and advisory writing script from recognition language, and allows an explicitly requested, labelled translation in the editable draft. ASR-reported language is separate from user selection. Unsupported script conversion is not silently attempted. The translation API requires request permission before cloud text transfer and fails explicitly on provider error. The text detector can return unknown; NFC/whitespace formatting has its own version and never replaces source transcripts. Decimal and Romanized negation guards received focused synthetic coverage. No schema, provider or model was added. The original acceptance criteria above remain unchanged: Phase 8 overall is **IN PROGRESS**, and all effectiveness, true code-switch, transliteration-quality and pronunciation requirements remain open.
A later bounded addition exposes a separate exact Hindi Devanagari/Roman spelling preview. Unknown words or mixed script return unavailable, preserving source and editor. This does not satisfy general transliteration or language effectiveness criteria.
