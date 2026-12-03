# Baseline evaluation (Phase 0)

Date: 2026-12-03. This report separates **checks run now** from **archived inference measurements**. No new microphone, Meta, Google TTS or CLARIS inference was executed. All speech clips in the archived ASR benchmark are typical FLEURS speech, not dysarthric speech. They establish an engineering comparison only.

## Checks executed now

| Command and location | Result | Scope |
|---|---|---|
| `..\.venv\Scripts\python.exe -m pytest tests -q -p no:warnings` from `backend/` | 133 passed, 33.22 s | Offline/mock and API regression, including confirmation gate; not current live provider validation |
| `npm test` from `frontend/` | 7 files, 32 tests passed | Vitest component/helper assertions |
| `npx tsc --noEmit` from `frontend/` | Exit 0 | TypeScript check |
| `npm run build` from `frontend/` | Exit 0, 13 Next.js routes generated | Production compilation/build, no browser usability proof |
| `docker compose ps` from repository root | Failed: Docker Desktop Linux engine pipe absent | No fresh containers, migrations, sidecar or API health claim |
| `docker compose config --quiet` from `backend/` | Exit 0 | Compose syntax/interpolation valid; daemon still unavailable |
| `..\.venv\Scripts\python.exe -m alembic heads` from `backend/` | `f140e919def2 (head)` | Migration chain metadata loads; no database migration was run |
| Disposable local Uvicorn on `127.0.0.1:18000`, then `GET /healthz` and `/openapi.json` | API started and stopped cleanly; health 200 with `asr_provider=dev-fallback`, `asr_live=false`, `tts_provider=webspeech-fallback`; OpenAPI 56 paths / 64 operations | Fresh SQLite audit database was deleted afterward; no real ASR or audio workflow claimed |
| `..\.venv\Scripts\python.exe -m pip check` from `backend/` | Failed: installed `datasets 5.1.0` expects `huggingface-hub>=1.31,<3`, installed `0.36.2`; `sse-starlette 3.6.0` expects `starlette>=0.49.1`, installed `0.41.3` | Existing local venv has extra packages; does not prove pinned project install is broken |
| `npm audit --omit=dev --json` from `frontend/` | 2 vulnerable package entries: `next` critical, `postcss` high; zero other severities | Registry advisory report for lockfile; exploit applicability and safe upgrade path need triage |

## Focused verification after Phase 0 safety correction

On 2026-12-03, `..\.venv\Scripts\python.exe -m pytest tests/test_confirmation_gate.py -q` from `backend/` passed **2/2** tests, including an inserted approved message with no confirmation event returning `409 UNCONFIRMED`. `npx vitest run tests/cards.test.ts tests/speech.test.ts` from `frontend/` passed **17/17** tests across 2 files, including server-confirmed text selection and missing-text refusal. `npx tsc --noEmit` exited 0. These are focused post-change checks; the 133/32 and Next build results above preceded this correction and are not claimed as a post-change full regression. Browser microphone and real speech playback were not exercised.

## Archived typical-speech ASR benchmark
Inputs: `infrastructure/bench-clips/{hi,en}/`, references in `infrastructure/bench-clips/refs.jsonl`, result rows in `docs/bench_meta.json`, `docs/bench_small.json`, `docs/bench_hindi.json`. These files are historical results, not a fresh provider run. Means below are **unweighted means of each row's recorded WER/CER and latency**, 8 clips per language/provider. The `bench_small` first Hindi latency includes model cold start, so its mean is not steady-state throughput.

| Archived engine | Hindi mean WER / CER / latency | English mean WER / CER / latency |
|---|---|---|
| Meta ASR | 0.1508 / 0.0986 / 4.59 s | 0.1003 / 0.0944 / 3.90 s |
| Local faster-whisper small | 0.6004 / 0.2159 / 23.85 s | 0.0730 / 0.0707 / 6.56 s |
| Local Hindi CT2 | 0.3323 / 0.1207 / 24.86 s | 0.0730 / 0.0776 / 21.71 s |

Reproduce this table from committed result rows in PowerShell:

```powershell
foreach ($file in 'docs/bench_meta.json','docs/bench_small.json','docs/bench_hindi.json') {
  $data = Get-Content $file -Raw -Encoding UTF8 | ConvertFrom-Json
  $data.rows | Group-Object language | ForEach-Object {
    [pscustomobject]@{file=$file; language=$_.Name; clips=$_.Count;
      mean_wer=($_.Group | Measure-Object wer -Average).Average;
      mean_cer=($_.Group | Measure-Object cer -Average).Average;
      mean_latency_s=($_.Group | Measure-Object latency_s -Average).Average}
  }
}
```

The historical [validation report](../validation-report.md) records real 2026-10-31 Meta calls and failure examples; [CLARIS evaluation](../claris-phase-10-evaluation.md) records 2026-11-04 engineering timing. Neither substitutes for current atypical-speaker evaluation. No speaker-level dysarthric performance, streaming latency, 50-session capacity, accessibility conformance, pilot availability, or model-adaptation gain has been measured.

## Next reproducible baseline step

When Docker and authorized provider access are available, run a dated real workflow and migration/restore probe without changing archived result files. Record clips/license, model version, hardware, cold/warm state, command, raw outputs, WER/CER/S/D/I, latency percentiles and failures. Keep target-user data private and speaker-disjoint. Do not change routing based on these typical-speech means alone.
