# Phase 4 local ASR setup and verification

**Private inputs · 2026-12-14.** For archived speech only, complete the [external archive preflight](preview/publication.md#authorized-private-reproduction) first. Keep `$clips` and `SV_BENCH_ROOT` in the same private shell. Never download or stage audio. Public tests need neither variable.

This is a Gate A engineering configuration for an existing, Gitignored model. It does not validate atypical-speech effectiveness. The default application still selects Meta and keeps the research restoration sidecar disabled.

## Artifact and runtime

- Local converted artifact: `models/whisper-small-hindi-ct2/`, CTranslate2 format (`model.bin`, `config.json`, `tokenizer.json`, `vocabulary.json`). `model.bin` is 967,072,097 bytes, SHA-256 `3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb`.
- Original Transformers artifact: `models/whisper-small-hindi/model.safetensors`, SHA-256 `3c87a3c5fe47656b08ceac3698989c3247ecf1f84924e83698d2e6ed6c5d8a4c`. The cached Hugging Face metadata names revision `0ca80ceeacb21aeb5e231a1c7a4f29bd08723fd5` for `bohraanuj23/whisper-small-hindi`. The model card declares Apache-2.0 and Hindi Common Voice 17.0 fine-tuning. The converted artifact's conversion command/version was not preserved, so the SHA-256 above is the reproducible local identity, not proof of conversion lineage.
- Tested runtime: Windows, CPython 3.13.0, faster-whisper 1.2.1, CTranslate2 4.9.2, NumPy 2.5.4, Intel i5-1340P, 15.6 GiB RAM, CPU INT8, one native inference at a time. Integrated Iris Xe is unused. The optional CLARIS/Torch research service is not enabled.
- `model.safetensors` is not a CTranslate2 model and cannot be passed directly to faster-whisper. Runtime paths must be complete local directories; no Hub ID or model download is accepted. The package wheels are much smaller than model weights. No extra model weights were downloaded for this task.
- The tested CPU INT8 process peaked near 1.06 GB working set; a separate two-clip float32 process peaked near 2.23 GB. Keep one local inference worker on this 15.6 GiB machine unless measured load tests justify more. Only one local model size was available.

## Reproduce

From the checkout root in PowerShell:

```powershell
py -3.13 -m venv .venv-asr
.venv-asr/Scripts/python.exe -m pip install -r backend/requirements-asr-local.txt
.venv-asr/Scripts/python.exe -m pip check
$env:PRIMARY_ASR_PROVIDER = 'local-whisper'
$env:LOCAL_ASR_MODEL = (Resolve-Path models/whisper-small-hindi-ct2).Path
$env:LOCAL_ASR_DEVICE = 'cpu'
$env:LOCAL_ASR_COMPUTE = 'int8'
$env:LOCAL_FALLBACK_ENABLED = 'false'
cd backend
../.venv-asr/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The browser's existing recording flow sends a 16 kHz WAV and can leave cloud speech permission unchecked. The request-only upload stores a transcript and evidence, not recording bytes. The stored-audio route still requires storage consent. Only user-confirmed text can reach speech output. A missing artifact, missing optional runtime, unsupported language, timeout or provider failure yields a labelled error and the user may type or use the board. `LOCAL_ASR_MODEL` is a local directory, not a Hub model name.

To rerun the locally pinned typical-speech subset with the Phase 3 scorer, from `backend`:

```powershell
$env:PYTHONIOENCODING = 'utf-8'
../.venv-asr/Scripts/python.exe -m scripts.phase4_typical_baseline --model ../models/whisper-small-hindi-ct2 --output "$env:TEMP/secondvoice-phase4-new-run" --max-samples 10
```

Choose a new private output directory. `locked-manifest.jsonl` and `private-*.json` contain sample text and must stay outside Git. `summary.json` contains aggregate results. The exact upstream FLEURS revision and speaker IDs of the archived clips are unavailable; the script pins the local audio/reference subset by checksum and labels this limitation. It uses the same selected clips for original and Phase 2 normalized input, sequentially. This baseline is not target-speaker evidence.

## Operational limits

Readiness checks establish file/runtime presence only. They do not verify that a model can load or return speech; a real inference is required for that status. A timeout cancels the awaiting request, but cannot forcibly stop a native CTranslate2 call already running. The provider's native lock prevents simultaneous local inference; a stuck native call needs process restart. The process-local circuit breaker does not coordinate across multiple workers. No streaming, N-best alternatives, calibrated confidence, or speaker adaptation is claimed.
