# Second Voice

Second Voice is an assistive communication workspace for people with dysarthria or other speech intelligibility difficulties. Record a message, type it, or choose a phrase card. Review the words, then display the message or play it aloud.

Second Voice is an **internal research and engineering preview**. Effectiveness for people with atypical speech, accessibility conformance, and production readiness still require evaluation. [Current status](docs/v3/implementation-status.md)

## Quick start

### Run locally on Windows

Use PowerShell, Python 3.13, and Node.js 24 with npm. The speech launcher requires the verified `models/whisper-small-hindi-ct2/` bundle. The weights are supplied separately. [Model requirements](docs/v3/decisions/0030-local-voice-review.md#run-on-this-windows-machine)

Run these commands from the repository root.

```powershell
py -3.13 -m venv .venv-asr
.\.venv-asr\Scripts\python.exe -m pip install -r backend/requirements-asr-local.txt
npm.cmd --prefix frontend ci
.\.venv-asr\Scripts\python.exe backend/scripts/local_voice.py
```

Open [http://localhost:3000](http://localhost:3000), create a local account, and go to **Communicate**. The API runs on port 8000 and exposes a [readiness check](http://localhost:8000/readyz). The launcher stores the local SQLite profile under `~/.second-voice`. Sign in again after restarting the launcher.

### Optional local Hindi recognition

Run `.\.venv-asr\Scripts\python.exe backend/scripts/install_tinyasr.py` from the repository root before starting the launcher. It downloads and verifies the [TinyASR Hindi pack and runtime](docs/v3/decisions/0036-local-hindi-asr.md) once. For a standalone API, set `LOCAL_TINYASR_DIR` to the absolute path of `models/tinyasr` and ensure Node.js is on PATH.

Choose **Use local speech tools** if cloud tools are selected, then choose **Hindi**. Hindi uses TinyASR on the local server. English, Hinglish and automatic detection use Whisper. Without the pack, Whisper remains the local default for all languages.

### Run without model weights

Use the [interactive preview setup](docs/v3/preview/setup.md#interactive-writing-and-review) to try typing, local suggestion review, and the communication board without speech recognition. For PostgreSQL and container-based development, see the [local staging guide](docs/v3/local-staging.md).

### Enable Meta (optional)

Place `META_API_KEY` in a private `.env` at the repository root. Launch with the same installed model bundle and add `--meta`.

```powershell
.\.venv-asr\Scripts\python.exe backend/scripts/local_voice.py --meta
```

This selects Meta for transcription and suggestions by default. The workshop asks for permission before sending audio or text. Recognition and suggestion providers can be selected separately under **Speech and suggestion models**. See the [configuration reference](.env.example) and [provider settings](docs/v3/decisions/0031-speech-options.md).

## How it works

1. **Record or type.** Record a batch or live message, enter text, or choose a phrase on the board. The workshop offers English, Hindi, and Hinglish input choices.
2. **Check the suggestion.** Compare it with the original words. Tap a word to edit it, or answer a clarification question when a reading is uncertain.
3. **Confirm and share.** Choose **Accept suggestion** or **Save changes**. Play the confirmed wording or show the message as text.
4. **Save useful wording.** Use **Save to vocabulary** for a reusable phrase. **Remember this correction** lets consistent approved corrections inform future suggestions.

### Hands-free recording

In Communicate, open **Voice commands**. On the local launcher, choose **Listen with local Whisper**. The first command can take longer while the model loads. Wait for **Stop recording** to appear before speaking your message. Pause for a second between your message and the next command.

Compatible browsers also offer **Listen on this device** with an English speech pack. The separate browser speech service can send microphone audio to its provider, including speech between commands. It requires a separate opt-in.

Wait for the listening indicator. Say each command separately in English and pause before the next one.

| Say | Result |
| --- | --- |
| Start the recording | Begin a regular recording |
| Stop recording | Finish and review the message |
| Cancel recording | Discard the current capture |
| Start a new recording | Replace the current draft and record again after stopping or cancelling |

The microphone keeps listening between recordings until you turn commands off. Leaving the tab switches commands off. In-app navigation keeps stop and cancel available during capture. Check the draft for any captured command words. Voice commands cannot approve messages, speak them or grant cloud permissions.

The [offline writer](docs/v3/preview/setup.md#interactive-writing-and-review) can display typed messages once it has been initialized online. Audio retention is optional. Cloud processing, personalization, and training have separate permissions. [Privacy and data handling](docs/v3/preview/regression.md)

## Project layout

| Path | Purpose |
| --- | --- |
| [frontend/](frontend) | Next.js, TypeScript, and Tailwind workspace |
| [backend/](backend) | FastAPI, SQLAlchemy, Alembic, and speech providers |
| [docs/v3/](docs/v3/README.md) | Architecture, evaluation, and development notes |

See the [architecture](docs/v3/current-architecture.md), [evaluation protocol](docs/v3/communication-trials.md), and [roadmap](docs/v3/implementation-roadmap.md).

## Development and contributing

Run frontend tests with the installed Node dependencies. Run backend tests from a fresh PowerShell session using the installed Python environment above.

```powershell
npm.cmd --prefix frontend test

Push-Location backend
$env:APP_ENV = "test"
..\.venv-asr\Scripts\python.exe -m pytest -q
Pop-Location
```

Read [AGENTS.md](AGENTS.md) and the [test and CI guide](docs/v3/ci-cd.md) before contributing. Use synthetic inputs in tests. Keep credentials, private recordings, model weights, and restricted datasets out of Git. Report sensitive issues privately to the project owner.

## License and distribution

The repository has no project-wide code license. Obtain permission before reuse or redistribution. Models, datasets, and dependencies have their own terms. Use the sanitized snapshot for external source review and consult the [publication notes](docs/v3/preview/publication.md) before sharing repository history or artifacts.
