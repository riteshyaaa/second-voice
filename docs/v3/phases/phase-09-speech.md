# Phase 9 — TTS and voice personalization

**Priority/class:** M/O / high. **Prerequisites/dependencies:** 6, 8; voice-owner consent for banking. **Status:** IN PROGRESS under ADR 0016.

## Objective and technical requirements

2026-12-28 · [ADR 0032](../decisions/0032-local-hindi-playback.md) adds optional Hindi output in local development. Keep target-language listening tests and licensing review open before release.

Evaluate providers/local models for quality, language/pronunciation, latency, cost, license, privacy and offline use. Support multiple voices, rate, supported pitch/volume, replay/pause/stop, pronunciation dictionaries, appropriate streaming playback and truthful fallback. Investigate voice banking/cloning only with voice-owner authorization, explicit consent, isolated secure artifacts, deletion, abuse prevention and provider-policy compliance. Never require cloning for basic communication. Only confirmed or explicitly user-authored text speaks; stop immediately and prevent unauthorized artifact access.

## Existing components to reuse

tts_service, browser speech, gate.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Confirmed-only speech, truthful fallback, stop and locale checks. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

2026-12-12. [ADR 0016](../decisions/0016-phase9-speech.md) permits engineering only. [Results](../phase9-results.md) assess each of the 13 criteria and give real English measurements and owner listening steps. [Capability registry](../tts-capabilities.md) records provider, pronunciation and banking decisions. [Build log](../build-log.md) records files, migration and test results. No criteria removed.

Next evidence needed includes physical listening and stop timing, actual Hindi and mixed synthesis, target-speaker communication effort and a reviewed phonetic provider contract before dictionary implementation. No voice banking authorized. Gates B/C remain open.
