# Phase 7 — Real-time streaming

**2026-12-28 · Gate A engineering.** Synthetic Chrome audio reached a real local final transcript. The client aims to finish at 59 active seconds. Concurrent capacity and physical recording remain open. [Details and limits](../decisions/0030-local-voice-review.md).

**Priority/class:** M / medium. **Prerequisites/dependencies:** 7A follows verified 6A and Phase 1/4 engineering under accepted ADR 0011; 7B requires 6B and authorized target-speaker evidence. **Status:** 7A IN PROGRESS; 7B BLOCKED.

## Objective and technical requirements

Use appropriate browser audio APIs and WebSockets or justified equivalent for partial/final transcripts and low-latency streaming. Provide push-to-talk, adjustable pauses, manual completion, start/pause/resume/stop/cancel, reconnect, chunk dedupe/sequence, heartbeat, backpressure, bounded buffers, session timeouts and interruption recovery. Model IDLE→RECORDING→TRANSCRIBING→REVIEWING→CONFIRMED→SPEAKING→COMPLETE plus failure/cancel/reconnect. Mark partials clearly; never speak partial/unconfirmed text. Isolate hot path from background jobs. Measure first partial/final/reconstruction/first audio/end-to-end latency and capacity. Require real microphone, no duplicate finals, support slow pauses, no post-cancel speech, and size limits.

## Existing components to reuse

Recorder, ASR providers, session API.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

State machine, reconnect/dedupe, real mic and latency measures. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

**2026-12-06, Phase 7A engineering in progress:** Reused the batch recorder and WAV conversion as fallback, session owner lookup, request-only transcript persistence, ASR provider registry and semaphore, local model reuse, Phase 2 audio normalization/quality, Phase 6 reconstruction/confirmation, and typing/board paths. The new [ADR 0012](../decisions/0012-phase7-streaming-transport.md) records a bounded WebSocket with a short-lived ticket, origin check, one active connection per user, four per process, 16 kHz PCM chunks, ordered acknowledgements/events, 60-second decoded-audio cap, heartbeat/idle close, manual pause/finalize/cancel, and explicit restart after connection loss. Browser capture uses AudioWorklet. Local Whisper is labelled **chunked incremental batch**, not native streaming; provisional output is replaceable and cannot be confirmed or spoken. Finalization calls the existing ASR route once, then the existing reconstruction review path. No database migration or durable audio storage was added.

**Changed implementation:** `backend/app/api/streaming.py`, `backend/app/main.py`, `backend/app/services/asr_providers.py`, `backend/Dockerfile`, `frontend/lib/streaming.ts`, `frontend/public/stream-processor.js`, `frontend/lib/api.ts`, `frontend/app/communicate/[sessionId]/page.tsx`, `backend/tests/test_phase7_streaming.py`, `backend/tests/test_phase4_asr.py`, `backend/scripts/phase7_stream_bench.py`. Phase 7A still needs successful actual inference, latency/capacity measurements and browser final review before verification. The original Phase 7B real-microphone/target-speaker acceptance remains intact.

**Actual checks:** `cd backend; ..\.venv\Scripts\python.exe -m pytest tests/test_phase7_streaming.py -q` passed 8 synthetic tests. Final sequential `cd backend; ..\.venv\Scripts\python.exe -m pytest -q` passed 271, skipped 1. An intermediate run failed one stale Phase 4 assertion about the old `batch` capability flag (270 passed, 1 failed, 1 skipped); its expectation was corrected to reflect real batch support and the final run passed. `cd frontend; npm test -- --run` passed 40, and `npm run build` passed TypeScript and production compilation. Authenticated Chromium with synthetic Web Audio microphone observed live connected recording, pause/resume, cancel, batch fallback and a finalization failure with confirmed speech locked. A separate typed demo sample spoke only after explicit confirmation through a browser speech spy. It did not observe a successful live final transcript or provisional ASR because no usable provider was configured in the isolated browser service.

**Actual local inference attempt:** `cd backend; ..\.venv-asr\Scripts\python.exe -m scripts.phase7_stream_bench --model ../models/whisper-small-hindi-ct2 --max-samples 2` selected one archived English and one Hindi FLEURS clip (10.56 and 9.12 seconds). Three English and two Hindi incremental windows plus two final calls all failed before model loading with `OSError: [WinError 4551] An Application Control policy has blocked this file` from CTranslate2's native library import. The general backend environment instead reports `ASR_MODEL_UNAVAILABLE` because the optional runtime is absent. No valid first-partial, final latency, real-time factor, WER/CER or streaming stability measurements resulted. The prior Phase 4 baseline remains historical evidence, not a Phase 7 measurement. Peak process working set in this failed probe was 113,442,816 bytes and does not measure model memory. See [evaluation method](../evaluation-methodology.md) and [debt](../technical-debt.md). **Phase 7A remains IN PROGRESS, not verified.**

## Prerequisite assessment, 2026-12-06

[ADR 0011](../decisions/0011-phase7-engineering-dependency-proposal.md) was approved by the owner on 2026-12-06. Verified Phase 6A engineering authorizes Phase 7A. Phase 6B and Phase 7B still require target-speaker evidence; Gate B and Gate C remain unverified.

## Runtime recovery and actual verification, 2026-12-06

Windows Code Integrity events 3033/3077 identify an enterprise-signing block on the unsigned `ctranslate2.dll`; the model checksum still matches Phase 4. Docker Linux CPU INT8 loaded the same read-only artifact and completed actual incremental windows and final recognition on two archived typical-speech clips. An authenticated browser using that backend and a permitted clip as a synthetic media stream observed provisional text, pause/resume, final transcript review, confirmation, exact confirmed speech in a spy and cancellation. Physical microphone and audible playback were not tested. Finalization now waits at most 25 seconds for an active provisional call to release the native model lock, and ticket replay bookkeeping cannot clear unexpired entries. Focused streaming tests passed **11**; full backend passed **274, skipped 1**. See [Phase 7A runtime results](../phase7a-runtime-results.md) for exact metrics, commands and criterion-by-criterion acceptance. **Phase 7A remains IN PROGRESS**; owner-assisted physical-device latency, long-pause behavior, cancellation timing and audible speech, plus original 50-session verification, remain open. Phase 7B, Gate B and Gate C remain unverified. Phase 8 may proceed only for its independently testable engineering subset under accepted ADR 0014.

**Final engineering follow-up, 2026-12-06:** [Docker local instructions](../phase7a-local-docker.md) give exact artifact, image, readiness, application, benchmark and owner microphone steps. A fresh-process probe separated 10.648 s model initialization, 6.143 s artifact hash, 0.309 s imports and 0.006 s preprocessing; the identical 2 s clip took 1.247 s on its first loaded-model call and 1.081 s warm. One offline stop-during-provisional slot check waited 1.299 s and ran final inference in 1.330 s; it is not live end-to-end latency. No warm-up, schedule or cap change was justified from one clip. Focused Phase 7/4 tests passed 17/17; app/frontend code and their earlier full regressions were unchanged during this follow-up. Physical-device timing remains owner-assisted and unmeasured. Owner accepted [ADR 0013](../decisions/0013-phase7-capacity-verification-proposal.md): Phase 13 implements distributed coordination/scalability and Phase 17 verifies the unchanged 50-session requirement. No capacity criterion is satisfied by reassignment. Phase 7A remains **IN PROGRESS**.

## 2026-12-28 · Gate A engineering

Live start accepts selection and level adjustment for the final pass. Partial hypotheses remain local. [Speech choices and remaining evaluation](../decisions/0031-speech-options.md).


### 2026-12-30 · Local Hindi recognition (ADR 0036)

Hindi can use TinyASR for provisional windows and a final full recording pass. Finalization cancels unfinished TinyASR preview work. This is incremental batch inference. Test coverage includes a synthetic Hindi WebSocket finalization with cloud permission off.
