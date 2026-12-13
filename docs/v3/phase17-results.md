# Phase 17 local results | 2026-12-13

**Latest follow-up.** [Bounded warm probe](#focused-hardening-follow-up--2026-12-13), [coverage](phase17-coverage.md), [reliability assessment](phase17-verification.md#hardening-assessment) and [50-session plan](phase17-capacity.md). The four-stream observation remains the local maximum. No measured improvement claimed in this pass.

**In progress.** [ADR 0024](decisions/0024-phase17-engineering.md) limits the work to independent engineering. [Runbook](phase17-runbook.md) and [fault and coverage report](phase17-verification.md). Measurements below use authorized typical speech, synthetic accounts and disposable storage. No clinical, target-speaker, pilot or production capacity conclusion.

## Baseline and optimization

Windows i5-1340P, 16 logical processors, 16,409,232 KiB visible RAM, 8,631,976 KiB initially free, 157.4 GiB free on C. Docker Desktop Linux reported 16 CPUs and 8,139,243,520 bytes RAM. Two loopback Uvicorn APIs at one CPU and 1 GiB each. Shared local storage and private UDS. One network-isolated worker, three CPUs, 4 GiB, OMP_NUM_THREADS=3, native concurrency one, four waiting, 5 s queue expiry, 2 s final priority advantage, 90 s ASR deadline. Phase 16 local timings on. PostgreSQL 16 Alpine in the same VM. Existing focused API 707391c335db and worker 45de562a73a1 with current app mounted read-only.

Whisper small Hindi CT2 CPU INT8, faster-whisper 1.2.1, CTranslate2 4.9.2. SHA-256 3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb. Local files only, beam five, temperature zero, word timestamps, VAD off. No change to audio normalization, prompts, recognition settings, evidence or confirmation.

Matched driver sends up to one second per frame on acknowledgement and waits for the first provisional after frame two. Times start at first frame and finalize respectively. English 10.56 s then Hindi 9.12 s, then one warm English workflow. One observation per cell, different host load/cache, no quality comparison. Cold means a fresh process, no OS cache flush. Optimized first request starts **after** preloading. Pairs include coalescing and preload together.

| Client seconds | Before | After |
|---|---:|---:|
| First English provisional |19.162|1.737|
| First English final |3.781|1.972|
| Hindi provisional |2.045|1.757|
| Hindi final |7.555|3.692|
| Warm English provisional |1.543|1.278|
| Warm English final |3.312|1.545|
| Warm workflow including ticket, review and exact speech authorization |5.673|3.558|
| Warm ack p50/p95/p99 ms, 11 samples |27.68/46.96/46.96|25.25/36.32/36.32|

Before, initial worker service 19.043 s included 9.820 s initialization, a second artifact read and 1.528 s native. After, model initialization took 9.242 s during startup. Worker opened at 26.804 s and Compose recreation through healthy took 32.246 s. Loaded remains distinct from inference verified. Initial worker service became 1.562 s with 1.540 s native. Peak process RSS 1,045,548 vs 1,042,628 KiB. Sequential queue waits 0-2 ms. Preload moves cost to readiness. A later single English verification with concurrent host activity and the disconnect fix took 2.221/3.322 s, 6.652 s whole workflow. Gains vary and the targets remain open.

| Pair native seconds | Before | After |
|---|---:|---:|
| English first / follow-up / full |1.528 / 1.640 / 1.865|1.540 / superseded / 1.498|
| Hindi first / follow-up / full |1.948 / 3.411 / 3.699|1.575 / superseded / 3.230|
| English final native RTF |0.177|0.142|
| Hindi final native RTF |0.406|0.354|

Six calls became four. Total process CPU from the six vs four timed requests was 45.627 vs 23.640 CPU seconds, excluding preload in the second case. Full decode speed varies, so credit the avoided windows and shifted initialization only. Continuous paced input may still start every window. Incremental windows remain overlapping batch inference. No decoder state reuse or provisional substitution for final evidence.

Separate offline startup probe on the same English clip and quota, three then two OMP threads. Both reused the same instance within each process and produced text. Three vs two threads in seconds gave preprocessing 0.00581/0.00584, initialization 10.607/6.403, hashing 8.966/5.518, warm two-second decode 1.270/2.195, eight-second window 1.458/2.886 and full decode 1.566/2.575. Both timing reports printed, but the filtered PowerShell pipeline ended nonzero without a captured cause. Treat these as exploratory observations. Startup varies with cache. Keep three. No evidence for removing preprocessing or integrity reads.

## Supported capacity evidence

Nearest-rank milliseconds, separate waves. Throughput counts successful operations per wall second. All attempts completed in these waves, without retries. Small samples make tail percentiles descriptive. The six-request overload wave is reported separately including failures.

| Workload | Lanes | Attempts | p50 / p95 / p99 ms | Success/s |
|---|---:|---:|---|---:|
| Ready HTTP before |1|20|6.49 / 9.34 / 15.63|135.11|
| Ready HTTP |2|20|7.02 / 14.12 / 15.86|241.82|
| Ready HTTP |4|40|4.66 / 10.53 / 12.23|686.31|
| Ready HTTP |8|80|7.99 / 17.70 / 24.79|778.08|
| Ready HTTP |16|160|28.68 / 72.12 / 87.90|378.43|
| Authenticated me before |2|20|10.39 / 15.01 / 21.66|169.88|
| Ingest and cancel |1 / 2 / 4|1 / 2 / 4|four lanes 425.90 / 433.45 / 433.45|2.21 / 4.38 / 9.16|
| English file ASR |1|1|1730 / 1730 / 1730|0.577|
| English file ASR |2|2|1641 / 3656 / 3656|0.547|
| English file ASR |4|4|4246 / 8099 / 8099|0.493|
| Real English workflow |1|1|3558 / 3558 / 3558|0.281|
| Real English workflow |2|2|5297 / 6864 / 6864|0.291|
| Real English workflow |4|4|10748 / 14209 / 14209|0.281|
| Synthetic job cancellation |1|1|3023 / 3023 / 3023|0.331|

At two workflows, 22 acks 28.95/53.33/60.46, first partial 1496/3075/3075, final 2988/2994/2994. Worker queue 0, 1414, 1158 and 1263 ms. At four workflows, 44 acks 27.66/49.97/63.05, first partial 3002/6561/6561, final 6895/7055/7055. Mixed four lanes, four successes at 0.716/s, readiness 5 ms, auth 43 ms, file 1985 ms, workflow 5580 ms with provisional 2917 and final 1769 ms. Ingest-only used one frame then cancellation, no inference.

**Four active workflows completed in one wave. No concurrency level met all acceptance conditions.** The shared cap prevents 50. One native slot serializes inference. Two seconds of capture precede first dispatch even before native latency. HTTP throughput also fell at 16. No sustained capacity, network, real microphone or physical playback result. Some later load and fault windows overlapped host tests. One Docker sample showed worker 106% CPU and 691.6 MiB, APIs 89.91/93.13 MiB and DB 75.85 MiB. Native CPU seconds near three times elapsed indicate CPU pressure. No continuous per-wave utilization trace.

## PostgreSQL

100 connections, shared_buffers 128 MB. Separate application and coordination pools per API, each 6+2 with pre-ping, 2 s checkout, 3 s connect, 1.5 s lock and 10 s statement limits. Scope advisory locks serialize admission and expiry cleanup. Primary key (scope, token), index (scope, expires). EXPLAIN ANALYZE on auth scope count scanned 58 rows, matched 3, execution 0.046 ms, planning 0.359 ms. Mid-run pg_stat_database snapshot 16 connections, 3888 commits, 823 rollbacks including read transaction cleanup, 440 blocks read, 100212 hits and zero deadlocks. No production query distribution inferred. No index or schema change justified. Per-frame authorization and another check before sending protect revocation. Profile synchronous round trips, final transaction duration and scope-lock wait under representative cardinality before consolidating them.
## Focused hardening follow-up | 2026-12-13

[Per-module coverage](phase17-coverage.md), [verification matrix](phase17-verification.md#hardening-assessment), [capacity sizing](phase17-capacity.md), [reproduction](phase17-runbook.md#focused-hardening) and [owner review proposal](decisions/0025-phase18-local-entry-proposal.md). Earlier measurements above remain historical. No broad load rerun or new capacity claim.

### Bounded warm provider check

One fresh network-disabled focused ASR container. Same i5-1340P, Docker 16 logical CPUs / 8,139,235,328 bytes, 3 CPU quota, 4 GiB, three OMP threads, one reused pinned CPU INT8 model and unchanged decode parameters. Existing English 10.56 s recording, first two seconds then full PCM. One warmup pair (native 5.034 and 5.308 s) followed by three timed pairs. Model initialization event 24.404 s. All eight calls returned nonempty real output. No quality or participant inference. No HTTP, WebSocket, queue, scoring, physical microphone or playback time. No timing failures omitted.

| Pair | 2 s provider / native s | 10.56 s provider / native s | Window / full CPU seconds |
|---|---:|---:|---:|
|1|4.483 / 4.470|5.264 / 5.251|13.440 / 15.778|
|2|4.654 / 4.642|5.065 / 5.008|13.936 / 15.091|
|3|4.507 / 4.495|5.228 / 5.058|13.511 / 15.298|

Medians 4.495 s native window (RTF 2.248) and 5.058 s native full (RTF 0.479). Peak RSS 1,062,124 KiB. Native work accounted for 96.7% or more of provider wall time, using about three CPU seconds per elapsed second. Provider wall includes WAV packaging, normalization, conversion and output processing. The residual is 12-170 ms. The previous offline three-thread warm window and full calls were 1.270 and 1.566 s under a different call order, cache and host state. The slowdown is real in this sample. Its cause is unresolved. Differences in power, clocks, thermal and virtualization conditions were not instrumented. Do not attribute the change to a code regression or claim earlier timings as stable throughput.

No ASR runtime optimization in this pass. Even zero queueing and free preprocessing cannot meet the target in this sample. Live capture needs two seconds before dispatch. Reducing evidence, changing beam settings or skipping the final pass would require separate accuracy and safety validation. Next experiment should capture effective CPU frequency and throttling alongside process CPU, native duration, queue and paced end-to-end measurements on dedicated hardware.
