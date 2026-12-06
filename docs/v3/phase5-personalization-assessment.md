# Phase 5 focused personalization assessment

Prepared 2026-12-05 against checkpoint `5a66974453e5e669a87df07c7186da023f6c56d9`. This is a focused source and prerequisite review, not a repeat repository audit or a new execution benchmark. Historical v2 phase numbers inside code are not v3 milestone verification. Implementation awaits [ADR 0008](decisions/0008-phase5-personalization-milestones-proposal.md) approval.

## Reusable implementation and gaps

| Area and current source | Present behavior | Phase 5 gap / proposed action |
|---|---|---|
| `backend/app/services/personalization_service.py` | Owner-filtered vocabulary/correction maps; repeated word-swap counts; ambiguity flags; relevant vocabulary/history selection; review and usage counts | No versioned whole-profile snapshot or separate use-personalization control. Several DB scans use `.all()` before output caps. Text corrections are not learned acoustic pronunciation. |
| `backend/app/models.py`: UserPreference, VocabularyEntry, Correction, CommMemory, ProfileRevision, LearningEvent | Language/script preferences, entry versions, provenance labels, saved corrections, revision journal | No explicit speaker-profile identity/consent epoch. `learning_enabled` controls new learning, not all use of stored context. Generic provenance strings cannot certify each source's confirmation/consent history. |
| `backend/app/api/memory.py` | Owner-scoped vocabulary and memory CRUD, pre-edit revisions and rollback; review/export | Deleting an entry does not remove its snapshots/events; there is no unified correction edit/delete route. Memory is stored/reviewable but `retrieve_context` does not query `CommMemory` for saved phrases. Export omits some learning/correction/revision/calibration data. |
| `backend/app/api/feedback.py` | Explicit confirmation can optionally save learning; feedback can explicitly save an edit; disabled learning suppresses `_learn`; rejection events are opt-in and not used as correction rules | Make explicit learning approval traceable. A feedback save is not an acoustic reference confirmation. Deleting a LearningEvent does not delete its Correction or all derived influence. Audit rejected-content exclusion across all sources. |
| `retrieve_context` / `vocab_map` | Prompt context caps: 20 vocabulary terms, five history items, five pattern hints; language and overlap scoring; recorded selection reasons | Full swap map and source queries are unbounded; provisional entries remain usable; ASR prompts bypass this retrieval. Add approved-only bounded retrieval with character/token budgets and deterministic versioning. Ambiguous mappings must remain alternatives, not an unquestioned spelling. |
| `backend/app/api/transcription.py`, `asr_providers.py` | Owner's vocabulary passed to Phase 4 provider; local Whisper uses at most 20 terms in an initial prompt; cloud permission enforced by main transcription/orchestration | API selects all vocabulary regardless of approved status/language/context and has no distinct private-context permission. Cap before provider call and record selected profile/version. Whisper prompts bias decoding; they do not train weights. |
| `backend/app/api/reconstruction.py` | Retrieves personal context, respects `use_history`, main cloud reconstruction permission, original transcript and confirmation boundaries | Add the same profile authorization/use toggle at all personal-context consumers. Distinguish new-learning opt-out from disabling existing context. |
| CalibrationClip and settings onboarding preview | Schema only: user/audio link, prompt, generic false-default consent and status. Settings explicitly describes a preview with no calibration performed | No collection endpoint, confirmed reference, separate storage/training/research grants, pause/resume session, dataset version or revocation-to-model linkage. Do not interpret old `consent_granted` as training approval. |
| `frontend/lib/audio.ts` Recorder and communication audio workflow | Existing start/stop/pause/resume/cancel wrapper, microphone cleanup and WAV conversion; communication exposes recording/cancel controls | Reuse this wrapper for calibration playback/reference review and persisted session state. Recorder methods alone do not establish an accessible complete calibration workflow. |
| `frontend/app/learn/page.tsx`, `frontend/app/vocabulary/page.tsx` | Learning page consumes real review/stats. Vocabulary page fetches real entries and writes user terms | Vocabulary also displays static seed examples/counts and “Model Dual-Vocal 3.4”/acoustic claims; switches are local state and cache-purge toast performs no deletion. Export catch reports success after failure. The entered pronunciation `sound` is not persisted as a typed variant relation. Replace these claims/controls within focused 5A UX work. Learning page promises underlying correction removal without a corresponding correction route. |
| `backend/app/api/evaluation.py`, `services/evaluation_harness.py` | Deterministic supplied-text study and interaction counters; existing rules-vs-vocabulary comparison | No acoustic training/inference in that study. “Leakage” checks apply another supplied vocabulary to text; they are not authorization or source-audio split proof. Acceptance/reuse counts are not WER or correctness. Use Phase 3 for real recognition scoring. |
| `backend/app/research/phase3.py` | Private manifests, permissions, checksums, provenance, speaker/session/utterance leakage rules, strict/normalized WER/CER, bounded benchmark and aggregate redaction | Personalization protocol currently has calibration/evaluation only. Add versioned training/validation/final-test separation and mandatory session/source/utterance checks for speaker datasets. Add current account consent; a corpus permission flag cannot replace it. |
| `backend/app/api/settings.py`, sessions/audio retention | Owner-scoped account deletion covers existing corrections, learning, revisions, calibration rows and owned original/derivative audio; revocation and expiry remove stored recordings | Future datasets/jobs/checkpoints/model caches and exports must join deletion/retention workflows at introduction. Active jobs must be invalidated before artifact cleanup. Existing file/DB crash and backup limits in ADRs 0002/0004 remain. |
| Phase 4 providers/orchestration and `uncertainty_service.calibration_status` | Bounded baseline inference, resource checks, provenance, no calibration claim | No private model registry/activation route. Score calibration status is about statistical confidence, distinct from recording a speaker calibration session. Reuse the provider extension; never label contextual text as a trained model. |

## Focused privacy and truthfulness findings

The legacy `POST /api/v1/evaluation/pipeline-demo` calls `reconstruction_service.suggest` with the user's vocabulary and no per-request cloud-consent parameter. That service chooses Meta when credentials are configured. Its `transcript` argument is a URL query parameter, increasing access-log exposure. The normal reconstruction endpoint has a consent guard; the demo lacks it. This is a source-confirmed consent-boundary gap, not evidence that data was transferred in this review. No provider was called and no credentials were used. Before any configured cloud use of the demo, enforce the same consent contract or make the demo explicitly local-only; cover it with a transport-spy regression. The route cannot be used as proof of privacy verification.

The vocabulary screen's static model and acoustic-learning statements conflict with actual capability. These are high-priority known truthfulness/deletion-UX debt, not proof of trained artifacts or actual deletion. No evidence of a new active-storage incident or cross-user transfer was established by this source review. Do not dismiss a confirmed active privacy defect because 5A/5B approval is pending; remediate it under the permanent safety rule before new feature work.

## Existing tests to extend, not rerun for this assessment

- `test_personalization.py`: saved vocabulary reuse and user isolation.
- `test_profile.py`: vocabulary provenance/edit versions, memory edits and correction ambiguity.
- `test_adaptation.py`: contextual retrieval caps, history opt-out, false-personalization counters and rollback. Its name does not imply neural training.
- `test_personalization_review.py`: review surfaces, rejection statistics, calibration false-default consent.
- Phase 3 manifest/split/scoring, Phase 4 provider/fallback, audio consent/account-deletion and server speech-confirmation tests are integration anchors.

No test suite or browser/build was run for this documentation-only assessment. The prior Phase 4 result (202 passed, one skipped in each backend environment) remains historical evidence and does not verify Phase 5 features. Affected suites, migration checks and real browser verification are required after approved implementation.

## Checkpoint inspection performed

Only public model metadata and the existing local safetensors header/config were read; no Torch/model deserialization, download, conversion or training occurred. Local `models/whisper-small-hindi/model.safetensors` has 966,995,080 bytes, 479 tensors, 241,734,912 stored tensor elements, all F32; config names `WhisperForConditionalGeneration`, 12 encoder/12 decoder layers, dimension 768, historical Transformers 4.39.3. That historical config version is not a recommendation to install it. The previously recorded local SHA-256 matches the upstream file's published LFS SHA-256 at revision `0ca80ceeacb21aeb5e231a1c7a4f29bd08723fd5`. This establishes a stronger checkpoint candidate; compatibility, safe loading and training remain unverified. See [model/resource research](phase5-adaptation-methodology.md).

## First-action report

| Requested report item | Current result |
|---|---|
| 1. Components reused | Reuse targets identified above; no replacement system implemented. |
| 2. Architecture | Proposed layered contextual profile, optional calibration, isolated training and private lifecycle in ADR 0008/design. |
| 3. Model research | Existing Hindi Transformers candidate, multilingual Whisper tiny/base, English Wav2Vec2 and restricted MMS comparison documented. |
| 4. Hardware | Existing i5/15.6 GiB CPU inference evidence reused; training memory is estimated, not measured. No CUDA GPU assumed. |
| 5. Features implemented | None in this first action; assessment and reviewable design only. |
| 6. Dependencies added | None. No training runtime or unsafe sidecar activated. |
| 7. Files changed | ADR 0008, this assessment, personalization design, adaptation methodology; Phase 5 plan, status, build log, roadmap, acceptance, system design, evaluation, licensing, debt and API notes. |
| 8. DB/API changes | None; proposed additions and compatibility/deletion obligations are documented. |
| 9. Actual checks | Source review, public metadata comparison and safe local checkpoint-header inspection; documentation integrity checked separately in build log. No regression rerun. |
| 10. Contextual evaluation | No new performance run; existing text fixtures establish mechanics only. |
| 11. Real training | Zero runs, zero new model artifacts. |
| 12. Held-out evaluation | Zero authorized target-speaker samples evaluated; no new metrics. |
| 13. Consent/isolation | Existing safeguards and gaps assessed, proposed controls unimplemented/unverified. No private data sent externally. |
| 14. Milestones | 5A/5B implementation BLOCKED pending dependency approval; 5C BLOCKED on original evidence, data and training prerequisites. |
| 15. External dependencies | Owner decision; authorized data/consent and partitions; compatible safe training stack/checkpoint; measured resources; real evaluation and export evidence. |
| 16. Gates | Gate B and C NOT VERIFIED; no new Gate A verification claimed. |
| 17. Phase 6 | Not started or authorized by this task; no readiness assertion follows from this proposal. |
