# Phase 7A local Docker ASR verification

**Private inputs · 2026-12-14.** For archived speech only, complete the [external archive preflight](preview/publication.md#authorized-private-reproduction) first. Keep `$clips` and `SV_BENCH_ROOT` in the same private shell. Never download or stage audio. Public tests need neither variable.

**Scope:** local development and verification on the measured Windows host using Docker Desktop's Linux engine. The benchmark image is an isolated development artifact, **not** a production application container. It has no distributed admission, replay, cancellation, or hard native-inference isolation. Keep one backend worker and the existing four-connection cap. No model download is needed.

## Prerequisites and integrity

From the repository root in PowerShell, start Docker Desktop normally, then run:

```powershell
docker info --format '{{.ServerVersion}} {{.OSType}}'
$phase7ModelPath = (Resolve-Path 'models/whisper-small-hindi-ct2').Path
(Get-FileHash (Join-Path $phase7ModelPath 'model.bin') -Algorithm SHA256).Hash.ToLowerInvariant()
docker build -f backend/Dockerfile -t secondvoice-backend:latest .
docker build -f backend/Dockerfile.asr-bench -t secondvoice-asr-bench:phase7 .
```

Expected engine type is `linux`; the verified model hash is `3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb`. The image pins CTranslate2 4.9.2 and faster-whisper 1.2.1 on Python 3.12.16. Check the version and read-only mount inside the isolated image:

```powershell
docker run --rm --network none --memory 4g --cpus 4 --mount "type=bind,source=$phase7ModelPath,target=/models/whisper-small-hindi-ct2,readonly" secondvoice-asr-bench:phase7 python -c "import ctranslate2, faster_whisper; print(ctranslate2.__version__, faster_whisper.__version__)"
docker run --rm --network none --memory 4g --cpus 4 --mount "type=bind,source=$phase7ModelPath,target=/models/whisper-small-hindi-ct2,readonly" secondvoice-asr-bench:phase7 sha256sum /models/whisper-small-hindi-ct2/model.bin
```

## Offline actual inference

Run the existing paired benchmark, then the stage/lock probe. Both use archived typical-speech clips, no external network, one model instance per process, and the same read-only artifact. The stage probe is a separate process, so its warm model cannot warm the browser backend.

```powershell
docker run --rm -e SV_BENCH_ROOT=/private --mount "type=bind,source=$clips,target=/private/infrastructure/bench-clips,readonly" --network none --memory 4g --cpus 4 --mount "type=bind,source=$phase7ModelPath,target=/models/whisper-small-hindi-ct2,readonly" secondvoice-asr-bench:phase7 python -m scripts.phase7_stream_bench --model /models/whisper-small-hindi-ct2 --max-samples 2 --first-s 2 --interval-s 4 --window-s 8
docker run --rm -e SV_BENCH_ROOT=/private --mount "type=bind,source=$clips,target=/private/infrastructure/bench-clips,readonly" --network none --memory 4g --cpus 4 --mount "type=bind,source=$phase7ModelPath,target=/models/whisper-small-hindi-ct2,readonly" secondvoice-asr-bench:phase7 python -m scripts.phase7_startup_probe /models/whisper-small-hindi-ct2
```

Successful benchmark output has empty `incremental_failures`, null `final_error`, the expected model hash, and `model_reused_across_calls: true`. The stage probe reports import, preprocessing, model initialization, hash, first/warm provider calls and lock contention. Rebuild the image after modifying the probe source.

## Local communication application

Use an **ephemeral local** SQLite database and loopback port for an owner-assisted microphone check. Registration is local to this temporary container. No audio is stored unless the owner separately grants storage consent; do not grant it for this check. Do not enable the research inference profile or cloud credentials.

```powershell
$phase7SecretBytes = New-Object byte[] 32
[Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($phase7SecretBytes)
$phase7JwtSecret = [BitConverter]::ToString($phase7SecretBytes).Replace('-', '').ToLowerInvariant()
docker run -d --rm --name secondvoice-phase7a-local --memory 4g --cpus 4 -p 127.0.0.1:8000:8000 --mount "type=bind,source=$phase7ModelPath,target=/models/whisper-small-hindi-ct2,readonly" -e APP_ENV=development -e DATABASE_URL=sqlite:////tmp/secondvoice-phase7a.db -e JWT_SECRET=$phase7JwtSecret -e PRIMARY_ASR_PROVIDER=local-whisper -e LOCAL_ASR_MODEL=/models/whisper-small-hindi-ct2 -e LOCAL_ASR_DEVICE=cpu -e LOCAL_ASR_COMPUTE=int8 -e ASR_MAX_CONCURRENT=1 -e LOCAL_FALLBACK_ENABLED=false -e CORS_ORIGINS=http://localhost:3000 secondvoice-asr-bench:phase7
docker logs secondvoice-phase7a-local --tail 30
Invoke-RestMethod http://localhost:8000/readyz
Invoke-RestMethod http://localhost:8000/healthz
cd frontend
npm run dev
```

In a second PowerShell window opened at the repository root, use the readiness commands. `/readyz` proves database readiness. `/healthz` reports artifact/runtime availability and inference-success count; it does **not** load the model or prove that a cold inference will succeed. First recording can incur the measured cold load/hash cost. Keep the frontend at `http://localhost:3000`, backend at loopback port 8000, and microphone permission enabled for localhost. After the test, stop the frontend with Ctrl+C and run `docker stop secondvoice-phase7a-local`. The temporary database disappears with the container; no recording files should be created without storage consent.

## Owner-assisted physical microphone script

Only the owner with a real microphone and audible playback can complete this check. Use non-sensitive test sentences. In the communication page, record at least 20 repetitions if estimating p50/p95; retain individual failures and timeouts. Record hardware, browser, device sample rate, Docker limits, model hash, cold/warm condition, sentence, and timings in a private local note without audio or transcript logs.

1. Create/sign into a local account, create a communication session, decline audio storage and cloud processing, and open live recording. Time **Start click → first provisional text** and, if a helper can mark it, **speech onset → first provisional text**.
2. Say “Please bring the blue notebook.” Use Stop/Finalize manually. Time **Stop click → final transcript** and **final transcript → review ready**. Compare original transcript with what was spoken. Edit the proposed message if needed, explicitly confirm the exact text, and request speech. Observe audible output and exact text; a speech spy alone is insufficient for audible verification.
3. Repeat with quiet ordinary speech: “The lamp is beside the window.” Do not assume this simulates dysarthria.
4. Say “I would like some water,” pause silently for about 8–10 seconds, then say “when you have time.” Verify the recording stays open, context remains, and only manual completion ends it.
5. Start an utterance, interrupt it with Cancel while recognition is active, and time **Cancel click → idle/closed**. Confirm no stale text enters review and no speech occurs. Repeat after temporarily disconnecting the network; verify visible failure and a fresh-recording or batch/typing/board fallback.
6. Repeat ordinary and interrupted cases after the first model load. Report every failed or missing provisional/final event. Do not save audio, screenshots containing private text, or raw console transcripts.

The original first-partial `<1 s`, short-final `<3 s`, and 50-concurrent-session targets remain open until their specified live/load evidence exists. This script does not establish target-speaker effectiveness or accessibility compliance.
