# Phase 4A local ASR baseline — 2026-12-05

**Scope:** Real CPU INT8 inference on 10 archived local FLEURS typical read-speech clips, five English and five Hindi. No target-speaker or dysarthric sample was available. This report is an engineering baseline, not evidence of assistive effectiveness. The only real provider available for this fresh run was local Whisper; Meta credentials were unavailable, so there is no fair fresh two-provider comparison.

## Reproducibility and provenance

- Scorer: Phase 3 `phase3-nfc-casefold-punctuation-1`, micro-aggregated WER/CER; source transcripts and strict scores retained in private results. The script uses the existing `run_benchmark` and `compare_paired` code, same clips/language hints in both conditions, sequential batch/workers 1. Final decoding pins `temperature=0.0`, `beam_size=5`, `task=transcribe`, no VAD and word timestamps. An earlier exploratory run with faster-whisper's default temperature fallback gave 32/185 normalized word errors; its unpinned decoding is superseded by this final run.
- Dataset: locally archived FLEURS subset, CC BY 4.0 ([official dataset card](https://huggingface.co/datasets/google/fleurs)); local audio/reference subset SHA-256 `c00020b848f3ad44fb41047c809d27dd147538d874c7d083eb779100b6c41928`. The exact upstream dataset revision, original split and speaker IDs were not preserved. The private manifest stores per-file checksums. These clips therefore cannot substantiate speaker-disjoint or official-test-set claims. No dataset was newly downloaded.
- Model: local `bohraanuj23/whisper-small-hindi` CTranslate2 conversion; `model.bin` SHA-256 `3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb`, 967,072,097 bytes. The original cached Transformers artifact SHA-256 is in [local setup](phase4-local-asr.md). The cached model metadata names upstream revision `0ca80ceeacb21aeb5e231a1c7a4f29bd08723fd5`, but conversion provenance is unverified. [Model card](https://huggingface.co/bohraanuj23/whisper-small-hindi) declares Apache-2.0 and Hindi fine-tuning.
- Runtime: Windows 11, Intel i5-1340P, 16 logical processors, 15.6 GiB RAM, Python 3.13.0, faster-whisper 1.2.1, CTranslate2 4.9.2, NumPy 2.5.4, miniaudio 1.71, CPU INT8, one worker. Integrated Iris Xe unused. Model was cached in the process across clips; no cloud transfer or model download.
- Private artifacts: `%TEMP%/secondvoice-phase4-final-20261205/locked-manifest.jsonl`, `private-original.json`, `private-normalized.json`, `summary.json`. The private files contain references/hypotheses and stay outside Git. Reproduction command and setup are in [local setup](phase4-local-asr.md). A separate two-sample run under `%TEMP%/secondvoice-phase4-memory-20261205/` measured process memory before final decoding was pinned.

## Ten paired clips

| Measure | Original input | Phase 2 normalized input |
|---|---:|---:|
| Attempted / successful | 10 / 10 | 10 / 10 |
| Failed / timed out / skipped / empty / abstained | 0 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| Strict WER | 56/185 = 30.27% | 56/185 = 30.27% |
| Normalized WER | 34/185 = 18.38% | 34/185 = 18.38% |
| Strict CER | 88/996 = 8.84% | 88/996 = 8.84% |
| Normalized CER | 66/996 = 6.63% | 66/996 = 6.63% |
| Exact match | 0/10 | 0/10 |
| Mean ASR latency | 5.971 s | 5.305 s |
| Mean end-to-end latency | 5.971 s | 5.308 s |
| Mean real-time factor | 0.823 | 0.670 |

Original-input normalized word edits: **28 substitutions, 2 deletions, 4 insertions**. Strict word edits: 49/3/4. Normalized character edits: 34/12/20; strict character edits: 42/11/35. English normalized WER was 5/90 = 5.56%, CER 11/523 = 2.10% (5 clips); Hindi WER 29/95 = 30.53%, CER 55/473 = 11.63% (5 clips). All 10 paired outputs and normalized WER/CER matched. There were zero pairs with additional deletions; mean normalization processing cost was 0.00225 s per clip. The reported mean ASR latency difference is confounded by cold start, order and process caching; it is not a demonstrated speed benefit of normalization. P50/P95/P99 are intentionally suppressed below 20 timed samples.

The Phase 3 runner records 21,099,779 bytes of peak Python-traced allocation in the original run; that does **not** include native model memory. The final 10-clip process separately recorded an OS peak working set of **1,058,070,528 bytes (~1,009 MiB)** and model constructor latency **2.138 s**. The final script now streams the model checksum in 1 MiB chunks; a separate two-clip streamed-hash control still peaked at 1,058,394,112 bytes on INT8 and 2,230,628,352 bytes on float32. The 10-clip peak is therefore consistent with native inference rather than solely a whole-file checksum read, but it is still process peak working set, not an independently measured steady-state model footprint. GPU use and energy remain unmeasured.

## Exploratory CPU compute comparison

The same two archived clips (one English, one Hindi), same local model and final deterministic decoding were also run with separate fresh processes to compare available CPU modes. These runs are too small and order/cold-start affected for a performance or accuracy ranking; they show resource feasibility on this laptop. Both modes completed 2/2 original and 2/2 normalized attempts without failure, with the same normalized WER 8/43 on original input.

| CPU compute mode | OS peak working set | Model constructor | Mean original ASR latency | Mean normalized ASR latency |
|---|---:|---:|---:|---:|
| INT8 | 1,058,430,976 bytes (~1,009 MiB) | 2.248 s | 8.384 s | 6.090 s |
| Float32 | 2,230,407,168 bytes (~2,127 MiB) | 1.541 s | 11.406 s | 10.398 s |

Only one existing converted model size was available. The cached Transformers weights are the same small Hindi model in a different format, not a second independent model size. No additional model was downloaded. Peak working set is per process; run order and system load differ, so this small comparison is not a claim that INT8 improves accuracy or always improves speed.

## Blocked effectiveness work

Registry review still shows every atypical-speech candidate disabled for evaluation and third-party transfer until project-specific permission is granted. There is no locked target-speaker manifest, no speaker-disjoint model comparison, no Hinglish calibration set, no held-out confidence calibration and no measured routing optimization. Phase 4B and Gate B remain blocked; Gate C remains unverified. Do not treat model agreement, a typical-speech WER or fake-provider tests as target-speaker correctness.
