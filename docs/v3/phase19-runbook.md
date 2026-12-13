# Internal engineering runbook | 19A

**Private inputs · 2026-12-14.** For archived speech only, complete the [external archive preflight](preview/publication.md#authorized-private-reproduction) first. Keep `$clips` and `SV_BENCH_ROOT` in the same private shell. Never download or stage audio. Public tests need neither variable.

From repository root, existing trusted checkout and .venv. Keep test runs sequential because conftest recreates the disposable suite DB. Never pass participant records. No service, credentials, new packages or model downloads.

~~~powershell
Set-Location backend
../.venv/Scripts/python.exe -m app.research.phase19
../.venv/Scripts/python.exe -m pytest -q tests/test_phase19.py tests/test_phase3_research.py tests/test_phase4_asr.py tests/test_phase15.py tests/test_phase6_semantic.py tests/test_phase8_evaluation.py
../.venv/Scripts/python.exe -m pytest -q -rs
Set-Location ..
# Optional, only after the private preflight and model verification
./backend/scripts/phase19.ps1
~~~

The first command uses Phase 15 fixture seed 19 and experiment v1. Inspect the private in-memory report through tests only. Compare analysis hash on identical source bytes, experiment hash on identical runtime and deterministic report across repetitions. Timings, allocation and timestamps vary. Both split summaries must be suppressed. Synthetic validation injects failure and final test injects abstention. No real user grants or annotation records. Delete by ending process.

Linux probe requires the exact local sv18-asr:h26 image digest in the script, Docker Desktop Linux, approved unchanged Google FLEURS archive and existing [Phase 4 model](phase4-local-asr.md). Check archive against protected baseline before running. Confirm model.bin SHA-256 3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb. Never substitute downloads. Uses CPU INT8, 3 CPU quota, 4 GiB, OMP 3, network disabled and read-only mounts. Phase 4 selects first Hindi then English, validates manifest through Phase 3, beam 5, temperature zero, timestamps on, VAD off, 90 s timeout. Two provider initializations in one process, original then unchanged-gain 16 kHz mono. Compare [fixture digest and counts](phase19-results.md) manually. Any failure or mismatch invalidates the run. Investigate locally without exporting private JSON. Verify auto-removal after exit. No trained artifact, public report or retained sample output.
