# Phase 5 personalization design and lifecycle proposal

Prepared 2026-12-05; implementation update 2026-12-06. **ADR 0008 accepted by the owner, approval recorded 2026-12-06.** The approved engineering dependency adjustment applies to 5A/5B; original evidence prerequisites remain for 5C. Phase 5A implementation is in [results](phase5a-results.md). Phase 5B synthetic infrastructure is in [results](phase5b-results.md) and [ADR 0009](decisions/0009-phase5b-test-lifecycle.md); the real training/serving design below remains prospective for 5C. [Assessment](phase5-personalization-assessment.md) identifies reusable code and gaps; [methodology](phase5-adaptation-methodology.md) covers models/resources/evaluation.

## Separate contextual and acoustic paths

```mermaid
flowchart TD
  R[Communication recording or typed input] --> B[Existing general ASR or manual input]
  U[Owner-approved vocabulary and corrections] --> P[Bounded versioned contextual profile]
  P -->|Authorized prompt hints| B
  B --> O[Preserved source transcript and candidates]
  P -->|Labelled contextual evidence| O
  C[Optional calibration and confirmed reference] --> G[Storage and training consent checks]
  G --> D[Private versioned dataset with isolated partitions]
  D --> J[Isolated bounded training job: 5C blocked]
  J --> E[Real evaluation and export checks]
  E --> M[Owner-isolated eligible model]
  M -->|Owner activation and consent recheck| A[Personalized ASR provider extension]
  A --> O
  A -->|Missing, revoked, incompatible or failed| B
  O --> V[Clarify, edit and explicitly confirm]
  V --> S[Existing server-gated speech output]
```

Basic communication never depends on calibration completion, profile existence, training, an external provider or a GPU. The same original audio, subject to retention permission, and earlier source transcripts remain authoritative. Contextual candidates and corrected reference text are not new acoustic evidence. Training is never an automatic consequence of confirming speech.

## Phase 5A: optional calibration and contextual profiles

Extend existing settings/preferences, `CalibrationClip`, recorder/audio endpoints and vocabulary/learning screens. No parallel recorder/storage system. Offer short everyday prompts in English/Hindi, user-selected phrases, chosen script and editable duration within Phase 2 limits. Hinglish prompts preserve mixed script; they do not imply robust code-switch ASR. Sessions have no mandatory length/count for access or promised gain. Pausing must suspend capture; cancel releases devices/spools and does not submit. Playback, reference editing and explicit reference confirmation precede sample eligibility. Quality warnings are advisory unless audio is structurally invalid. Reminders default off and need a separate explicit request.

| Purpose | Proposed default and action | Withdrawal / boundary |
|---|---|---|
| Immediate communication | Existing transient processing; no recording retention | Existing cancellation and request-only cleanup; never treat it as training consent. |
| Recording storage/save-resume | Explicit per-recording grant and expiry | Original plus derivatives expire/revoke together. Unsaved audio is not retained to resume. |
| Contextual personalization | Explicit reviewed profile use; separate from saving future corrections and history use | Disable returns empty contextual hints. Forget removes the requested sources and derived influence; explain separately retained communication history. |
| Personal acoustic training | False by default, purpose/version/time scoped to owner and samples | Recheck before preparation/start/checkpoint/evaluation/activation; revoke eligibility, cancel work and delete applicable descendants. |
| Research participation | Separate false-default purpose, permitted uses and agreement | Never infer from personal training, storage or app usage. Withdrawal follows applicable research terms. |
| External processing of personal context/data | Explicit request scope for destination and allowed content; model/dataset terms must also allow transfer | Without authorization, local baseline and authorized local hints remain available. Credentials alone never authorize transmission. |

Historical `CalibrationClip.consent_granted`, `learning_enabled`, saved vocabulary and speech confirmation cannot be migrated into a training/research grant. Old calibration rows become ineligible until explicit new consent and reference confirmation. References link to a source audio checksum and owner confirmation event; a model's prediction or an unconfirmed suggestion cannot fill that role automatically.

A profile revision includes schema version, owner/pseudonymous speaker ID, selected language/script, source item IDs/versions, approval provenance and applicable consent revision. Reuse vocabulary, correction, memory and profile-revision tables. Add explicit pronunciation-variant relations only as user-reviewed text associations, never a medical or acoustic diagnosis. Updating/deleting a source invalidates compiled snapshots/caches and bumps the profile version. Avoid copying private text into redundant public/debug records.

Retrieval selects approved entries matching language and available conversation context, with deterministic ties. Before ASR, use explicit user topic/selection and authorized recent context; do not pretend an unknown transcript can select its own vocabulary without another inference. Cap both database retrieval and final prompt size. Proposed initial engineering caps reuse the existing 20 vocabulary/five phrase/five pattern limits plus a finite total character budget; document these as resource settings, not learned quality thresholds. A complete no-personalization toggle must govern ASR hints, reconstruction and alternatives. Learning opt-out remains independently controllable.

Only explicit vocabulary/phrase saves and confirmed learning edits may be reused. Rejections may appear in opted-in review history but never become positive preferences. Provisional mappings require review. Ambiguous corrections retain alternatives. Provide real edit/delete/rollback controls with owner checks; removing a correction must remove associated reusable events, revisions as appropriate, and derived mappings. Define the difference between deleting a history item and withdrawing personalization use so the user can achieve either action.

## Phase 5B: private dataset contract

Reuse Phase 3 manifest validation, checksum/probe/normalization and scoring. Add an account-consent resolver rather than granting every user dataset through the public corpus registry. A private locked dataset version records:

- pseudonymous speaker and owner binding; authorized sample, calibration session, audio and source-recording IDs;
- original audio hash, derivative hash/method/version if used; duration/sample rate/channels;
- confirmed reference and reference-confirmation identity/version; language/script and acquisition date;
- purpose-specific grant ID/revision, current training/evaluation authorization and expiration/retention policy;
- dataset/config schema version, immutable membership checksum and partition protocol/version.

Keep audio, manifests, experiment outputs and sample-level results outside the checkout and Docker context, under owner-scoped private storage with path-containment/symlink guards. An immutable manifest is not permanent permission: resolve current grants and file availability whenever used. No request-only source may be silently copied into a training set.

Personal speaker train/validation/final-test partitions require independent sessions and nonoverlapping source recordings, derivatives, checksums and utterance identities. Detect duplicate references conservatively as an additional leakage flag, preserving a separate versioned reference-normalization policy. Repeated everyday phrases within a partition may be legitimate; do not silently fabricate independent hold-outs from duplicates. For generalization across speakers, retain the Phase 3 speaker-disjoint protocol. Insufficient sessions/utterances make the dataset ineligible; no arbitrary recording count substitutes for a usable split.

## Proposed persistence and API boundaries

Names below are design targets, not existing tables/routes. Reuse existing ownership, transactions, schemas, errors and Alembic; verify fresh/predecessor PostgreSQL migrations before acceptance.

| Record / boundary | Minimal proposed responsibility |
|---|---|
| Profile state plus existing revisions | Owner, pseudonymous speaker ID, profile version, use-personalization flag, approved source references; explicit variant relations. |
| Purpose consent records | Purpose, owner, scope, text/version, grant/revoke timestamps, expiry and revision. No historical backfill to true. |
| Calibration session + extended CalibrationClip | Optional progress/save-resume, prompt/reference confirmation, source ownership/hash, grant and retention links. Existing AudioAsset owns recording lifecycle. |
| Speaker dataset version | Owner, membership/split manifest checksum, grant revision snapshot and private storage reference. |
| TrainingRun | Versioned config, base/data revisions, runner identity, state, timestamps, deadline, cancellation, resource observations, safe error code and experiment ID. |
| PersonalModel + EvaluationRun | Owner/speaker, base/adaptor/export checksums, dataset/config, parent version, grant lineage, measured evaluation provenance, eligibility decision and lifecycle. |
| Profile/calibration endpoints | Explicit actions for session/sample/reference/consent and profile review/edit/delete; owner-scoped and bounded; body fields instead of personal-text query strings. |
| Job/model endpoints | Owner-scoped preflight/start/status/cancel/list/evaluate/activate/deactivate/rollback/delete. Server resolves private paths; clients cannot supply another owner, artifact path or trusted evaluation outcome. |

Do not replace existing APIs or remove behavior without migration notes. Correct the legacy evaluation-demo consent and truthful UX gaps before admitting external personalization use. Keep new training routes disabled for real execution while 5C is blocked. A missing dependency returns an explicit unavailable status and baseline communication still works.

## Training job contract and resource controls

Versioned config fields: method/runner (`test` vs `real`), checkpoint path/hash/revision and license record, dataset version and partition hashes, consent revisions, seed, language/task, selected modules/adapter settings, device/dtype, batch size, gradient accumulation, clip/token bounds, steps/epochs, learning rate, evaluation schedule, timeout, CPU/thread/memory/disk budgets and environment lock identity. Unknown/unsafe combinations fail validation, including CT2-as-training-input or a test partition selected as training/validation.

A dry run parses metadata and validates ownership, current consent, checkpoints, splits, paths and resources without importing Torch or creating weights. The test trainer executes a deterministic control sequence in temporary test storage, reports actual completed test steps, and emits only labelled test metadata. It cannot register a loadable ASR artifact or establish eligibility. Never emit invented neural losses, accuracy or progress.

Use one isolated local worker process initially with bounded admission, at most one active job per owner and one globally on this laptop; avoid an unbounded queue. The interactive API creates/reads job state and returns promptly. Cancellation sets a persisted flag, signals the worker, waits a bounded grace period, then terminates the owned process if needed. Deadline/oom/disk/consent failures leave explicit terminal status and clean private partial outputs. Do not kill unrelated processes. Restart recovery marks interrupted jobs and requires fresh consent/config checks before resume; no automatic retraining. The interface can later attach to Phase 13 durable workers.

## Model lifecycle and activation

Model states: `CREATED → TRAINING → TRAINED → EVALUATING → ELIGIBLE` or `REJECTED`; eligible owner selection permits `ACTIVE`. Failures yield `FAILED`; revocation yields `REVOKED`. Job cancellation/timeout have explicit job states and cannot look trained. A previously active model replaced by rollback becomes `ROLLED_BACK`; the selected historical model must still meet every current eligibility and consent check. Deactivation clears the active pointer and selects baseline. Model deletion is a separate explicit operation with retryable cleanup state.

Eligibility requires real trusted evaluation produced by the evaluator, never client-submitted scores. Match owner, base model, dataset and partition hashes, decoding config, adapter/export checksums, consent revisions and artifact type. Use validation to choose candidates; lock that choice before the final-test report. A final safety failure may veto use, but must not start test-set tuning. Promotion policy must be specified before experiments from intended use and actual validation uncertainty, not an invented universal WER gain. Unit fixtures can exercise gates without establishing a real eligible model.

The personalized Phase 4 provider extension resolves the current user's active model server-side. Check status, compatibility, consent and artifact checksum before acquiring a model lease. Proposed local policy permits one private model resident at a time with a finite idle lifetime; unload only after the request releases its lease. Never hot-swap a shared model's adapter while another user's request is running. Bound baseline-plus-private memory explicitly; insufficient resources choose baseline and report the reason. No automatic multi-model personalized fan-out.

## Revocation, deletion and threat model

Revoke authorization and active selection transactionally first, so failure to unlink cannot permit reuse. Cancel running jobs, invalidate queued work and manifests, unload caches, then delete applicable audio derivatives, datasets, checkpoints, adapters, merged exports and private results under validated ownership. Record safe cleanup state without raw text and retry failures. Current-grant checks prevent a finishing worker from resurrecting a revoked artifact. Never delete shared generic base weights in response to one user's withdrawal.

Account deletion and source-audio retention must traverse the new model/data lineage; a personal model derived from withdrawn samples cannot stay active. Deleting artifacts is not a claim of mathematical unlearning. Copies in backups/replicas require the existing Gate C expiry/restore policy and revocation reconciliation before restore; do not promise immediate erasure of unknown backups.

Threats and controls: authenticated account ownership does not prove the recorded person consented; require an explicit rights/permission attestation and scoped consent, and do not add voice cloning or biometric authentication. Private models can memorize names/transcripts, so do not publish weights, emit prompt text in telemetry, expose model paths or accept arbitrary checkpoint code. Use checked safetensors/local allowlisted code, owner-only artifact access, hashes and directory guards; avoid arbitrary pickle loading and `trust_remote_code`. Protect cross-user caches, temporary files and worker error output. Keep cloud transfer disabled absent the user's permission and applicable data/model terms.

## Planned verification and implementation order

1. Close truthful UX and demo consent gaps; implement profile authorization/retrieval/forget controls. Test opt-out, provisional/rejected/unconfirmed exclusion, full deletion of derived influence and cross-user context isolation.
2. Add purpose consent and optional calibration with confirmed references. Test missing/withdrawn consent, invalid audio, playback/review, pause/resume/cancel, authorized save/resume and baseline access without calibration.
3. Add consent-aware dataset/version/config preflight and a fake job lifecycle. Test source/session/utterance/derivative leakage, expiry during work, deadlines, cancellation, partial failure and restart.
4. Add owner-isolated model registry/gates and baseline fallback. Test forged metrics, test artifacts, missing/corrupt/wrong-owner models, revoked eligibility, one-active-model constraints, rollback and deletion races.
5. Run relevant backend/frontend regressions, migration checks, authenticated browser script plus focused calibration/profile checks after implementation. Distinguish fake trainer, real inference, real training and target evaluation in every report.
6. Stop at the 5C prerequisites until real data, checkpoint, environment, model-comparison and evaluation requirements are met. No Phase 6 or deployment is included.
