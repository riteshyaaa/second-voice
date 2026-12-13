# Local replica runbook | 2026-12-12

**Private inputs · 2026-12-14.** For archived speech only, complete the [external archive preflight](preview/publication.md#authorized-private-reproduction) first. Keep `$clips` and `SV_BENCH_ROOT` in the same private shell. Never download or stage audio. Public tests need neither variable.

## Focused Linux runtime runbook | 2026-12-12

Use an entirely fresh project, empty loopback ports and the verified existing model in [the results](phase13-results.md). Tests intentionally pause API 1, kill and restart the inference worker, inject an unexpected file in a synthetic account directory and stop the worker. Run from the repository root in PowerShell using the backend test Python environment with websockets 17.4. Set the random SV13_PASSWORD and SV13_SECRET and the local-whisper SV13_PROVIDER and SV13_MODEL values in the Docker Linux section below. Keep them in the current shell. No model downloads.

```powershell
$env:SV13_PROJECT = "sv13focus" + [guid]::NewGuid().ToString("N").Substring(0,8)
$overlay = Join-Path $env:TEMP "$env:SV13_PROJECT.yml"
$services = @{ api1=@{image="sv13-focused:api"}; api2=@{image="sv13-focused:api"}; migrate=@{image="sv13-focused:api"}; asr=@{image="sv13-focused:asr"; environment=@{SV13_LOCAL_TIMINGS="1"}; volumes=@("./backend/app/asr_worker.py:/srv/app/asr_worker.py:ro")} }
@{services=$services} | ConvertTo-Json -Depth 6 | Set-Content $overlay -Encoding ascii
$dc = @('compose','-p',$env:SV13_PROJECT,'-f','docker-compose.phase13.yml','-f',$overlay,'--profile','local-asr')
docker build -t sv13-focused:api -f backend/Dockerfile .
(Get-Content backend/Dockerfile.asr-bench) -replace '^FROM .*','FROM sv13-focused:api' | docker build -t sv13-focused:asr -f - .
docker @dc up -d --no-build --pull never --wait
docker @dc ps -a
Push-Location backend
python -m scripts.phase13_runtime streams
python -m scripts.phase13_runtime privacy
python -m scripts.phase13_runtime parallel
Pop-Location
Get-Content backend/scripts/phase13_queue_probe.py -Raw | docker @dc exec -T asr python -
Push-Location backend
python -m scripts.phase13_runtime crash
python -m scripts.phase13_runtime lease
Pop-Location
$timeout = Join-Path $env:TEMP "$env:SV13_PROJECT-timeout.yml"
@{services=@{api2=@{environment=@{ASR_TIMEOUT_S="1"}}}} | ConvertTo-Json -Depth 6 | Set-Content $timeout -Encoding ascii
docker @dc -f $timeout up -d --no-deps --no-build --wait api2
Push-Location backend
python -m scripts.phase13_runtime timeout
python -m scripts.phase13_runtime job
python -m scripts.phase13_runtime drain
python -m scripts.phase13_runtime cleanup
Pop-Location
docker @dc logs asr
```

Check each step before proceeding. The queue probe measures real overload. Use tests/test_phase17.py for controlled scheduler assertions. Interpret request order using sequence, provisional flag and timing logs. Development-only SV13_LOCAL_TIMINGS excludes private content. Keep it disabled outside isolated testing. If interrupted while API 1 is paused, unpause that project's api1. Verify the disposable project and volume names before running docker @dc down --volumes. Never use the fault probes with an owner stack.

Use fresh synthetic data only. Do not attach a developer or owner database, backup or private audio directory. All replicas must use the same writable PostgreSQL primary, session binding secret, API origin policy and protected storage mount. Never mix old and new workers. Stop old processes and migrate once before scaling. A pre-0019 installation requires fresh sign-in.

## Docker Linux

From repository root, PowerShell, with Docker Desktop Linux running and free loopback ports 18000 and 18001. Use a unique project name if a previous test volume exists. Retain the same environment values across restarts. No provider credentials are needed.

```powershell
$env:SV13_PASSWORD = [guid]::NewGuid().ToString("N")
$env:SV13_SECRET = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
docker compose -f docker-compose.phase13.yml build api1
docker compose -f docker-compose.phase13.yml up -d --wait
Invoke-RestMethod http://localhost:18000/readyz
Invoke-RestMethod http://localhost:18001/readyz
```

Alternate REST calls between these ports, issue a ticket on one then connect to the other. No sticky sessions. This is a test client distribution scheme. Do not expose the ports externally. The migration container uses the API image. The shared database and private volume have no public endpoint. Research inference is absent. Stop with docker compose -f docker-compose.phase13.yml down. Volumes persist.

Optional local ASR requires the pre-existing verified Phase 7 model directory. Build the API image first. Use only one ASR service. No weights are fetched. Confirm its health separately from database readiness.

```powershell
$env:SV13_PROVIDER = "local-whisper"
$env:SV13_MODEL = "/models/whisper-small-hindi-ct2"
docker compose -f docker-compose.phase13.yml --profile local-asr build asr
docker compose -f docker-compose.phase13.yml --profile local-asr up -d --wait
docker compose -f docker-compose.phase13.yml --profile local-asr ps
```

The Unix socket volume must be private to these services. No network for ASR. Stop with the same profile. Never scale the socket owner. Configuration limits are unmeasured. Stop accepting traffic before gracefully shutting down. Reconnect with a new ticket after disconnect. Unsaved audio is lost and must be recorded again. No implicit provider switch.

## Reproduce the native transport and fault probe

Separate from Compose, use a fresh loopback PostgreSQL cluster with an empty database named sv13_test and the existing backend test environment including websockets 17.4. Stop Compose first. Set DATABASE_URL to the disposable postgresql:// URL using literal 127.0.0.1 and that database. Run from backend with no API keys.

```powershell
python -m scripts.phase13_probe
python -m scripts.phase13_probe --jobs
```

Optional --outage on the first command disables connections and disconnects all clients of **sv13_test**. Use only a dedicated disposable cluster and role with database administration rights. It restores access in a finally block. If the harness itself crashes, reconnect to the maintenance database and restore ALLOW_CONNECTIONS true. The probe creates synthetic accounts, uses two actual API subprocesses, expires a synthetic job lease and kills its own second API during an open stream. It leaves synthetic rows behind. Dispose of the test cluster separately. Never point this at a shared environment.

For Chrome checks build frontend with NEXT_PUBLIC_API_URL=http://localhost:18000. Set CHROMIUM_PATH and PLAYWRIGHT_CORE_PATH for local Chrome and Playwright Core, keep that frontend environment variable set and run python -m scripts.phase13_probe --browser. The browser suite starts one API and a local Next production server. It exercises synthetic capture, confirmation, account isolation and offline behavior separately from the two-process probe.
