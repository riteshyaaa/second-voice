# 0030 · Local speech and speaker-controlled review

Accepted for engineering use on 2026-12-28. Gate A only.

A recognition failure must leave a usable route to communicate. The speaker must be able to retain the original, inspect an alternative and confirm exact words. A correction should work without sending a voice to a third party. Judged against those requirements, the existing CPU recognizer plus local rules and personal choices works without credentials or a new dataset. Fine-tuning would require separately authorized recordings and speaker-held-out evaluation. Regenerating after each answer would risk losing edits, increase response time and require a new cloud decision.

## Run on this Windows machine

From the repository root in PowerShell, with the existing Node modules, Python environment and checked model folder installed, run

```powershell
.\.venv-asr\Scripts\python.exe backend\scripts\local_voice.py
```

Open [the local application](http://localhost:3000), register a local account and open Communicate. Use localhost consistently for cookies. The API listens on 127.0.0.1 port 8000. Use Ctrl+C to stop. For other free ports supply both `--web-port` and `--api-port`. The launcher uses Next development mode by default. It creates a separate SQLite database and private audio directory under `~/.second-voice`. Use a dedicated `--data-dir` for a different profile. Protect this directory as personal data. It persists across restarts. The signing secret changes each launch so sign in again. Existing installations and historical sessions are separate.

On a clean machine install the repository's frontend dependencies with `npm ci` in frontend and use an isolated Python environment with `backend/requirements-asr-local.txt`. The launcher requires the existing operator-supplied `models/whisper-small-hindi-ct2` folder and checks all four hashes in `app.research.lifecycle.BUNDLE`. It fails closed for missing or changed files. No download, redistribution or training is included. See the [source model](https://huggingface.co/bohraanuj23/whisper-small-hindi) and [faster-whisper runtime](https://github.com/SYSTRAN/faster-whisper/tree/v1.2.1). The source checkpoint alone is insufficient to satisfy the converted bundle check.

## Try it

1. In Vocabulary, save a phrase such as “Please bring some water” with the optional recognition spelling “wa”. This also creates a separate correction. Manage it in correction history. Turn off personalization to exclude it.
2. Type “Wa.” and choose Understand. Choose the saved wording or keep your draft. A phrase is an optional text choice. It does not train a sound.
3. Try batch or live recording. Stop at a natural break. The interface aims to finish at 59 active seconds to leave room under the 60-second decode limit. Background throttling can delay timers. Live recording also has a three-minute connection limit. Wait for the final transcript. Live and default batch requests keep transcripts without retaining audio.
4. Check uncertain words. Choose an option, type or explicitly skip. Apply a preview only if it says what you mean. Repeated or missing spans need a manual edit. Confirm the exact message and choose Speak. Device speech needs an installed local voice for the selected language. Use Show message or the board when speech is unavailable.
5. If a retained recording fails recognition, retry from the same workspace. Revocation removes the stored audio. Confirmed text remains accessible in History. For shared devices, sign out and protect the operating system account.

## Evidence and limits

On this i5-1340P, 16 GB Windows machine, the installed Python 3.13 environment loaded faster-whisper 1.2.1 and CTranslate2 4.9.2 on CPU int8. Four short English Windows synthetic utterances matched the expected wording in a direct engineering probe. Observed times in seconds were 4.41 cold and 2.28, 2.08, 2.20 warm. These are single observations. Digital silence with a vocabulary prompt previously produced words. The provider now bypasses decoding for all-zero PCM. This leaves quiet speech eligible and cannot prevent hallucinations in noise.

The authenticated Chrome test uses a synthetic WAV as microphone input, a disposable database, real local batch and live recognition, and a simulated Web Speech output. It checks for the expected word “water”, speaker approval, exact playback text, history, original audio access and revocation. It does not measure audible quality, physical microphone performance, latency under load, or accuracy on atypical speech. No clinical or multilingual effectiveness claim follows. Earlier Windows loader failures remain historical evidence. Gate B requires consented representative evaluation and Gate C remains closed.

For a repeatable test build frontend with NEXT_PUBLIC_API_URL=http://localhost:18000 in a disposable copy. Set SV_FRONT to that absolute copy path, SV_PYTHON to the absolute ASR interpreter, CHROMIUM_PATH and PLAYWRIGHT_CORE_PATH to installed Chrome and playwright-core, and SV_CHECK_AUDIO to an absolute synthetic WAV saying “Please bring me some water.” With ports 13000 and 18000 free, run `node --test frontend/tests/local-voice-browser.cjs` from the repository root. Run Python test suites sequentially because conftest owns a shared disposable SQLite file.

## Rollback

Stop the optional launcher. Keep the profile directory private. The additive API fields require no schema migration. Deploy the review client and server together. Existing answers without a content fingerprint must be reviewed again. Preserve confirmation records and revocation checks on rollback.
