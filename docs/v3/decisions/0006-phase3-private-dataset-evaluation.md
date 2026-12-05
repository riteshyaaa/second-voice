# ADR 0006: Private dataset gates and offline research evaluation

Status: accepted for Phase 3 engineering under Gate A, 2026-12-05. This decision does not approve any dataset agreement or Gate B effectiveness claim.

## Context

Historical FLEURS results, a WER/CER helper and an ASR provider interface exist, but there is no permission-aware corpus registry, manifest integrity check, speaker-isolated split or private per-sample result policy. Several relevant corpora require institutional agreements or prohibit commercial use. The current machine has modest RAM and integrated graphics, and the active Python environment lacks faster-whisper even though local model artifacts exist.

## Decision

Keep research evaluation offline in the existing backend repository, outside runtime API routes and user audio storage. Use a JSON registry with typed validation and fail-closed permission flags. Keep corpus audio, private manifests and per-sample results outside Git and Docker contexts. Reuse Phase 2 decodability/normalization and the existing ASR provider contract. No new dependency, database table, training service, GPU requirement or external provider call is introduced. The CLI runs only a pre-existing local faster-whisper artifact after license, manifest, split and resource checks; synthetic tests use a fake provider and are never presented as acoustic benchmarks.

Version strict and normalized scoring; preserve raw reference/hypothesis privately. Group splits by speaker or session/utterance and reject repeated recordings or source samples across splits. Run original and normalized audio on the same held-out sample set; compare deletion changes without assuming preprocessing helps. Publish only aggregate reports with no transcript, sample ID or speaker-level row. Treat an empty/tiny split and absent model as a documented blocker. Keep Gate B unverified until licensed atypical-speech and later personalized/semantic evidence exists under ADR 0003.

## Trade-offs

JSONL is easy to inspect and stream but lacks a central database; schema validation is therefore mandatory. The simple Unicode/whitespace token policy is reproducible but does not resolve Hindi/Hinglish transliteration or language-specific segmentation; future changes require a new version and rescoring. The sequential runner protects this laptop but limits throughput. Python allocation tracing omits native decoder/model RSS, and asyncio timeout cannot forcibly kill a native worker thread. Larger or hostile-file experiments may need process isolation after measurements. One-session datasets cannot support credible session-held-out personalization. Restricted provider transfer remains disabled even if the data can be downloaded.

ADRs [0002](0002-phase0-audio-lifecycle.md), [0004](0004-phase1-boundaries-errors-transactions.md) and [0005](0005-phase2-conservative-audio-processing.md) continue to govern production audio lifecycle and evidence. This ADR changes no Phase 4/5 runtime behavior.
