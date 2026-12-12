# Model lifecycle runbook | 15A | 2026-12-12

Use the existing backend environment, current source snapshot and a private local directory outside the checkout. No downloads, provider calls or training are required. Do not use a production database for tests. The repository includes locally supplied Phase 5B test helpers. Preserve them when reproducing this workspace.

## Reproduce synthetic controls

From the repository root in PowerShell, with a dedicated test environment and no provider credentials

```powershell
Set-Location backend
$python = "..\.venv\Scripts\python.exe"
$reports = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$env:APP_ENV = "test"
$env:STORAGE_DIR = Join-Path $reports.FullName "disposable"
& $python -m pytest -q -rs tests/test_phase15.py tests/test_phase5b.py tests/test_phase5b_migration.py
& $python -m app.research.phase15 simulate --seed 7 --output $reports.FullName
& $python -m app.research.phase15 simulate --seed 7 --output $reports.FullName
Get-ChildItem $reports.FullName -Filter "*.json" | ForEach-Object {
    if ($_.BaseName -ne (Get-FileHash $_.FullName -Algorithm SHA256).Hash) { throw "Report integrity failure" }
    (Get-Content $_.FullName -Raw -Encoding utf8 | ConvertFrom-Json).experiment_sha256
}
```

Require zero command exit codes and equal experiment IDs within the same source and environment. Each run includes UTC creation time, measured scoring resources and its own file digest. Record the exact checkout and local changes with the dependency lock. File digests are integrity checks only. Retain these synthetic reports under local operator policy. Never load arbitrary reports as trusted evidence.

Review report.results.validation before test. Check failed and abstained counts before interpreting error rates. Missing denominators are null. Positive candidate deltas and missing rates are review signals. Scenario languages, speaker IDs, recording hashes, meaning labels and latencies are scripted. No fixture is a human observation. The test split cannot select a model. Phase 5B configuration, hyperparameters and training lineage stay in the private job rows. The scoring fixture has no training hyperparameters.

## Verify the baseline and rehearse fallback

From backend, with the existing read-only local bundle

```powershell
& $python -m app.research.phase15 baseline ../models/whisper-small-hindi-ct2
if ($LASTEXITCODE -ne 0) { throw "Baseline unavailable" }
```

Compare the reported target with the independently inspected Linux worker image and [verified profile](phase13-results.md). The CLI assumes that target and checks bytes only. Confirm the read-only mount and exact four files. The check streams hashes and can take time. Run offline, outside the inference loop. No ASR routing changes are made.

For recovery, use the tested rollback_plan interface with the requested record, trusted bundle root and inspected target string. A valid pin selects the baseline. On incompatibility or integrity failure keep the candidate unavailable, preserve evidence and use manual communication with explicit confirmation. Investigate the discrepancy under restricted access. Recheck a separately authorized known-good copy and repeat the Phase 13 health and fixture checks before restoring service. Never edit pins to bypass rejection. No live rollback or approval command exists.

## Reconcile private storage

Use a separate maintenance shell with authorized database and private volume configuration matching the same environment. Quiesce writers, lease dispatch and deletion first. Use an existing read-only database role and mounted private storage. Do not use the disposable settings above. The adaptation root must already exist for read-only operation. Prefer a restricted snapshot when inspecting suspected tampering. Never place private files in a checkout or experiment output folder.

From backend, run `python -m app.research.phase15 inventory OWNER_ID` with one authorized positive numeric owner ID. It reads retained evidence to verify dataset checksums, so require permission to inspect that account. Only counts are emitted. A nonzero exit or exception requires review. The cap is 512 entries per directory and 512 rows per registry table per owner. A clean count alone cannot prove erasure.

* For missing or invalid entries, deny use. Check the owner, job attempt and status, dataset revision, consent and artifact hash. Do not import unregistered bytes.
* For partial, work or orphan entries, compare with committed references and leases on all replicas. A failed commit acknowledgement may still represent a successful commit. Do not retry by overwriting the key.
* For unsafe paths, account or revocation residuals, restrict access and escalate. Reapply deletion and withdrawal decisions before any restore. Follow the [existing authorized retry procedure](phase13-state.md) only under the applicable deletion request. Never delete or move a file on inventory output alone.
* Recheck after authorized remediation. Keep restricted audit records without transcript, recording or model contents. On unsupported hard-link storage stop publication and review storage compatibility. Do not substitute a clobbering rename.

Real promotion stays disabled. Require validated rights, current separate permissions, verified lineage and runtime parity, independently produced held-out evidence, safety and operational review, explicit accountable approval and owner opt-in where applicable. Never convert an engineering policy result into serving authority.
