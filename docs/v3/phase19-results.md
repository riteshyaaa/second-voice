# Phase 19A results | 2026-12-13

**Engineering preparation completed in scope. 19B NO-GO. Full Phase 19 incomplete.** No target speakers, participant observations, real intention labels, clinical results or accessibility conformance evidence. Gates B and C unverified. [ADR 0026](decisions/0026-phase19-preparation-proposal.md) · [Execution blockers and estimated costs](phase19b-checklist.md).

## Evidence and reproduction

[Runbook](phase19-runbook.md). Added backend/app/research/phase19.py, backend/tests/test_phase19.py and backend/scripts/phase19.ps1. No service, database, model, grant, registry, frontend or speech authorization change.

- Focused backend 64 passed, one skip. Full backend 380 passed, two skips (Windows symlink privileges in Phase 15 and remediation), one Starlette deprecation warning, 187.96 s. No frontend or physical device rerun. Existing workspace included uncommitted prior-phase files.
- Synthetic only. Twelve new cases exercise repeatable private reports, speaker and recording overlap, duplicate IDs, missing grants, withdrawal refusal before tracking, missing probabilities, paired failure exclusion, abstentions, edit totals, Brier arithmetic, suppression and three-stage disagreement. Phase 15 validation had one simulated failure in two attempts, leaving one common scored pair. Test had one abstention in two. Each split has just one synthetic speaker. Both summaries suppressed. Example Phase 15 scoring 0.0767 s wall, 0.0781 s CPU, 45,264 traced Python peak bytes. No durable participant store, automatic post-export recall, real calibration, powered analysis or human annotation tested.
- Actual local Linux CPU INT8 inference, existing image and model pinned in script. Google FLEURS archived subset SHA-256 e229505efa752e7d964973f04af8b5c918ac43f0c7433561f1c7864e51d6304a, one typical Hindi and one typical English clip, unknown speakers and upstream revision. Each arm in each run returned 2/2 successes, 8 normalized word errors / 43 words (18.60%). Repeated aggregate agreement only. Eight calls on two clips. Private rows stayed in ephemeral storage. Added host input hash checks after both runs and verified preflight separately with Docker stubbed.

|Run|Model load s|Mean original ASR s / mean RTF|Mean normalized ASR s / mean RTF|Process high-water KiB|
|---|---:|---:|---:|---:|
|1|17.078|23.244 / 2.270|7.418 / 0.776|1,042,712|
|2|16.332|23.741 / 2.319|6.232 / 0.665|1,401,556|

Process peak is cumulative Linux ru_maxrss. Fixed order, initialization in original path, variable host load and tiny repeated sample preclude speed, quality or equivalence conclusions. No streaming SLA measurement.

## Reuse and open empirical work

|Evidence reused|Still unverified|
|---|---|
|[3](phase3-baseline-results.md) registry, manifest, split and scoring, [4](phase4-baseline-results.md) local paired runner|Licensed disjoint targets, audio region labels, provider comparison, routing and calibration|
|[5A](phase5a-results.md) approved context and [5B](phase5b-results.md) synthetic lifecycle|Session-held-out benefit, real 5C training and safe eligibility, separately blocked|
|[6](phase6-semantic-evaluation.md) discrepancy tests, [7](phase7a-runtime-results.md) streaming probes, [8](phase8-results.md) language modes|Real intent, noise, pauses, stable finals, physical latency, Hindi and Hinglish mixed-script quality|
|[9](phase9-results.md) confirmed speech, [10](phase10-results.md) browser checks|Audible pronunciation, interruption, specialist WCAG and physical AT assessment|
|[11](phase11-results.md) initialized public writing, [12A](phase12a-results.md) boards|Offline private availability, real access, communication speed, control, fatigue and preference|
|[13](phase13-results.md) coordination, [14](phase14-results.md) local controls, [15](phase15-results.md) lineage|Distributed fault behavior, independent security, real consent and deletion, model effectiveness|
|[16](phase16-results.md) bounded telemetry, [17](phase17-results.md) load, [18](phase18-results.md) staging|Operational alerting and recovery, four-stream local maximum, latency misses, 50 active streams and pilot uptime open. Last staging report still has 11 high advisory IDs and 37 critical module coverage shortfalls.|

## Review package

[Acquisition queue](phase19-datasets.md) · [Evaluation protocol](phase19-protocol.md) · [Statistical plan](phase19-statistics.md) · [Meaning guide](phase19-meaning.md) · [Manual assessment](phase19-accessibility.md) · [Participant draft](phase19-participant-draft.md) · [Governance](phase19-governance.md). All are internal proposals for independent review. No agreements, outreach, new collection, model download, training, promotion, provisioning or deployment.
