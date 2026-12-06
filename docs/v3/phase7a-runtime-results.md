# Phase 7A runtime recovery and verification — 2026-12-06

## Runtime diagnosis and recovery

The original Windows `.venv-asr` still uses CPython 3.13.0 x64, faster-whisper 1.2.1 and CTranslate2 4.9.2. Its `ctranslate2.dll` is present but unsigned. Windows Code Integrity Operational events **3033 and 3077** at 14:31–14:33 identify that exact DLL and enterprise policy `{0283ac0f-fff1-49ae-ada1-8a933130cad6}` as the blocked load. WinError 4551 occurs during the native import, before model initialization or audio decoding. This establishes an execution-policy block, not a missing dependency or corrupt model. The cached `model.bin` remains 967,072,097 bytes with SHA-256 `3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb`, matching Phase 4. No policy or security setting was changed.

Docker Desktop Linux engine 29.9.2 started on this host. A dedicated benchmark image reused the existing backend image, installed pinned CTranslate2 4.9.2, and mounted the same model read-only. It uses Python 3.12.16 and faster-whisper 1.2.1 under Linux 6.6.87.2 WSL2. `import ctranslate2, faster_whisper` succeeded. The provider loaded the CT2 artifact, verified its SHA-256, used CPU INT8, and reused one model instance across calls. Its reported capabilities remained `streaming=False`, `chunked_incremental_batch=True`, `provisional_transcripts=True`, `final_transcripts=True`, `max_concurrency=1`, and cancellation `between requests`. No model weights were downloaded. The image ran with a **4 CPU / 4 GiB** container limit and no network for the offline probes. This is a supported separate runtime measurement, not a Windows performance comparison or an application deployment recommendation.

Reproduce from the checkout root after starting Docker Desktop:

```powershell
docker build -f backend/Dockerfile -t secondvoice-backend:latest .
docker build -f backend/Dockerfile.asr-bench -t secondvoice-asr-bench:phase7 .
$phase7ModelPath = (Resolve-Path 'models/whisper-small-hindi-ct2').Path
docker run --rm --network none --memory 4g --cpus 4 --mount "type=bind,source=$phase7ModelPath,target=/models/whisper-small-hindi-ct2,readonly" secondvoice-asr-bench:phase7 python -m scripts.phase7_stream_bench --model /models/whisper-small-hindi-ct2 --max-samples 2 --first-s 2 --interval-s 4 --window-s 8
docker run --rm --network none --memory 4g --cpus 4 --mount "type=bind,source=$phase7ModelPath,target=/models/whisper-small-hindi-ct2,readonly" secondvoice-asr-bench:phase7 python -m scripts.phase7_stream_bench --model /models/whisper-small-hindi-ct2 --max-samples 2 --first-s 4 --interval-s 4 --window-s 8
```

Expected successful output has `incremental_failures: []`, `final_error: null`, the model hash above, `model_reused_across_calls: true`, and per-window and final timings. A normal Windows terminal can inspect the remaining policy block without changing it:

```powershell
.venv-asr\Scripts\python.exe -c "import ctranslate2, faster_whisper; print(ctranslate2.__version__, faster_whisper.__version__)"
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-CodeIntegrity/Operational'; StartTime=(Get-Date).AddDays(-1)} -MaxEvents 50 | Where-Object { $_.Message -match 'ctranslate2.dll' } | Select-Object TimeCreated,Id,Message
```

The first command is expected to raise WinError 4551 while this enterprise policy is active. It need not be rerun repeatedly. WSL2 has only the Docker Desktop distribution here, so a separate WSL installation was unnecessary.

## Paired typical-speech CPU probe

Two archived FLEURS clips with local references were used: English 10.56 seconds and Hindi 9.12 seconds. Their original split and speaker IDs are unknown. The offline runner executes sequential windows and then a final batch call on the identical normalized recording. Its first-provisional timing is **offline processing elapsed time**, not wall time from live microphone onset; audio transport, queue delay and browser rendering are excluded. The first English clip includes cold model loading and artifact hashing. The Hindi clip reuses the model. Every window and final call in both configurations completed; **0 inference failures**. The final normalized WER was **1/19 English, 7/24 Hindi** (micro 8/43); CER **1/99 English, 17/116 Hindi** (micro 18/215). Both schedules yielded the same final text scores because finalization uses the full batch clip. These two clips are not target-speaker evidence or a locked optimization set.

| Measure | 2 s first / 4 s interval / 8 s max | 4 s first / 4 s interval / 8 s max |
|---|---:|---:|
| Model load, cold | 10.472 s | 4.810 s |
| First provisional processing, cold English | 20.471 s | 13.985 s |
| First stable processing, cold English | 21.732 s | 13.985 s |
| First provisional processing, warm Hindi | 1.365 s | 2.229 s |
| English final batch latency / RTF | 1.438 s / 0.136 | 1.530 s / 0.145 |
| Hindi final batch latency / RTF | 2.781 s / 0.305 | 2.809 s / 0.308 |
| Incremental windows, English / Hindi | 3 / 2 | 2 / 2 |
| Process CPU time, both clips | 51.749 s | 52.190 s |
| Peak process resident memory | 1,103,171,584 bytes | 1,102,921,728 bytes |

The earlier first Linux probe with the unchanged 2/4/8 schedule also completed 5/5 windows and 2/2 finals. Its cold first window was 18.926 seconds, warm Hindi first window 5.859 seconds, finals 2.465 and 4.843 seconds, and peak resident memory 1,102,307,328 bytes. It preceded the improved benchmark metadata and is retained as an attempted run, not silently discarded. The prior Windows Phase 7 attempt failed **5/5 windows and 2/2 finals** before inference. Cold-start variation dominates this tiny comparison; no schedule or latency target was claimed from it. The deployed schedule remains 2/4/8 pending representative timing and target-speaker evaluation.

## Live browser and resource observations

An authenticated Chromium workshop used the archived English clip through an in-page synthetic `MediaStream` and the real AudioWorklet. The Linux CPU INT8 backend emitted a provisional transcript, accepted pause and resume, and finalized to the original text: “However, due to the slow communication channels, styles in the West could lag behind by 25 to 30 years.” The review page labelled local-whisper, showed the original transcript separately from a development fallback reconstruction, and kept speech disabled until explicit confirmation. A browser speech spy saw **zero** calls before confirmation and **one** call after it with that exact confirmed sentence. The authenticated session detail returned one final transcript and **zero stored audio** rows. A new live recording was cancelled and returned to idle without an additional speech call. This is fixture-based browser verification with actual ASR, not a physical microphone or audible playback test. The initial browser command timed out while waiting for a text locator; a subsequent state read observed the provisional text, and the workflow then completed. One first registration attempt used an email domain rejected by validation; a valid address completed registration. A browser-tool navigation call initially returned an internal `Buffer is not defined` error even though navigation succeeded; later browser actions completed.

The synthetic transport suite held **4 simultaneous per-process connections** and observed the fifth refused; all four cleaned up on close. The design enforces one connection per user, 32,000-byte chunks, 1,920,000 cumulative audio bytes, 45,000-byte application messages, a 256,000-byte browser send backlog, one local native inference at a time, and a 25-second finalization wait for an active provisional window. The native call cannot be force-interrupted by coroutine cancellation. A post-browser `docker stats --no-stream` snapshot showed **737.9 MiB / 4 GiB** memory and **0.27% CPU** while idle; it is not a peak or capacity measurement. Queue delay, audio acknowledgement latency, live end-to-end latency, failed or dropped event counts under load, simultaneous real ASR throughput and **50 sessions** were not measured. The accepted 50-session target is not met by the current four-connection protective cap. No connection limit was relaxed. Cross-worker admission/replay and hard resource isolation remain open.

## Acceptance disposition

| Phase 7A criterion | Result |
|---|---|
| 1. Authenticated real-time transport | Verified in synthetic tests and authenticated browser |
| 2. Bounded ingestion and buffers | Verified by limits and synthetic tests; deployment proxy still needs equivalent cap |
| 3. Incremental updates | Actual local provisional text observed offline and in browser |
| 4. Provisional/final separation | Verified in browser and tests |
| 5. Cancellation/stale events | Synthetic tests and browser cancellation passed; native computation may continue |
| 6. Connection recovery/fallback | Explicit restart and batch/typing/board fallback implemented; connection-loss browser check from prior Phase 7 run was synthetic only |
| 7. Existing workflows | Prior Phase 7 regression passed; unchanged this turn |
| 8. Consent and isolation | Owner/origin/no retained audio tests passed; cloud consent guard reused; cross-worker verification open |
| 9. Confirmed-only speech | Browser speech spy and backend gate passed |
| 10. Actual local inference | CPU INT8 import/load, provisional and final verified; offline metrics above |
| 11. Tests/browser/build | Focused streaming 11 passed; backend 274 passed, 1 skipped; actual-ASR browser pass; frontend unchanged since prior 40 tests/build pass |
| 12. Limitations documented | This report and debt register updated |

**Overall: Phase 7A remains IN PROGRESS**, because the original 50-session capacity requirement and **first partial <1 s / short final <3 s** live target remain unverified under real-microphone p50/p95 and representative load conditions. Physical-microphone latency, extended-pause behavior, cancellation timing and audible speech remain owner-assisted outstanding tasks. The 4-connection cap is deliberate on this laptop. Owner accepted ADR 0013: Phase 13 owns distributed streaming implementation and Phase 17 owns verification of the unchanged capacity target. No outstanding Phase 7 criterion is satisfied by that assignment. Phase 7B still needs authorized target-speaker data, held-out English/Hindi/Hinglish and quiet/slow/pause/interruption effectiveness and effort results. Phase 5C, Gate B and Gate C remain blocked or unverified. The independently testable Phase 8 engineering subset is now authorized under ADR 0014; it does not establish Phase 7 acceptance or multilingual effectiveness.

## Final engineering follow-up, 2026-12-06

Docker Linux is the supported **local development/verification** ASR runtime on this host, using the same read-only artifact, CTranslate2 4.9.2 and faster-whisper 1.2.1. Exact build, integrity, readiness, application startup, benchmark and owner-assisted microphone instructions are in [local Docker instructions](phase7a-local-docker.md). The benchmark image is not a production container. A fresh local application container started with CPU/memory limits and loopback-only HTTP; `/readyz` returned database available and `/healthz` returned artifact/runtime available, `asr_inference_successes_since_start: 0`, and “inference unverified.” This confirms startup, **not** a warmed model. The first startup-command attempt used a PowerShell static RNG method unavailable on this host; it was stopped and rerun with a compatible RNG call. No user recording was made in that attempt.

One further **fresh-process** offline stage probe used the same archived English FLEURS clip (10.56 s) and a 2 s first window. `docker run` startup overhead measured by a separate no-ASR launch was **0.481 s** once. Inside the probe, Python's CTranslate2/faster-whisper imports took **0.309 s**, Phase 2 audio preprocessing **0.006 s**, CPU INT8 model initialization **10.648 s**, and SHA-256 of the 967 MB artifact **6.143 s**. The first 2 s provider inference call after explicit model load/hash took **1.247 s**, and the identical warm 2 s call **1.081 s**. The earlier 20.471 s cold provisional call bundled these stages, provider setup and run-to-run variation. This breakdown shows model load and artifact hash dominate; it does not prove an exact additive decomposition of that earlier run. The probe reused one model instance and verified the expected hash. Peak process RSS was **1,101,398,016 bytes**. There was no transport or inference queue in this sequential probe; **live queue delay was not measured**. Cold and warm calls used the identical permitted 2 s clip and recognition settings; the warm result is one repetition, not a distribution.

With that loaded instance, an 8 s provisional provider call was active when a final request was simulated. Waiting for the native slot after a 50 ms head start took **1.299 s**; full-clip final provider work then took **1.330 s**, for **2.629 s stop-to-final provider path** in this one offline observation. Both provisional and final returned text. It does not include WebSocket delivery, semantic review, database work, or physical microphone timing. The 25 s guard remains an explicit busy failure threshold; it is not a latency target and does not interrupt a hung native call. No scheduling, cap, or automatic model warm-up was changed: startup warm-up would cost about 17 s of model loading/hash and roughly 1.1 GB RSS even when nobody records, while the current batch/typing/board routes remain available. An opt-in warm-up within the serving process could be considered after repeated physical-device cold/warm timing, with a truthful loaded/initializing state and one shared model lock; a separate benchmark process cannot warm the server.

The original 50-session wording specifies a concurrent streaming-session **load test target**, without defining concurrent audio/inference mix. It cannot be satisfied by only four admitted sockets and should not be reduced to an idle connection count. Current measured transport admission remains **4 accepted, fifth refused**, and actual simultaneous inference capacity remains **one native call per process** by design; no concurrent real-ASR throughput or p50/p95/p99 load distribution was measured. [Proposed ADR 0013](decisions/0013-phase7-capacity-verification-proposal.md) seeks owner approval to assign distributed coordination to Phase 13 and unchanged 50-session verification to Phase 17. It is **not accepted**, and no roadmap or acceptance threshold has changed. Single-process deployment is the only supported streaming boundary today; per-process ticket replay/admission/cancellation cannot be called multi-worker safe.

Focused Phase 7/4 backend tests passed **17/17** (`cd backend; ..\\.venv\\Scripts\\python.exe -m pytest tests/test_phase7_streaming.py tests/test_phase4_asr.py -q`). Application code and frontend were unchanged in this follow-up, so the previous full backend **274 passed, 1 skipped** and frontend **40 passed**, TypeScript/build and fixture-based authenticated browser results remain the latest full regressions. The stage probe had one failed preparatory attempt because its fixture manifest was parsed as JSONL instead of a JSON array; the parser was corrected and the next run completed. The first local startup attempt also failed to generate a non-default JWT secret due to the host PowerShell/.NET API difference; that container was stopped and relaunched with a generated secret. No new physical microphone, audible playback, target-speaker, or 50-session evidence was obtained. Phase 7A remains **IN PROGRESS**.
