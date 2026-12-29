# Phase 3 — Atypical speech research/data pipeline

2026-12-29 · [Communication trials](../communication-trials.md) link speaker-confirmed intention and time-limited grants to the original audio digest. No participant recordings or new registry permission.

**Priority/class:** M/R / high. **Prerequisites/dependencies:** Phase 0 Gate A, Phase 2, dataset permission. **Status:** ENGINEERING VERIFIED under Gate A on 2026-12-05; actual atypical-speech evaluation BLOCKED on dataset permission and usable provider. Gate B NOT VERIFIED. This phase supplies Gate B evidence; Gate B is required before effectiveness claims, not before beginning the research.

## Objective and technical requirements

Investigate UA-Speech, TORGO, Speech Accessibility Project, Indic atypical speech/DAU-KDAH, and FLEURS. Verify source, license, use/redistribution limits, speaker demographics, language, characteristics, recording conditions, and training/evaluation suitability. Do not fetch or redistribute restricted data without authorization; keep sensitive data out of public Git. Build versioned manifests, normalization, metadata validation, train/validation/test splits, speaker-disjoint generalization and held-out personalization evaluation, and leakage detection. Benchmark legally accessible providers with WER, CER, substitution/deletion/insertion, speaker/language scores, latency, and resource use. Document typical-speech limitations. Deliver registry, preprocessing, harness, cards/licensing docs, reproducible baselines. If access is blocked, record it; never relabel typical speech as dysarthric validation.

## Existing components to reuse

Existing evaluation harness, FLEURS clips.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Licensed registry, splits/leak checks, per-speaker metrics. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings, 2026-12-05

Reused `evaluation_service.py`'s historical WER/CER endpoint semantics, `evaluation_harness.py`'s offline speaker isolation idea, `asr_providers.py`'s provider contract, the archived FLEURS benchmark and the Phase 2 `probe_audio`/`normalize_to_wav16k` path. Inspected `infrastructure/scripts/validation_corpus.py`, `validate_asr.py` and `bench_asr.py`: the Commons clips include exact isolated words, an approximate spoken-Wikipedia reference and a constructed code-switch example; those are useful historical typical-speech probes, not target data. The legacy `_words` helper drops digits and its old benchmark reports unweighted per-row means without a licensed registry, sample failure denominator or split leakage proof; the new Phase 3 scorer is versioned and independent so previous API behavior is preserved. The Phase 2 benchmark and FLEURS clips are typical/synthetic only.

Added [source/licensing review](../dataset-licensing.md), [typed registry](../datasets.registry.json), [private manifest design](../dataset-registry.md), [evaluation method](../evaluation-methodology.md), [baseline status](../phase3-baseline-results.md), and [ADR 0006](../decisions/0006-phase3-private-dataset-evaluation.md). `backend/app/research/phase3.py` validates private manifests and licensed use flags, reuses the Phase 2 decoder, makes separate normalized derivatives with provenance, performs deterministic speaker/session/utterance splits and cross-split checks, scores strict/normalized WER/CER with error counts, accounts for failures and timing, runs a bounded provider-independent benchmark, redacts public output and compares paired original/normalized runs. `backend/scripts/phase3_dataset.py` provides registry/validate/split/derive modes; `phase3_benchmark.py` permits only an already installed local provider/artifact and writes private reports outside the checkout. `.gitignore` and root `.dockerignore` exclude expected restricted data and model paths.

**No schema, API route, production audio lifecycle, frontend, dependency or model-weight change.** Research files are governed by corpus agreements, not by the application's storage-consent flag. Unapproved datasets are disabled by default; restricted audio was not acquired or transmitted. The local machine has existing Hindi model artifacts but active Python lacks `faster_whisper`; Meta credentials were not used. No actual atypical-speaker ASR run occurred. The engineering test's fake provider and synthetic non-speech WAV do not establish WER, CER, latency or intelligibility for a human speaker.

**Verification:** final focused Phase 3 suite **17 passed**; final full backend regression **196 passed, 1 skipped in 62.99 s**. `py_compile`, registry CLI and Compose config passed. No Phase 0/1/2 audit or frontend rebuild was repeated because runtime/browser code was untouched. Dataset registry CLI validated eight entries, with only FLEURS typical speech and synthetic fixtures flagged for local evaluation; a new FLEURS benchmark still requires a pinned revision. Atypical-speech target evaluation, held-out per-speaker results, licensed commercial/third-party use, local inference package and clinical/user validation remain open. Engineering infrastructure acceptance is separate from the still-blocked target-speaker criterion under ADR 0003; Gate B and public release remain not verified.
