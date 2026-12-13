# Source publication review · 14 December 2026

**Local remediation only. Hold publication.** The source ZIP is a snapshot without Git history. An ordinary clone or tag on the current branch would retain older objects. Do not distribute the original overlay, old checkouts, Docker images, caches, personal paths, test logs or evaluation outputs.

## Exclusion inventory

The former `infrastructure/bench-clips/` tree contained `refs.jsonl` (a JSON array with paths and references) and the following 16 recordings. Each index denotes one English and one Hindi file.

|Index|English|Hindi|
|---|---|---|
|0|en/en_us_0.wav|hi/hi_in_0.wav|
|1|en/en_us_1.wav|hi/hi_in_1.wav|
|2|en/en_us_2.wav|hi/hi_in_2.wav|
|3|en/en_us_3.wav|hi/hi_in_3.wav|
|4|en/en_us_4.wav|hi/hi_in_4.wav|
|5|en/en_us_5.wav|hi/hi_in_5.wav|
|6|en/en_us_6.wav|hi/hi_in_6.wav|
|7|en/en_us_7.wav|hi/hi_in_7.wav|

[ADR 0028](../decisions/0028-public-source-boundary.md) records the license and scope. The three historical docs/bench_*.json files retain measurements without hypotheses. The [Phase 7 report](../phase7a-runtime-results.md) no longer quotes the result. [Checksums](../../../backend/scripts/private_clips.py) identify authorized inputs without embedding audio or references. Named Windows locations in the [audit](../repository-audit.md) and [remediation record](../audio-consent-remediation.md) are redacted.

## Dependency map

|Use|Files and handling|
|---|---|
|Public regression|No original pytest, Vitest or browser test directly read this archive. backend/test_audio_utils.py generates PCM silence. tests/test_private_clips.py uses that generator, a temporary manifest and test-only hashes for routing and tamper checks. stage_recovery.py uses generated audio. No synthetic measurement establishes recognition quality.|
|Container builds|backend/Dockerfile and Dockerfile.asr-bench no longer copy clips. Both Git and Docker ignore the old tree, references and WAVs. Rebuild previously cached images before use. Never publish historical images.|
|Original benchmarking|infrastructure/scripts/bench_asr.py now requires explicit inputs and providers and rejects the known private manifest. For this archive use only phase4_typical_baseline.py with the unchanged registry and private outputs. phase19.ps1 invokes that runner offline.|
|Probe scripts under backend/scripts|phase7_startup_probe.py, phase7_stream_bench.py, phase8_language_probe.py, phase13_runtime.py and phase17_warm.py read verified external fixtures. phase13_queue_probe.py uses one pinned Hindi WAV mounted read-only inside the isolated worker.|
|Indirect consumers|phase17.py and phase17_replica.py reuse the Phase 13 driver. stage.py and stage_checks.py use it for real WSS and recovery checks. Readiness and synthetic recovery do not need these clips. Keep real-input exercises private.|
|Historical documentation|CLARIS reports, baseline, evaluation methods, research plans and phase records describe earlier local trials. Their relative clip paths describe the private archive layout. Preserve the original denominators, reported errors and limitations.|

## Authorized private reproduction

Public installation and tests require no archive. For private evaluation only, use a trusted, quiescent, read-only external directory containing the original `infrastructure/bench-clips` layout. Set `SV_BENCH_ROOT` to its absolute parent above `infrastructure`. Never use a clone, cloud-synced folder or CI workspace. On the original workstation the verified local copy is under `%LOCALAPPDATA%\SecondVoice\private-evaluation\archive-017ada1`. Do not fetch missing inputs or copy them into source.

```powershell
$env:SV_BENCH_ROOT = (Resolve-Path -LiteralPath (Read-Host "Authorized archive root")).Path
$clips = (Resolve-Path -LiteralPath "$env:SV_BENCH_ROOT/infrastructure/bench-clips").Path
Push-Location backend
../.venv/Scripts/python.exe -c "from scripts.private_clips import archive, verified_clip; root,rows=archive(); print(len([verified_clip(root,row['file']) for row in rows]))"
Pop-Location
if ($LASTEXITCODE) { throw "Archive check failed" }
```

Expect 16. Keep these variables in this private shell only. For Linux probes mount just `$clips` read-only at `/private/infrastructure/bench-clips` with `SV_BENCH_ROOT=/private`, and the separately approved model read-only. Use network-disabled execution for offline probes. Never export the archive or raw results. Close the shell after use.

## Public Git history

The observed remote main at `5a66974` still contains the clips, manifest, historical hypotheses and both named paths. `017ada1` introduced the archive and benchmark JSON. `705d097` recorded the audit path and `6676d2f` added the remediation path. Local outgoing `fd341bf` included quoted recognition text. All are ancestors of the original local preview `1a03425`. The old tag remains local. This remediation changes the tip only.

Of the 62 commits reachable from observed remote main, 18 trees contain the recordings. Listed newest first, the first five also contain the audit path, and the first four contain both named paths.

`5a66974 0ce1ca1 07c2bfb 6676d2f 705d097 b64b7fa 0ff456d 452d1b9 24e1972 1526370 e51164d abe353b c0bf21e 3c6cd74 81b7236 1175268 19b7fe2 017ada1`

1. **Containment first.** With separate owner approval restrict repository access, preserve a controlled recovery copy and inventory branches, tags, pull requests, forks, caches and prior downloads. Restricting access alone cannot recall copies.
2. **Preferred public handoff.** With owner approval create an independently verified, history-free root from the sanitized snapshot in a clean repository. Verify all contents, attribution, author metadata, workflows and branch protections before publishing any ref. Use a fresh preview tag on that root. Existing exposure still requires separate cleanup.
3. **If retaining the existing repository**, separately authorize a coordinated history rewrite and replacement of affected refs. Freeze writes, strip all historical audio, manifest, text and identifiers, rescan every reachable object, coordinate fresh clones and handle stale forks and caches. Consult [GitHub's guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) about support eligibility and pull request references. A normal fast-forward would remove files from the current view but preserve history. No option guarantees deletion of third-party copies.

No changes to Gate B, Gate C or the controlled pilot decision. No publication, rewriting, visibility change, deletion of remote references or replacement of the local tag is part of this checkpoint.

## Artifact checks

The standalone archive contains 480 files. The 63-file overlay reconstructs the same contents from the filtered base described in [handoff instructions](README.md). The archive review checked file types, binary allowlist, common credential patterns, named paths, reference and hypothesis wording, unchanged benchmark metrics and relative links. These checks concern the exported files only. They do not cover remote caches, prior downloads or third-party copies.

The extracted source passed 40 focused backend tests in a previously installed CI environment, additional to the [clean export regression](regression.md). Portable probe imports, Python compilation and Phase 19 PowerShell parsing passed. The Phase 8 probe requires the Unix resource module, unavailable on native Windows. Linux inference, container builds and hosted CI were not rerun for this change.

## Pre-remediation reference index

Tracked documents and reports mentioning FLEURS, archive paths or the related probe commands at 1a03425. Descriptive and licensing references do not themselves read files.

- `README.md`
- `docs/bench_hindi.json`
- `docs/bench_meta.json`
- `docs/bench_small.json`
- `docs/build-log.md`
- `docs/claris-phase-10-evaluation.md`
- `docs/claris-phase-2-asr.md`
- `docs/claris-phase-3-claris.md`
- `docs/claris-phase-4-restoration.md`
- `docs/claris-phase-5-evidence.md`
- `docs/v3/ai-research-plan.md`
- `docs/v3/backup-disaster-recovery.md`
- `docs/v3/baseline-evaluation.md`
- `docs/v3/build-log.md`
- `docs/v3/dataset-licensing.md`
- `docs/v3/dataset-registry.md`
- `docs/v3/datasets.registry.json`
- `docs/v3/decisions/0006-phase3-private-dataset-evaluation.md`
- `docs/v3/decisions/0007-phase4-asr-provider-routing-and-evidence.md`
- `docs/v3/evaluation-methodology.md`
- `docs/v3/implementation-roadmap.md`
- `docs/v3/implementation-status.md`
- `docs/v3/local-staging.md`
- `docs/v3/master-prompt.md`
- `docs/v3/phase13-local.md`
- `docs/v3/phase17-runbook.md`
- `docs/v3/phase18-results.md`
- `docs/v3/phase19-datasets.md`
- `docs/v3/phase19-results.md`
- `docs/v3/phase19-runbook.md`
- `docs/v3/phase3-baseline-results.md`
- `docs/v3/phase4-baseline-results.md`
- `docs/v3/phase4-local-asr.md`
- `docs/v3/phase5-adaptation-methodology.md`
- `docs/v3/phase7a-local-docker.md`
- `docs/v3/phase7a-runtime-results.md`
- `docs/v3/phase8-results.md`
- `docs/v3/phases/phase-03-data.md`
- `docs/v3/phases/phase-04-asr.md`
- `docs/v3/phases/phase-07-streaming.md`
- `docs/v3/preview/regression.md`
- `docs/v3/preview/setup.md`
- `docs/v3/technical-debt.md`
