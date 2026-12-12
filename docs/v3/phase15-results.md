# Phase 15 lifecycle results | 2026-12-12

**15A offline checks verified within the tested scope. 15B blocked. Full Phase 15 in progress.** [Decision](decisions/0022-phase15-engineering.md) · [Runbook](phase15-runbook.md)

## Acceptance evidence

| Original criterion | Engineering result | Still required |
| --- | --- | --- |
| Identifiable and reproducible models | Pinned baseline v1 includes four file hashes, runtime profile and prior evidence. Phase 5B projection binds owner, version, base, config digest, dataset, attempt and bytes. Synthetic experiments replay deterministically. | Upstream training data, exact conversion recipe, trainable checkpoint validation and independently reproducible real training |
| Reports linked to versions | Paired validation and test reports include fixture records and output digests, environment, seed, partition fingerprint and scoring version. Existing private model evaluation is referenced by digest when present. | Authorized speaker data, independent evaluator, uncertainty, meaning review and calibrated thresholds |
| Unsafe promotion prevented | No production writer. Explicit denials even for claimed trusted metrics. Existing owner-scoped activation refuses. No new delivery path. | Trusted signer, independent evidence binding, explicit approval, revocation and operational rollout controls |
| Rollback tested | Offline retention and fallback to pinned baseline, incompatible target, corrupt and missing bytes exercised. Invalid baseline yields manual route in plan. | Live version switch, failure recovery, multi-replica rollback and restore |
| Speaker isolation | Disposable 5B accounts, withdrawal, cancelled jobs, interrupted output, invalid data, residual and cross-owner checks. Inventory never adopts or deletes orphan bytes. | Real private models, deletion and backup reconciliation, storage durability, independent security review and distributed race matrix |
| Optimizations measured | No new optimization claimed or applied. | Measure before ONNX or further quantization, including accuracy parity, load, latency, CPU/GPU, memory, throughput and cost per successful session |

## Implementation and checks

Final backend regression on Windows with disposable storage and suite SQLite, `python -m pytest -q -rs --disable-warnings --tb=short`, completed in 90.10 seconds with **310 passed, 2 skipped, 1 warning**. The skips were the lifecycle and remediation symlink tests. The runner also emitted the pytest-asyncio loop-scope deprecation notice. No live PostgreSQL replica regression was run in this phase.

* Backend files are app/research/lifecycle.py, app/research/phase15.py, app/services/adaptation.py and tests/test_phase15.py. No schema change. The existing Phase 5B SQLite upgrade/idempotence check ran. No PostgreSQL upgrade was needed. No browser, API, provider or confirmation changes.
* Phase 3, 4, 5B and migration selection passed 43 tests. The final focused run passed six lifecycle tests plus the Windows short-path test. Windows lacked permission for two symlink cases. A separate network-disabled Linux API container rejected a symlink pointing to otherwise matching bytes.
* Windows CLI replay, seed 7, produced equal experiment IDs `a5715b61685afd2bd7d26fd14daea58c1c0ddf98b3da6fe8eaa2c726c52e3926`. Both saved report checksums matched. Scoring took 23.69 and 23.60 ms wall, 31.25 ms process CPU each, 47,315 bytes peak traced Python allocations each. Timing is a small local observation with tracing overhead. Scripted ASR latency and meaning changes are synthetic. No clinical or acoustic interpretation.
* Windows and the existing network-disabled sv13-focused:asr Linux image with read-only mounts verified bundle digest `9b88cfca4a93508c308ea6ccee0ee230d88993d7c69fed99fd9dbd06c21f4ea3`. The Linux Python 3.12.16 synthetic run wrote to tmpfs and measured 51.88 ms wall, 51.52 ms CPU and 36,515 bytes traced peak. These checks did not load the model or attest the installed inference configuration. Prior distributed evidence remains [separate](phase13-results.md).
* The updated publisher uses exclusive staging and atomic no-replace hard links. The fault test raised after writing bytes. The failed job had no selectable version and the retained orphan was counted. Full power loss, failure across hosts, snapshot consistency and production volume support remain untested. Inventory is per owner and operator-only. It is not background cleanup.

## Boundaries

No new data, weights, services, training, partner access, deployment or live promotion. Phase 12B and 5C remain blocked. No new user controls or assistive-technology checks. Gates B and C remain unverified. Preserve all latency targets and the 50 concurrent sessions requirement. Phase 16 was not started. Its original 1, 7 and 13 dependencies remain, with 7 and 13 incomplete.
