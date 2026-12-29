# Phase 4 — Advanced multi-model ASR

2026-12-29 · [ADR 0033](../decisions/0033-communication-trials.md) adds optional local checking for short Meta batch results and a matched offline comparison. Synthetic wiring evidence only.

**2026-12-28 · Gate A engineering.** Provider outputs are bounded. All-zero PCM abstains before Whisper decode. A usable secondary result preserves both candidates and an uncertainty indicator. [Details and limits](../decisions/0030-local-voice-review.md).

**Priority/class:** M/R / high. **Prerequisites/dependencies:** Phase 2 engineering verified; Phase 3 infrastructure verified; target-speaker access pending. **Status:** Phase 4A VERIFIED for Gate A engineering after final regression; Phase 4B BLOCKED on authorized data. Gates B and C are not verified.

## Accepted 4A / 4B distinction

**4A engineering:** extend the existing provider and orchestration boundary; run one real, licensed local model on a bounded CPU; report truthful capabilities/readiness/errors; preserve consent, source transcript and original audio lineage; use deterministic routing, uncalibrated uncertainty and the Phase 3 scorer on typical speech. This work is independently permitted under Gate A.

**4B effectiveness:** every original measured-routing, comparison, specialized-model, multilingual/atypical recognition, calibration and preprocessing-benefit criterion remains mandatory. Begin only after project-specific target-speaker dataset permission, locked speaker-disjoint partitions, actual eligible model availability and held-out validation/test data. Gate B remains unverified. Wav2Vec2, specialized models, personalized routing and streaming are capability/evidence investigations, not activated features; Phase 5 adaptation is separate.

## Objective and technical requirements

Retain provider abstraction. Evaluate current Meta Muse, Whisper/faster-whisper, Wav2Vec2, multilingual and streaming models, and legally suitable specialized models. Support primary/secondary/personalized paths, configurable quality/language/resource-aware routing, N-best and word evidence where genuinely exposed, alignment, disagreement, timeouts, circuit breakers, and explicit fallbacks. Avoid running all models for all clips. Route with measured accuracy/latency/cost; clarify or abstain when evidence is weak. Calibrate uncertainty from evaluation data; arbitrary scores are not probabilities. Provider failure must be bounded; every transcript identifies source; low-confidence text never becomes automatically confirmed speech.

## Existing components to reuse

ASRProvider, orchestration, Meta, Whisper.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Measured routing, source labels, bounded outage behavior. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings — 2026-12-05

Reused `ASRProvider`, registry, Meta adapter/HTTP retries, local Whisper adapter, `asr_orchestration`, `audio_service`, `uncertainty_service`, transcription API, vocabulary query, Phase 3 scorer and existing communication controls. The old local path could download a Hub model implicitly, reloaded it for each request and marked mere import as live; the Meta adapter advertised every UI language. The secondary readiness check ignored missing artifacts, and API error wrapping hid provider failure type. The evidence package did not preserve primary transcript text. These assumptions were corrected under [ADR 0007](../decisions/0007-phase4-asr-provider-routing-and-evidence.md).

Local CTranslate2 Hindi weights ran on CPU INT8 in isolated `.venv-asr` with faster-whisper 1.2.1/CTranslate2 4.9.2. A single real Hindi clip returned Devanagari text in 12.21 s, with 12 word timestamp entries and one raw segment log probability. Final decoding pins temperature 0 and beam size 5. The final 10-clip paired typical FLEURS run had 10/10 successful and zero failed, timed-out, empty or abstained outputs in each condition. Normalized WER was 34/185 (18.38%) and CER 66/996 (6.63%) for both original and normalized input; strict WER 56/185 (30.27%), CER 88/996 (8.84%), exact match 0/10. Normalized WER by language: English 5/90 (5.56%), Hindi 29/95 (30.53%). Original mean ASR/end-to-end latency 5.971/5.971 s, normalized 5.305/5.308 s; mean real-time factor 0.823/0.670. Process peak working set was 1,058,070,528 bytes and model constructor time 2.138 s. The timing difference includes cold start/order effects and is not proof normalization improves speed. Sample-level rows are outside Git; see [Phase 4 baseline](../phase4-baseline-results.md).

No atypical-speech run, external-provider run, dual-provider comparison, calibrated correctness, measured routing threshold, streaming or N-best capability is claimed. The upstream FLEURS revision/speaker IDs and CT2 conversion command were not retained. The local subset and model binaries are pinned by SHA-256. Final backend regression was 202 passed, 1 skipped in both the isolated local-ASR runtime and default runtime; TypeScript, production build and authenticated synthetic-microphone browser script passed. No schema migration or model download was made. Existing server confirmation and storage/cloud permission checks remain required.

## 2026-12-28 · Gate A engineering

Optional bounded gain and single-provider final recognition preserve source evidence. [Speech choices and remaining evaluation](../decisions/0031-speech-options.md).
