# Local staging runbook

**Private inputs · 2026-12-14.** For archived speech only, complete the [external archive preflight](preview/publication.md#authorized-private-reproduction) first. Keep `$clips` and `SV_BENCH_ROOT` in the same private shell. Never download or stage audio. Public tests need neither variable.

For synthetic accounts only. Use a trusted local Linux Docker daemon with Compose supporting !reset (tested 5.6.1), amd64, OpenSSL on PATH, Python 3.12 or 3.13 with backend/requirements-ci.txt. Keep a private temporary directory. Check that ports 18443 and 18080 and subnet 172.29.218.0/24 are free. Run one project at a time. Plan for 8 GiB Docker RAM minimum for a short smoke, preferably 12 GiB, 6 logical CPUs and 12 GiB free disk for builds and scans. Limits can exceed available memory during concurrent work. Stop on pressure. No owner credentials, model download or database URL needed.

From root in PowerShell with a new tag, build sequentially. Pull only reviewed base and service images. The worker bind requires exactly the four existing Phase 15 verified files. Do not run with a missing model directory. Use a clean reviewed tree. The lifecycle suite has its own synthetic fixtures. No pre-existing untracked Phase 5 files are required.

```powershell
$tag = "h26"
# Absolute directory outside the checkout is also supported.
$env:SV18_MODEL_DIR = (Resolve-Path models/whisper-small-hindi-ct2).Path
docker build --no-cache --target postgres -t sv18-postgres:pg16-18a1 infrastructure/stage
if ($LASTEXITCODE) { throw "DB build failed" }
docker build --no-cache --target nginx -t sv18-nginx:edge-18a1 infrastructure/stage
if ($LASTEXITCODE) { throw "Proxy build failed" }
foreach ($s in "api","asr") {
  docker build --no-cache -f backend/Dockerfile.stage --build-arg SERVICE=$s -t sv18-${s}:$tag .
  if ($LASTEXITCODE) { throw "Build failed" }
}
docker build --no-cache -t sv18-web:$tag --build-arg NEXT_PUBLIC_API_URL=https://127.0.0.1:18443 frontend
if ($LASTEXITCODE) { throw "Build failed" }
Push-Location backend
../.venv/Scripts/python -m scripts.stage $tag --exercise
Pop-Location
```

Omit --exercise for readiness only. Add --hold for a temporary manual session. Use curl.exe --cacert with the printed certificate path and https://127.0.0.1:18443/readyz. Never trust this certificate globally. The one-day self-signed IP certificate proves only client-verified loopback TLS. No public certificate, renewal, domain or external ingress was tested.

The runner ignores the repository .env, generates independent secrets, mounts no owner audio, creates a random project, waits for the migration and service health, and tests HTTPS, redirect, offline routes, auth rejection and operator access. The DB, private mount and socket are project volumes. ASR has no network. The proxy routes API and WS with bounded buffers, 16 MiB request ceiling and 120 s read timeout. Access logging is off. The staging-only X-Stage-Node header identifies replicas for tests. Remove it before external use. No new monitoring stack is required. Phase 16 /ops is protected by a generated bearer key. Never export raw environment, inspect output, logs or Compose expansion.

Enter at the prompt or allow normal exit. The runner tears down only its project and volumes, including on ordinary exceptions. For a hard interruption, recover the printed sv18 project ID, verify exact Compose project labels on each container, volume and network. Stop the proxy first, then replicas, worker, web and DB. Remove only those verified disposable resources. Never use global prune, the default development project or any historical restore script.

## Hardened runtime

Use a private local socket. Run the documented build from the repository root. The default model path is unchanged. For disposable clones set SV18_MODEL_DIR to the absolute existing authorized directory instead of resolving a path in the clone. Docker cannot create a missing bind. No model enters the build. UID 70 must own new PostgreSQL data. Existing volumes are unsupported in this drill. Do not change permissions on owner directories.

Keep the daemon idle during cold start. Model checks and loading can traverse several GiB over the Windows bind. Cold worker health has a 180 s startup allowance, initial Compose wait is bounded at 250 s and the subprocess at 300 s. A failed check never allows traffic. These operational limits do not alter the latency or availability targets. Check the real readiness result and record the time. Do not infer performance from a successful start. Use only the corresponding reviewed postgres and nginx tags for staging and quarantine. Rebuild and rescan for every environment.
