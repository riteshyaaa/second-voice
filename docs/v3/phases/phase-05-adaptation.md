# Phase 5 — Personalized recognition and adaptation

2026-12-29 · [Two-save spelling reuse](../decisions/0033-communication-trials.md) supersedes one-save automatic aliases. Conflict questions and explicit saved phrases remain available. Training remains blocked.

**2026-12-28 · Gate A engineering.** Optional personal drafts use approved corrections or saved phrase matches. Deletion and profile settings affect fresh reviews. No audio training. [Details and limits](../decisions/0030-local-voice-review.md).

**Priority/class:** M/R / high. **Approved dependencies:** 5A/5B engineering: Gate A, Phases 1-2, Phase 3 infrastructure, Phase 4A and applicable consent/security/privacy checks. 5C retains original Phases 3-4 evidence, consent and held-out data, plus verified checkpoint and compute. See accepted [ADR 0008](../decisions/0008-phase5-personalization-milestones-proposal.md).

## Approved milestones (owner approval recorded 2026-12-06)

- **5A VERIFIED FOR GATE A ENGINEERING (2026-12-06):** Optional calibration, separate revocable consent, confirmed references, contextual profile and correction controls. Current task only; evidence and limits are in [Phase 5A results](../phase5a-results.md). Engineering tests do not establish target-speaker benefit.
- **5B IMPLEMENTED for Gate A engineering (2026-12-06):** Private consent-aware dataset snapshots, versioned test-only config, fixed subprocess test trainer, bounded jobs, synthetic artifact registry, revocation/deletion and fail-closed evaluation decisions. Verification and limits are in [Phase 5B results](../phase5b-results.md). No neural training or active personalized model.
- **5C BLOCKED:** Real acoustic adaptation, separate validation/final target evaluation and evidence-backed activation. No acoustic model may be activated without required evidence.

All original requirements below remain mandatory. Gate B/C remain unverified; Phase 6 is outside scope.

## Objective and technical requirements

Offer short, optional, accessible, resumable calibration with customizable durations, everyday/user-selected words, quality checks, user-confirmed references, explicit training consent, and progress. Keep basic communication available without calibration. Improve retrieval using vocabulary, pronunciation variants, confirmed corrections, phrases, language preferences, and contextual terms. Evaluate LoRA/PEFT, speaker adapters, feature/lightweight acoustic fine-tuning and contextual biasing with actual GPU, memory, sample and licensing needs. If feasible, build consented data prep/validation, bounded background training/cancel/recovery, config and experiment tracking, artifact storage, versioning, held-out evaluation, model isolation, registry, rollback, deletion, and baseline fallback. Activate only measured improvements without unacceptable regressions; never promise a fixed gain or leak users' data.

## Existing components to reuse

Vocab, corrections, calibration schema.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Optional calibration; train only if feasible; gated model promotion. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

The 2026-12-05 [focused assessment](../phase5-personalization-assessment.md) established the reusable services and found the cloud demo consent gap, unbounded/provisional context, incomplete correction forgetting and misleading acoustic UI. The owner then approved ADR 0008. Phase 5A implemented those controls and optional calibrated-reference recording while preserving baseline communication and the confirmation gate. Exact code/schema/API changes, checks and limits are in [Phase 5A results](../phase5a-results.md).

Phase 5B infrastructure, training lifecycle, synthetic registry and activation refusal are implemented under [ADR 0009](../decisions/0009-phase5b-test-lifecycle.md). Phase 5C real acoustic training/evaluation remains blocked by authorized target recordings, verified trainable checkpoint/environment, suitable compute and separate validation/final evidence. No Gate B/C effectiveness or release claim follows from 5A/5B checks.

## 2026-12-28 · Gate A engineering

Repeated consistent spellings can bias explicit local recognition. Revocation changes future hints. [Speech choices and remaining evaluation](../decisions/0031-speech-options.md).
