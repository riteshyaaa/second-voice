# Phase 17 benchmark and load runbook

**Private inputs · 2026-12-14.** For archived speech only, complete the [external archive preflight](preview/publication.md#authorized-private-reproduction) first. Keep `$clips` and `SV_BENCH_ROOT` in the same private shell. Never download or stage audio. Public tests need neither variable.

Use a trusted disposable Docker Desktop Linux project only. Require empty 18000/18001 ports, existing verified CT2 files, approved bench-clips, focused images and repository Python test environment. Never attach owner storage. Run from root in one PowerShell session. Keep secret variables private. No image pulls or model downloads.

## Provision and measure

```powershell
$env:SV13_PROJECT="sv13focus"+[guid]::NewGuid().ToString("N").Substring(0,8)
$env:SV13_PROVIDER="local-whisper"
$env:SV13_MODEL="/models/whisper-small-hindi-ct2"
$env:SV13_PASSWORD=[guid]::NewGuid().ToString("N")
$env:SV13_SECRET=[guid]::NewGuid().ToString("N")+[guid]::NewGuid().ToString("N")
$env:SV_OPS_KEY=[guid]::NewGuid().ToString("N")+[guid]::NewGuid().ToString("N")
$env:SV_ASR_PRELOAD="0"
$overlay=Join-Path $env:TEMP "$env:SV13_PROJECT.yml"
$services=@{}
foreach ($s in "api1","api2","migrate","asr") {
  $services[$s]=@{image="sv13-focused:api";volumes=@("./backend/app:/srv/app:ro")}
}
$services.asr.image="sv13-focused:asr"
$services.asr.volumes += "${clips}/hi/hi_in_0.wav:/private/hi_in_0.wav:ro"
$services.asr.environment=@{SV13_LOCAL_TIMINGS="1"}
@{services=$services}|ConvertTo-Json -Depth 6|Set-Content $overlay -Encoding ascii
$dc=@('compose','-p',$env:SV13_PROJECT,'-f','docker-compose.phase13.yml','-f',$overlay,'--profile','local-asr')
$py=(Resolve-Path .venv/Scripts/python.exe).Path
docker @dc up -d --no-build --pull never --wait
docker @dc ps -a
Push-Location backend
& $py -m scripts.phase13_runtime streams
& $py -m scripts.phase17 workflow 1
& $py -m scripts.phase16
Pop-Location
```

Record checkout and dirty files, host CPU, free memory, quota, worker boot, model revision, hashes and languages. For the historical pre-change behavior use a separate pre-17 source snapshot mounted on the services with today's client. Preload off alone retains coalescing. Preserve the first cold result. Record readiness separately. Repeat the pair and warm run with SV_ASR_PRELOAD=1 after recreating asr using docker @dc up -d --no-build --no-deps --pull never --wait asr. The main table compares both changes together.

From backend run one wave at a time with the same environment. Example commands follow.

```powershell
& $py -m scripts.phase17 http 1 --count 20
& $py -m scripts.phase17 coord 2 --count 10
& $py -m scripts.phase17 ingest 1
& $py -m scripts.phase17 batch 1
& $py -m scripts.phase17 workflow 1
& $py -m scripts.phase17 job 1
& $py -m scripts.phase17 mixed 4
```

Increment 1, 2, 4 as resources allow, 8 and 16 only on HTTP or coordination. Use ten repetitions for HTTP above one. Allow one minute for rate budgets between waves as necessary. No optimized Python mode. Account setup and cleanup outside timed waves except synthetic job lifecycle. Mixed assigns workflow, auth, readiness and batch to four lanes. Each operation records elapsed time including failed operations in separate rows and exception counts. Preserve stdout and nonzero exit status, include interrupted runs and inspect failures before increasing load. Stop on resource pressure, swapping, rising error rates, unstable health or unexpected storage changes. Do not count readiness, single-frame cancellation or mocked success as inference capacity.

In parallel use scripts.phase16 --watch with the same operator environment for queue depth, saturation, RSS, process CPU and histogram deltas. Use docker stats --no-stream, and locally filter worker logs to timing lines and native durations only. No raw log export. RTF is native seconds divided by decoded duration. Query the disposable DB before and after each sustained wave.

```powershell
docker @dc exec -T db psql -U sv -d sv13 -c "show shared_buffers" -c "show max_connections" -c "\d sv_coord" -c "explain analyze select count(*) from sv_coord where scope='auth'" -c "select numbackends,xact_commit,xact_rollback,blks_read,blks_hit,deadlocks from pg_stat_database where datname='sv13'"
```

Offline thread probe from root, only with the verified local pin and existing Phase 7 probe.

```powershell
foreach ($n in 3,2) {
Write-Output "OMP $n"
docker run --rm --cpus 3 --memory 4g --network none -e OMP_NUM_THREADS=$n -v "${PWD}/backend/app:/srv/app:ro" -v "${PWD}/backend/scripts:/srv/scripts:ro" -v "${PWD}/models/whisper-small-hindi-ct2:/models/pin:ro" -e SV_BENCH_ROOT=/private --mount "type=bind,source=$clips,target=/private/infrastructure/bench-clips,readonly" sv13-focused:asr python -m scripts.phase7_startup_probe /models/pin 2>&1 | Select-String '(_s"|reused|sha256|peak_rss|has_text|Error:)'
if($LASTEXITCODE){break}
}
```

## Fault checks and teardown

Run backend modules scripts.phase17_replica, then scripts.phase13_runtime with each of remote, privacy, lease, job, cleanup and crash in sequence. The replica probe kills API 1. The lease probe pauses it. The crash probe kills and restarts the worker. Use the warm queue probe from root before scripts.phase13_runtime drain, which stops the worker.

```powershell
Get-Content backend/scripts/phase13_queue_probe.py -Raw | docker @dc exec -T asr python -
```

For DB outage, register and revoke a synthetic session. Stop only the project db, record livez, readyz, auth/me with revoked headers and unauthenticated ops on both ports. Restart in finally, poll both readiness paths every 200 ms up to 40 s and recheck revocation, log back in and delete the fixture. Follow [the local operations runbook](observability-local.md) for incident handling. If interrupted unpause the isolated API. Verify labels, names and synthetic volumes via docker @dc ps -a and docker volume ls --filter label=com.docker.compose.project=$env:SV13_PROJECT before docker @dc down --volumes. Remove the temporary overlay.

## Regression

From backend with a dedicated test environment and disposable storage, run python -m coverage run --branch --source=app -m pytest -q -rs and python -m coverage json. Use covered_lines/num_statements and covered_branches/num_branches separately. On Linux run tests/test_phase14.py, tests/test_phase15.py::test_symlink_bundle and tests/test_remediation_utility.py::test_symlink_is_rejected_when_platform_allows_it with writable temporary test files and no owner mounts.

From frontend use npm test -- --maxWorkers=2, node node_modules/typescript/bin/tsc --noEmit --incremental false and npm run build with NEXT_PUBLIC_API_URL=http://localhost:18000. In a disposable copy of the source and manifests install @vitest/coverage-v8@4.1.12 with --no-save --ignore-scripts. Run Vitest with --coverage --coverage.include="lib/**/*.ts" --coverage.include="app/**/*.tsx" --coverage.include="components/**/*.tsx" --coverage.reporter=json-summary.

After Compose teardown use fresh temporary SQLite and STORAGE_DIR, random JWT_SECRET, CORS_ORIGINS=http://localhost:13000, empty model and external credentials, PHASE5A_BROWSER=1. Start uvicorn app.main:app on loopback 18000 and Next production on 13000. Set PLAYWRIGHT_CORE_PATH and CHROMIUM_PATH to existing local installs. Execute node tests/phaseN-browser.cjs for N of 0-gate-a, 8, 9, 10, 11. Stop both, discard only temporary data.

## Remaining scale verification

Separate infrastructure must support admission above four, a measured inference pool with routing and fault isolation, PostgreSQL headroom, external load generators, and approved device/network profiles. The current single private socket and cap cannot run this procedure unchanged. Size native slots from measured calls per utterance times service seconds times utterance arrival rate, plus measured queue and failover headroom. Revalidate memory, thread scaling, consent, isolation and output quality on that hardware. No extrapolated machine count is verified.

Use k6 or Locust with real paced frame ingestion and asynchronous event reads. Stagger and synchronize starts separately at 1/2/4/8/16/32/50, require 50 simultaneously active audio and ASR workflows with distinct accounts, include English, Hindi, pauses, short finals, interruptions, long speech, retries, background and database load. Maintain agreed sustained and recovery periods. Measure first microphone sample through first displayed provisional and end of speech through displayed final, plus server boundaries, failure denominator, cleanup and publication invariants. Compare p50/p95/p99 and resources with the original targets. Capture authenticated uptime separately over the actual pilot window.

## Focused hardening

Use a fresh private report directory and stop on command failures. Do not use an owner environment, optimized Python, shared DB, existing accounts or public ports. Require the existing Python environment with coverage.py 7.18.0, working loopback Docker and cached postgres:16-alpine. No ASR service is needed for the controlled tests.

From repository root in PowerShell, create the disposable frontend copy and coverage workspace. Use a current local Chrome executable and Playwright Core path in CHROMIUM_PATH and SV_REAL_PLAYWRIGHT. Use no owner tokens. Local dependencies are installed only into the disposable copy. Preserve the untouched source for Vitest.

```powershell
$w=Join-Path $env:TEMP ("sv17-"+[guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory $w
$env:SV17_REPORT=$w
$env:SV_FRONT=$w
$env:NEXT_PUBLIC_API_URL="http://localhost:18000"
$env:NEXT_TELEMETRY_DISABLED="1"
$env:PLAYWRIGHT_CORE_PATH=(Resolve-Path frontend/tests/phase17-browser-coverage.cjs).Path
$instrument=(Resolve-Path frontend/tests/phase17-instrument.cjs).Path
$py=(Resolve-Path .venv/Scripts/python.exe).Path
Push-Location frontend
Copy-Item app,components,lib,tests,public,*.mjs,*.ts,*.json -Destination $w -Recurse
npm test -- --maxWorkers=2
node node_modules/typescript/bin/tsc --noEmit --incremental false
npm run build
Pop-Location
Push-Location $w
New-Item .sv17-disposable -ItemType File
npm install --no-fund --no-audit --ignore-scripts --no-save @vitest/coverage-v8@4.1.12 istanbul-lib-instrument@6.0.3
node $instrument
npm run build
Pop-Location
Push-Location backend
& $py -m scripts.phase17_browser
Pop-Location
Push-Location frontend
$unit=New-Item -ItemType Directory "$w/unitSrc"
Copy-Item app,components,lib,tests,package.json,vitest.config.ts,tsconfig.json -Destination $unit -Recurse
Set-Location $unit
node ../node_modules/vitest/vitest.mjs run --maxWorkers=2 --coverage --coverage.include="lib/**/*.ts" --coverage.include="app/**/*.tsx" --coverage.include="components/**/*.tsx" --coverage.reporter=json-summary
Pop-Location
```

The instrumenter rewrites only the marked disposable copy. Use a clean copy for every run. Do not deploy it. The existing Gate A, 8, 9, 10 and 11 browser programs use temporary SQLite and synthetic capture. Page sampling can miss short navigations. Require all five exit codes and five distinct files before interpreting hits. See [coverage methodology](phase17-coverage.md). Store only reviewed aggregate results. Dispose of local logs and test copies after review.

Run the full suite and separate PostgreSQL test from backend. The pytest conftest replaces its test database, so do not run competing pytest processes. The PG driver creates an isolated loopback container with an ephemeral port, random secret, no host volumes, and stops only its own container. The driver tests distinct transactions within one process. Use existing multi-replica fault probes for distributed process evidence.

```powershell
Push-Location backend
& $py -m scripts.phase17_coverage
$env:COVERAGE_FILE="$w/pg-data"
& $py -m coverage run --branch --source=app -m scripts.phase17_postgres
& $py -m coverage json -o "$w/pg.json"
$env:COVERAGE_FILE="$w/merged-data"
& $py -m coverage combine --keep "$w/pg-data" "$w/.coverage.suite"
& $py -m coverage json -o "$w/combined.json"
& $py -m scripts.phase17_tables
Pop-Location
```

Optional short warm probe from root only on an idle host with the existing pinned model and approved English fixture. One warmup pair then three measured pairs. Output fields are trial, audio seconds, provider elapsed, native elapsed, process CPU seconds and peak RSS KiB. No queue or browser runs here. Retain failures and do not tune on noise.

```powershell
docker run --rm --pull=never --cpus 3 --memory 4g --network none -e OMP_NUM_THREADS=3 -v "${PWD}/backend/app:/srv/app:ro" -v "${PWD}/backend/scripts:/srv/scripts:ro" -v "${PWD}/models/whisper-small-hindi-ct2:/models/pin:ro" -e SV_BENCH_ROOT=/private --mount "type=bind,source=$clips,target=/private/infrastructure/bench-clips,readonly" sv13-focused:asr python -m scripts.phase17_warm
```

Follow the [capacity plan](phase17-capacity.md) for a proposed representative workload and required environment. The four-stream protection remains mandatory on this deployment.
