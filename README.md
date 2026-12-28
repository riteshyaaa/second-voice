# Second Voice

[Run the local CPU speech and review workflow](docs/v3/decisions/0030-local-voice-review.md) with the checked model and no cloud credentials.

[Source publication review](docs/v3/preview/publication.md) · Use the sanitized source snapshot for review. The previous local preview tag and Git history still contain excluded data.

**Research and engineering prototype for assistive communication.** People with dysarthria or other speech intelligibility difficulties may need a way to correct a transcript, show a message or use a phrase card when speech recognition is unreliable. Second Voice keeps the original transcript visible and lets the speaker decide which words can be spoken.

**Internal preview only.** Target-user effectiveness, accessibility conformance and production readiness remain unverified. No controlled pilot or public release is authorized.

[Setup and demo](docs/v3/preview/setup.md) · [Engineering evidence](docs/v3/preview/README.md) · [Case study](docs/v3/preview/case-study.md) · [Open requirements](docs/v3/preview/next.md)

## Communication workspace

![Running workspace with recording, writing and language choices](docs/v3/preview/workspace.png)

- Record in batches or stream audio for provisional recognition and a separate final transcript. Review suggestions, ask for clarification or edit. Reconstructed speech requires explicit server-checked confirmation.
- Choose English, Hindi or Hinglish input preferences. Adjust display and speech controls. Language selection does not guarantee recognition quality or an installed voice.
- Type and show a message, use account cards online or open the public writer after initialization for offline communication. Private history and model inference require connectivity to the application.

<details>
<summary>See the communication board</summary>

![Running communication board with message review, categories and needs cards](docs/v3/preview/board.png)

Both screenshots come from a local production build with a synthetic account.

</details>

## Local staging architecture

```mermaid
flowchart LR
  U[Next.js workspace in browser] -->|HTTPS / WSS| N[nginx]
  N --> W[Next.js server]
  N --> A[Two FastAPI replicas]
  A --> P[(PostgreSQL 16)]
  A --> S[(Private audio)]
  A -->|Unix socket| R[Offline ASR worker]
  M[Read-only model] --> R
```

TypeScript, React and Tailwind power the workspace. Python, SQLAlchemy and Alembic support the API and database. Docker Compose runs the local TLS rehearsal with CPU INT8 Whisper via faster-whisper and CTranslate2. [Request lifecycle and trust boundaries](docs/v3/preview/architecture.md).

## Quick start without weights

Use a **fresh disposable copy of the sanitized source**, Windows PowerShell, Python 3.13, Node 24, npm and Chrome. No secrets or .env required. This launches temporary loopback servers, runs five browser programs and shuts them down. For a session you can operate yourself use the [interactive instructions](docs/v3/preview/setup.md#interactive-writing-and-review).

```powershell
py -3.13 -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py -m pip install -r backend/requirements-ci.txt
$env:SV_FRONT = (Resolve-Path frontend).Path
$env:NEXT_PUBLIC_API_URL = "http://localhost:18000"
$env:NEXT_TELEMETRY_DISABLED = "1"
$env:CHROMIUM_PATH = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
Push-Location frontend
npm.cmd ci --ignore-scripts
npm.cmd run build
npm.cmd install --ignore-scripts --no-save playwright-core@1.56.1
$env:PLAYWRIGHT_CORE_PATH = "$env:SV_FRONT/node_modules/playwright-core"
New-Item .sv17-disposable -ItemType File -Force
Pop-Location
Push-Location backend
& $py -m scripts.phase17_browser
Pop-Location
```

The browser suite uses temporary SQLite, synthetic inputs and selected mocks. [PostgreSQL and real inference](docs/v3/preview/setup.md#postgresql-and-real-inference) require Linux containers and, for the real speech exercise, a separately authorized model and private audio archive. Windows application control blocked native decoding on the test machine. Do not disable protections.

## Privacy and evidence

Audio storage is optional. Sending text for review can create history. Contextual personalization, calibration, external processing and training have separate permission boundaries. A saved recording alone never grants training permission. Owner checks, revocation and deletion paths are tested locally. Backup reconciliation and independent security review remain open. Use synthetic data only. [Security and privacy review](docs/v3/preview/regression.md).

The recording-free backend regression on 14 December passed 382 tests with two Windows skips. On 13 December 2026 a disposable checkout passed 380 backend tests with two Windows skips, 57 frontend tests, TypeScript, production build and the five browser programs after a test harness correction. **37 critical modules missed the coverage threshold.** Image security acceptance also failed.

A 10.56 s archived English fixture over local WSS took 2.157 s to first provisional and 3.357 s from finalize to final. This unpaced observation cannot establish live latency. Four simultaneous workflows finished in one earlier wave. The 50-session and uptime targets remain open. [Benchmark ledger](docs/v3/preview/benchmarks.md).

## Roadmap and contributions

[Phase 20A](docs/v3/decisions/0027-internal-preview.md) packages the engineering work. Priorities include security remediation, critical coverage, device accessibility, representative load and separately approved external evaluation. See the [complete roadmap](docs/v3/implementation-roadmap.md).

Read [AGENTS.md](AGENTS.md) and [v3 documentation](docs/v3/README.md). Propose focused changes with reproduction steps, tests, consent and failure cases and updated evidence. Follow the [local CI instructions](docs/v3/ci-cd.md). Never include credentials, recordings, model weights, restricted data or raw logs. Report sensitive issues privately to the owner.

## Rights

No repository-wide code license was found. Obtain permission before reuse or distribution. Dependencies retain their own terms. Historical typical-speech measurements used [Google FLEURS](https://huggingface.co/datasets/google/fleurs), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), locally selected for engineering evaluation. The source snapshot excludes the recordings, transcript manifest and per-clip wording. See [dataset restrictions](docs/v3/phase19-datasets.md) and [model provenance](docs/v3/phase4-local-asr.md) for the separately held Hindi model, recorded upstream Apache-2.0 declaration and incomplete conversion lineage. This preview grants no model or dataset redistribution rights.

## Speech and suggestion models

In the workshop, open **Speech and suggestion models**. Choose recognition and draft review separately. Local Whisper and local review work without cloud keys on the configured Windows CPU launcher. Use **Recording options and permissions** for optional replay. [Configuration, privacy and model limits](docs/v3/decisions/0031-speech-options.md).
