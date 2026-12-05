# ADR 0007: Phase 4 ASR provider, routing, and uncertainty boundary

Status: accepted for Gate A engineering by the owner, 2026-12-05. This ADR does not pass Gate B or Gate C.

## Context and readiness

Phase 3 verified dataset validation and offline scoring with fake providers, while target-speaker recordings, suitable agreements, and external credentials remain unavailable. Phase 4A therefore covers independently verifiable engineering: one real local model, truthful provider capabilities, bounded execution, explainable routing, provenance, and a typical-speech baseline. Phase 4B retains every original Phase 4 effectiveness requirement: licensed atypical-speech data, actual model comparison, measured routing, held-out calibration, and paired preprocessing analysis. Gate B remains required for any effectiveness claim under ADR 0003. Phase 5 adaptation is outside this decision.

## Decisions

1. Extend the existing `ASRProvider`, registry, `asr_orchestration`, uncertainty service, Phase 2 audio normalization, and Phase 3 benchmark. The pre-existing Meta facade and response shape remain. No new ASR service or database table is introduced.
2. Local Whisper loads only an existing CTranslate2 directory with `config.json`, `model.bin`, and `tokenizer.json`. A Hub identifier is refused in the runtime path to prevent implicit downloads. The model loads lazily, once per provider process, on CPU INT8. One native inference may run per instance. The 967 MB converted Hindi artifact is used only after its card and local checksum are recorded. The Transformers `model.safetensors` is not accepted by faster-whisper directly. Optional dependencies live in a Gitignored `.venv-asr` for this machine; the insecure research restoration sidecar remains disabled.
3. `PRIMARY_ASR_PROVIDER` selects Meta or local Whisper. `LOCAL_FALLBACK_ENABLED` is opt-in. An optional secondary runs only on an existing trigger and only when ready, distinct from the chosen primary, and cloud permission is present. Routing reasons and failures are recorded. Rules are deterministic engineering heuristics, not accuracy-optimized thresholds. A future personalized provider can implement the same boundary after Phase 5 evidence and consent.
4. Provider calls have a configurable deadline, finite concurrency, cooperative cancellation, and a process-local circuit breaker. Meta's existing finite retry policy uses capped exponential backoff for transport, 429, and 5xx. Native CTranslate2 work cannot be force-killed by cancellation of the awaiting Python task; the native lock prevents another inference from starting while it is still running. This requires separate-process isolation before claiming hard cancellation of a hung native call.
5. Original provider text, model identity, audio representation, word timestamps, raw confidence if supplied, and segment log probabilities are stored as labelled evidence. Agreement is a comparison, not proof. Number, capitalized-token/name, deletion, and negation flags are review prompts, not semantic or acoustic verdicts. No score is converted to a correctness percentage. Calibration remains unavailable until separate authorized calibration and final evaluation partitions exist.
6. An explicit language hint is preserved in the application record. Whisper receives `en` or `hi`; `hinglish` uses automatic detection with an explicit note. Other hints are rejected for this provider. No translation is performed. Robust code-switch performance is a Phase 8 and Gate B question.

## Consequences and evidence limits

`health_check` and `readiness` report configuration and artifact/runtime readiness, not a successful inference. A dated actual inference and private benchmark are separate evidence. The archived FLEURS clips have a reproducible local subset checksum, but their exact upstream revision and speaker IDs were not recorded; their baseline cannot certify speaker-disjoint or atypical-speech performance. The local Hindi model card declares Apache-2.0 and Common Voice 17.0 Hindi fine-tuning; the project's converted artifact has no independently signed conversion provenance, so its exact weight lineage is established only by local file hashes and similarity of accompanying assets. No model weights or human-speech sample rows enter Git.

## Sources

- [faster-whisper README and local CPU INT8 usage](https://github.com/SYSTRAN/faster-whisper/blob/master/README.md)
- [faster-whisper local model API](https://github.com/SYSTRAN/faster-whisper/blob/master/faster_whisper/transcribe.py)
- [Hindi model card and declared license](https://huggingface.co/bohraanuj23/whisper-small-hindi)
- [FLEURS dataset card and license](https://huggingface.co/datasets/google/fleurs)
- [faster-whisper 1.2.1 package](https://pypi.org/project/faster-whisper/1.2.1/)
- [CTranslate2 4.9.2 Windows CPython 3.13 wheel](https://pypi.org/project/ctranslate2/4.9.2/)
