# Phase 2 — Advanced audio intelligence

**Priority/class:** M / high. **Prerequisites/dependencies:** 0–1. **Status:** IMPLEMENTED; engineering verification complete on synthetic and simulated paths, target-speaker evidence open under Gate B.

## Objective and technical requirements

Improve capture, format/size/duration validation, sample/channel/volume normalization, noise/clipping/silence/quality analysis, adaptive VAD, streaming buffers and configurable segmentation. Evaluate FFmpeg, Librosa, PyTorch audio, Silero/WebRTC VAD, and suitable denoisers against real needs. Preserve low-volume speech and long pauses; never aggressively remove atypical speech. Retain original audio and derivative provenance. Compare original and enhanced audio before production routing. Reject invalid/oversized uploads safely; guide users without blame. Score processing consistency and retention/consent.

## Existing components to reuse

Recorder, audio_service, audio_intelligence, derivatives.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Safe validation, atypical pause protection, original/derivative comparison. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings, 2026-12-04

Existing recorder, browser WAV conversion, upload middleware, `audio_service`, `audio_intelligence`, `AudioDerivative`, ASR provider registry, consent/revocation/retention paths and restoration stage boundaries were reused. The old MIME check accepted any `audio/*`, WAV could be truncated, 24 kHz was returned by a function named 16 kHz, antiphase stereo could cancel, quality treated quiet/short/continuous speech-like signals as grounds to rerecord or noise, and no activity metadata/pause option existed. The raw WebM/MP4/AAC MIME list overstated server decoder support. The browser did not offer recording cancellation.

The Phase 2 path now checks signature, declared container, decoder metadata, RIFF chunk completeness, rate/channel/duration, 15 MB input, 1.92 MB decoded output, and bounded decoder/request work. A four-byte RIFF length undercount is tolerated only with complete chunk bytes and repaired in a decoding copy; the source remains unchanged. The server supports WAV PCM, MP3, Ogg Vorbis and FLAC; browser WebM/Opus or MP4/AAC is converted to WAV locally. Source format characteristics and measured/estimated quality fields are stored on the existing JSON column. Typed quality, activity, source and ASR representation contracts distinguish original from normalized and unavailable enhanced/segmented/restored audio. Activity regions use relative 20 ms RMS frames, selectable 2/4/8 second pause tolerance in the browser (API accepts 0.2–10), 0.3-second padding, 40 ms minimum activity and bounded sensitivity. No VAD crop or automatic stop is used; full audio goes to ASR. Short utterances no longer suppress conditional secondary ASR. The browser offers an explicit cancel button and accessible guidance. Normalized derivatives retain source linkage, method/version, parameters, warnings and objective duration/RMS/clipping comparison. No enhancement or restoration waveform is promoted; original audio is unchanged during authorized retention. See [ADR 0005](../decisions/0005-phase2-conservative-audio-processing.md).

No dependency or schema migration was added. The [audio evaluation](../audio-evaluation-phase2.md) and [raw benchmark](../audio-benchmark-phase2.json) record one licensed typical-speech pronunciation and synthetic signals: 13 decoded cases and four rejected cases, with duration preservation, clipping and latency/allocated-memory observations. They do not demonstrate intelligibility or dysarthric-speech benefit. The final focused backend run passed **57**; full backend **179 passed, 1 skipped**; frontend **40 passed**, TypeScript and Next production build passed. Authenticated Chromium passed **10/10** checks with a synthetic microphone and speech spy, including cancellation, transient/consented storage, revocation, board fallback and confirmed-only speech. Existing development hydration warning remained. No live provider, physical microphone, manual screen reader or target-speaker audio was evaluated.

**Engineering acceptance:** Secure bounded ingestion, measured and labelled quality, traceable original-preserving normalization, configurable pause-aware activity metadata, failure cleanup, consent/authorization paths and reproducible synthetic processing are verified in local engineering checks. Gate B effectiveness and Gate C release readiness are **not verified**. Native decoder worker cancellation is cooperative; process-wide native memory, reverse-proxy limits and actual atypical-speech region retention need later evidence. Phase 3 may begin for licensed data evaluation, with no effectiveness claim until its measurements exist.
