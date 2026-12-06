# ADR 0008: Phase 5 contextual personalization and acoustic adaptation milestones

**Status: ACCEPTED by the owner (approval recorded 2026-12-06).** Prepared 2026-12-05. Phase 5A and 5B are independently authorized engineering milestones under Gate A. The current implementation task is Phase 5A only. No real training, acoustic activation, external data transfer or release is authorized.

## Original prerequisite and accepted adjustment

The accepted roadmap and Phase 5 plan require **Phases 3–4, consent and held-out data**. ADR 0003 explicitly adopted the Phase 0 to Phase 1 gate change; ADR 0007 separately permits Phase 4A and explicitly excludes Phase 5 adaptation from its decision. Neither establishes an independent Phase 5A/5B prerequisite. The owner explicitly approved the following dependency adjustment. All original requirements are preserved.

Accepted dependency adjustment:

> Permit Phase 5A speaker-calibration/contextual-personalization engineering and Phase 5B adaptation-infrastructure/lifecycle engineering after verified Gate A, Phases 1–2, Phase 3 engineering infrastructure and Phase 4A, without requiring completed Phase 3 target-speaker evaluation or Phase 4B. Every collection, storage and processing action still requires its applicable consent. Phase 5B may use only an explicitly labelled deterministic test trainer until real-training prerequisites are met. Preserve the existing Phases 3–4 evidence, authorized target-speaker data, verified trainable checkpoint, separate validation/final evaluation and consent prerequisites for Phase 5C acoustic adaptation and for any real personalized-model activation or effectiveness claim. Phase 5B verification does not satisfy those prerequisites.

Approval changes only the prerequisite for the specified engineering milestones. Appropriate compute resources are also required for Phase 5C. Gate B and Gate C remain unverified, every original Phase 5 criterion remains mandatory, and Phase 6 is outside this task. If a critical active safety/privacy defect is confirmed, address it before any new feature irrespective of milestone placement.

| Milestone | Approved engineering scope | Evidence required for verification |
|---|---|---|
| 5A | Optional accessible calibration; separate consent; confirmed reference text; bounded, versioned and reviewable contextual profiles; baseline communication without personalization | Calibration/consent/ownership tests, contextual retrieval and exclusion tests, deletion tests, relevant browser and regression checks. Synthetic cases establish mechanics only. Target-speaker benefit remains Gate B. |
| 5B | Consent-aware private dataset preparation; versioned config; isolated bounded job interface; test trainer; private model registry; evaluation/activation gates; rollback, revocation and deletion; baseline provider extension | Fake-trainer lifecycle and cross-user tests, split/leakage checks, artifact integrity, cancellation/recovery, migration and regression evidence. No test artifact may be loaded by runtime ASR or promoted as a real model. |
| 5C | Authorized acoustic training, actual inference/export validation, appropriate target-speaker comparison and activation/rejection | Original Phase 3/4 evidence prerequisites, lawful data/consent, verified checkpoint/environment, train/validation/final partitions, actual training, lineage and measured benefits/regressions. Remains BLOCKED. |

## Accepted architecture

Extend the modular monolith and existing `personalization_service`, vocabulary/correction/memory tables, profile revisions, calibration schema, audio lifecycle, Phase 3 scorer and Phase 4 providers. The [focused assessment](../phase5-personalization-assessment.md) distinguishes implemented code from placeholders. The [design](../phase5-personalization-design.md) specifies storage, APIs, consent and lifecycle; the [methodology](../phase5-adaptation-methodology.md) records checkpoint research and evaluation.

1. General ASR remains usable independently. A separate contextual profile selects user-approved vocabulary, phrases, language choices and explicit pronunciation spellings. Textual correction patterns are contextual evidence, not measurements of acoustic speech characteristics.
2. A profile version identifies each authorized source and applied consent revision. Bound retrieval by count and total prompt length, filter provisional/rejected/unconfirmed content, and keep history use distinct from learning and recognition-personalization use. Cloud permission must cover the personal context sent; otherwise omit it or use the authorized local path.
3. Calibration is optional and short. Record/pause/resume/cancel, playback and explicit reference confirmation precede eligible sample submission. Storage, personal training and research are separate revocable purposes; no training or research opt-in is inherited from historical flags. Save/resume requires authorized retention. No recording count guarantees suitability.
4. Training runs in an isolated process outside interactive request execution, with explicit deadlines, resource caps and private artifact roots. Persist state with the existing DB/migration architecture. No distributed queue or MLOps platform is introduced. Dry runs validate configuration/consent; a deterministic test trainer creates test metadata, never purported weights or loss curves.
5. Model and evaluation records are owner-scoped. Real activation requires valid consent, trusted real evaluation, matching model/dataset/config hashes, compatibility and a validation-based eligibility decision. Final test data cannot select a candidate. An owner then chooses activation. Revocation or missing/invalid artifacts selects baseline; rollback rechecks eligibility and consent.
6. A future trained Whisper adapter requires an original trainable checkpoint. CTranslate2 `model.bin` remains an inference artifact. The proposed serving path is a separate authorized merge/export followed by CTranslate2 conversion and real parity/regression evaluation. Do not claim export support for a particular adapter until measured. No such action is authorized in the current Phase 5A task.
7. Existing confirmation and original-audio/transcript rules remain in force. Personalization never confirms a candidate or supplies acoustic evidence for reconstructed text.

## Alternatives and trade-offs

- Waiting for all target data before any 5A/5B implementation would have preserved the original single-phase dependency but delayed independently testable consent and lifecycle controls. The owner chose the narrower engineering adjustment recorded above.
- Training the existing CT2 INT8 binary is not a supported trainable-checkpoint strategy. Full fine-tuning, large multilingual checkpoints and cloud GPU jobs add memory, privacy and deployment costs without a usable target dataset now.
- Prompt biasing is the initial useful method after approval; LoRA is a later experimental candidate, not a chosen effective treatment for atypical speech. Keep a no-context baseline and measure false insertions and private-name leakage separately.
- Per-user full model caches or a new vector database are unnecessary initially. Reuse bounded SQL retrieval and one bounded private model lease, with baseline fallback when unavailable.
- Do not retrofit old generic consent or acceptance-rate counters into training permission or accuracy evidence. Migration must fail closed for historical calibration rows.

## Decision record and verification

The original 2026-12-05 proposal changed no application code, schema, dependencies, private manifests or model weights. No tests were rerun, training performed or evaluation results produced. Approval is now recorded here and in the roadmap; Phase 5A engineering implementation and checks are recorded in [results](../phase5a-results.md). Phase 5B has not begun. Exact existing and proposed checks are in the linked design; this ADR is not verification of those checks.
