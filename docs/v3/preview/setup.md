# Clean local installation and demo

Extract the sanitized source ZIP to a new disposable directory. The steps do not require Git history. No repository .env, owner DB, participant data or API keys. Use Windows PowerShell, Git, x64 Python 3.13, Node 24 with npm, Chrome. Start with unused loopback ports 13000 and 18000. Use a fresh shell without inherited application secrets. Stop on any nonzero install, test or build exit. Commands start at the clone root.

```powershell
$root = (Get-Location).Path
$run = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
New-Item -ItemType Directory $run
py -3.13 -m venv .venv
$py = "$root\.venv\Scripts\python.exe"
& $py -m pip install -r backend/requirements-ci.txt
& $py -m pip check
$env:NEXT_PUBLIC_API_URL = "http://localhost:18000"
$env:NEXT_TELEMETRY_DISABLED = "1"
Push-Location frontend
npm.cmd ci --ignore-scripts
node node_modules/typescript/bin/tsc --noEmit --incremental false
npm.cmd test -- --maxWorkers=2
npm.cmd run build
Pop-Location
```

## Interactive writing and review

In that shell run the API. This mirrors the temporary development database of the browser runner. Keep this shell open.

```powershell
$env:APP_ENV = "development"
$env:DATABASE_URL = "sqlite:///$run/demo.db"
$env:STORAGE_DIR = "$run/audio"
$env:JWT_SECRET = & $py -c "import secrets; print(secrets.token_hex(32))"
$env:CORS_ORIGINS = "http://localhost:13000"
$env:PRIMARY_ASR_PROVIDER = "meta-asr"
$env:META_API_KEY = ""
$env:LOCAL_ASR_MODEL = ""
$env:TTS_PROVIDER = "webspeech-fallback"
Push-Location backend
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 18000 --no-access-log --ws-max-size 45000
Pop-Location
```

In a second terminal from the clone root run

```powershell
Set-Location frontend
$env:NEXT_PUBLIC_API_URL = "http://localhost:18000"
node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 13000
```

Check http://127.0.0.1:18000/readyz then visit http://localhost:13000/register in a fresh browser profile. Local development cookies differ from secure staging. Recognition is intentionally unavailable here. Keep the localhost spelling for the UI and API origin. Rebuild after changing the public URL.

1. Register a random example.com identity with a disposable generated password. Sign in, open Communicate, switch English, Hindi and Hinglish, then return to English. Expand writing preferences or use Settings to try contrast and text size.
2. Type “Please bring water”. Show message displays it. Understand saves to history and requests a suggestion. Leave cloud processing off. Inspect the original and actual suggestion or request for clarification. A rules result may repeat the input. Keep original or edit to “Could I have some water, please?” Confirm my edit. Check Speak confirmed text, then edit again and verify the lock returns. Do not imply audible playback.
3. Open Board, select a needs card, review and show it, then cancel and clear. Open Write offline online first and wait for the writer to initialize. Reload /write offline, try the public language controls and display a synthetic draft. Reconnect and check it remains in the page. Never enter private data. A first visit without connectivity cannot install the shell.
4. Log out, close the temporary profile and stop both terminals with Ctrl+C. Discard only this run's disposable directory and profile after checks. Leave other databases and backups alone.

## Repeatable browser checks

From the first shell at root after both processes stop, or immediately after building, run the following. The runner starts both servers and uses its own SQLite database. It exercises registration, languages, suggestion review, editing and speech locks, simulated microphone permission, batch and live cancellation, cards, offline navigation and reconnect. It stops its own Next process during the outage. Some recognition, health, audio and voice cases use test doubles. See [browser tests](../../../frontend/tests).

```powershell
$env:SV_FRONT = "$root/frontend"
$env:CHROMIUM_PATH = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
npm.cmd install --prefix "$run/tools" --ignore-scripts --no-save playwright-core@1.56.1
$env:PLAYWRIGHT_CORE_PATH = "$run/tools/node_modules/playwright-core"
New-Item "$root/frontend/.sv17-disposable" -ItemType File -Force
Push-Location backend
& $py -m scripts.phase17_browser
Pop-Location
```

Expect five zero exits. Inspect browser-*.log locally. Use a production build, allow Chrome startup and verify the installed worker controls the page. An offline browser toggle alone may still allow worker requests.

## PostgreSQL and real inference

Use Docker Desktop Linux amd64 with a local socket, Compose supporting !reset (tested 5.6.1), OpenSSL and [resource and port requirements](../local-staging.md). On this Windows host Code Integrity blocked ctranslate2.dll with WinError 4551 before decoding. Keep policy intact and use [Linux inference](../phase7a-runtime-results.md). No model is supplied. Without authorized existing weights, stop after the browser lane or run just the PostgreSQL test.

The PostgreSQL test is independent of the audio archive. From root build the postgres target in [local staging](../local-staging.md) or use its reviewed existing tag. The following starts a separate temporary PostgreSQL instance and checks migrations, upgrades and failure handling. No host database setup needed.

```powershell
$env:APP_ENV = "test"
$env:STORAGE_DIR = "$run/tests"
$env:SV_TEST_PG_IMAGE = "sv18-postgres:pg16-18a1"
$env:SV17_REPORT = $run
Push-Location backend
& $py -m scripts.phase17_postgres
& $py -m scripts.phase17_coverage
Pop-Location
```

Run tests sequentially in a separate clean shell from manual development with no DATABASE_URL. For staging, set $root and $py as above. Point the following prompt at the authorized absolute directory. Reject missing, extra, linked or changed files. Compare against [the four pinned hashes](../../../backend/app/research/lifecycle.py).

```powershell
$env:SV18_MODEL_DIR = (Resolve-Path (Read-Host "Existing CT2 directory")).Path
Push-Location backend
& $py -c "from app.research.lifecycle import check_bundle,BUNDLE; from pathlib import Path; import os,sys; sys.exit(0 if check_bundle(Path(os.environ['SV18_MODEL_DIR']),BUNDLE) else 1)"
Pop-Location
if ($LASTEXITCODE) { throw "Model check failed" }
```

The optional --exercise path requires the [private archive preflight](publication.md#authorized-private-reproduction) in the same shell. Omit --exercise for readiness without recordings. No real-input run is available from this source tree alone.

Follow the five sequential builds in [local staging](../local-staging.md), keeping the external model path and using a new application tag for rebuilds. Skip builds only for already verified matching local images. The rehearsed tag was h26. From backend run `& $py -m scripts.stage h26 --exercise` with the matching tag. The job generates secrets and a short-lived certificate, runs locked Alembic migrations before replica readiness, and uses only disposable project volumes. Do not run a second migration against owner storage.

Watch for TLS and secure cookie checks, remote logout denial, real provisional and final timings from the archived English fixture, evidence equality, exact confirmation, remote cancellation, quarantine restore and worker recovery. The [driver](../../../backend/scripts/phase13_runtime.py) explicitly substitutes a synthetic edit “Please wait.” and verifies the returned device authorization. It tests the API separately from typed UI reconstruction. [Exercise code](../../../backend/scripts/stage_checks.py) redirects transport to real loopback WSS, kills only that project's worker and requires a successful new decode. No physical microphone or speaker proof.

For manual inspection add --hold and check `curl.exe --cacert <printed-cert-path> https://127.0.0.1:18443/readyz`. Never bypass TLS verification. Check ports 18443/18080, subnet conflicts, free memory, image tags and read-only mount access if startup expires. Stop competing builds before retrying. Press Enter to tear down. If interrupted follow the project-label checks in local staging. Never prune global resources.
