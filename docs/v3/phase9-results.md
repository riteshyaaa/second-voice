# Phase 9 speech results · 2026-12-12

**IN PROGRESS.** [ADR 0016](decisions/0016-phase9-speech.md) permits only independently testable work. [Voice matrix and technology review](tts-capabilities.md) and [API](../api.md) cover contracts, licenses, migration and limits.

## Assessment and changes

- Kept FastAPI, existing speech service, Phase 6 confirmation and rejection checks, Phase 8 preferences and language registry, card selection, typed reconstruction and browser playback. The old event referenced an editable row without an exact content binding. Vocabulary spoke directly, demo timers survived navigation, browser scoring favored network voices and controls could replay stale audio. Cloud preview lacked permission. Provider output was buffered before validation, Google WAV was wrapped twice, Azure interpolated raw XML and ElevenLabs had incompatible voice and format defaults. A tone was presented as a preview.
- Added owner and content binding, account-specific access credentials and stream ticket isolation. Each repeat reauthorizes. The authored shortcut explicitly confirms a new account record. Board and favorites show the spoken phrase and compare reviewed wording. New English seed phrases use English speech even with Hindi secondary labels. Existing cards retain their language. Fixed public examples accept only a catalog ID. No public text synthesis.
- One controller owns playback in a page. A new action cancels the previous request, invalidates callbacks and clears playback. Preparing → Synthesizing for cloud → Ready → Playing ↔ Paused → Completed, with Idle, Failed and Cancelled states. Ready for device means submitted to the browser. Stop, logout, page hide, account storage change and unmount invalidate pending work. No retained replay URL. Stop cannot recall transmitted text, guarantee interruption of remote compute or establish when sound stopped. Rate limits and duplicate exclusion are process-local. Separate tabs or repeated API calls after completion are distinct requests.
- Trial choices apply immediately. Save speech preferences persists rate, pitch, volume, provider, voice and language. Automatic selection uses a matching local voice. A missing selection requires user action. Device failure never authorizes cloud. A single cloud attempt requires the configured provider and one-use UI permission. A user may explicitly retry on device, type, show the words or use the board. No other provider runs automatically.
- No cache. The observed warm English renders do not warrant persisting private speech. Existing confirmation and TTS audit rows remain subject to account deletion. No new recording, training, voice enrollment or model installation.

## Real local evidence

Windows on Intel Core i5-1340P, CPU only. The disposable API authorized the exact non-sensitive test sentence “Riya, please do not take 15 milligrams of aspirin at noon.” for every trial. Run backend/scripts/phase9_windows_probe.ps1 against an isolated local test API on 18000. It deletes the test account and uses in-memory System.Speech output. These measurements describe the installed engine separately from Chrome. The first trial for each voice includes initialization costs. Times are ordered by trial.

| Desktop voice | Local API ms | Batch synthesis ms | Process CPU ms | Peak host MiB | WAV seconds / bytes | Real-time factor |
|---|---|---|---|---|---|---|
| David | 69.2, 40.9, 38.9 | 180.7, 30.0, 53.6 | 187.5, 31.25, 78.125 | 112.9, 117.7, 118.5 | 4.844 / 213652 | .0373, .0062, .0111 |
| Zira | 36.3, 39.4, 35.7 | 200.6, 39.6, 28.7 | 109.375, 46.875, 31.25 | 125.2, 126.3, 127.5 | 4.879 / 215192 | .0411, .0081, .0059 |

All six passed RIFF, size, mono 22050 Hz PCM16, frame alignment and nonzero payload checks. CPU covers the PowerShell process, peak working set includes prior trials and host overhead. No engine-only peak, concurrent-load distribution, time to first acoustic sample or queue delay was measured.

Authenticated headless Chrome with installed Microsoft David en-US, device volume zero, muted, no spy. Click to UI events in final run measured Preparing 4 ms, Ready 33 ms, Playing 371 ms, Completed 5249 ms. An earlier run measured 13/98/444/5321 ms. Repeat then Stop produced Cancelled and cleared browser speaking and pending flags. No physical output assessment. No local Hindi voice was listed. Hindi browser spy and mixed text authorization exercise routing only. No Hindi or mixed audio, human scores, clinical or communication outcome evidence.

## Engineering acceptance

| # | Result | Evidence or limit |
|---|---|---|
| 1 | Pass for tested paths | Owner/event/text/language binding, tamper and revocation checks, rejected and stale suggestion regression, new authorization for repeat |
| 2 | Pass for evidence labels | Runtime local inventory, cloud candidates only, no verified pronunciation claim |
| 3 | Pass | Bounded settings, runtime voice checks, persisted Chrome selection and zero volume |
| 4 | Pass for tested paths | Device-only cards, explicit cloud permission, preview and provider mismatch checks |
| 5 | Pass within worker | Admission, rate, timeout, body, canonical PCM and no-file tests. Browser internal buffers opaque |
| 6 | Partial | Stale-load tests, Chrome Stop and mocked pause/resume. Physical stop timing, all devices and remote termination unverified |
| 7 | Pass within one controller | Superseded response ignored, disabled busy controls and fresh repeat. No global cross-tab lock |
| 8 | Pass for tested failures | Explicit failure and manual alternatives. No live cloud fault injection |
| 9 | Pass | Authenticated typing, editing, confirmation and board workflows |
| 10 | Partial | Six real English WAVs and muted browser events. Other languages unavailable |
| 11 | Pass for available measurements | Above scope and missing measurements disclosed |
| 12 | Pass with platform skip | 293 backend passed, 1 skipped, 45 frontend passed, TypeScript, production build and browser checks |
| 13 | Pass | Matrix and open debt preserve unsupported capabilities |

Original dictionary, pronunciation, naturalness, accessible physical use and speaker outcomes remain open. No measured benefit justifies streaming or caching. Gate B and Gate C remain unverified. Phase 10 has not started and its original 0/6/9 dependencies are unchanged.

## Owner-assisted listening protocol

1. In a disposable account with speakers at a comfortable level, open Communicate, select Device only, English and a listed voice. Set volume above zero, speed and pitch to 1. Preview the fixed sample. Record whether sound actually occurs and the voice selected.
2. Type the benchmark sentence, choose Understand, review the original, put the exact sentence into Edit suggestion, resolve any blockers and choose Confirm my edit. Ask a listener who cannot see the text to transcribe what they hear after Speak confirmed text.
3. Repeat, pause, resume, then stop mid-sentence. Repeat again and navigate to the board. Check for continued sound, overlapping words or delayed restarts. Tap a card and compare against its displayed phrase. Check keyboard focus, status announcements and reachable Stop.
4. With an installed local Hindi voice, repeat in new messages with “रिया को आज १५ मिलीग्राम एस्पिरिन मत देना।” and “Riya को आज 15 mg aspirin मत देना।” using Hindi and Hinglish respectively. Mark missing voices unavailable. Never approve a cloud request as an implicit substitute.
5. Record discrepancies, timings, effort and voice/device versions per the [evaluation plan](evaluation-methodology.md). Keep recordings off unless separately consented. Discard the test account via account deletion.
