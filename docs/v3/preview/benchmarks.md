# Benchmark ledger

The archived input set and original outputs are excluded from this snapshot. [Private reproduction requirements](publication.md) apply. Synthetic test inputs cannot reproduce these figures.

All values are observations on local equipment. No target-user or availability estimate. Timings in seconds unless marked. Keep archive revisions and trial boundaries with each result.

[Phase 17](../phase17-results.md) used a Windows i5-1340P with 16 logical CPUs and about 16 GiB RAM. Docker Desktop Linux saw 16 CPUs and 8.14 GB. Two Uvicorn replicas at 1 CPU and 1 GiB each, PostgreSQL 16, one offline worker at 3 CPUs and 4 GiB, three OMP threads. Whisper small Hindi CT2 CPU INT8, faster-whisper 1.2.1, CTranslate2 4.9.2, beam 5, temperature 0, word timing on, VAD off. model.bin SHA-256 `3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb`. [Artifact provenance limits](../phase4-local-asr.md).

|Matched driver, one observation per cell|Before|After preload and coalescing|
|---|---:|---:|
|First English provisional / final|19.162 / 3.781|1.737 / 1.972|
|Hindi provisional / final|2.045 / 7.555|1.757 / 3.692|
|Warm English provisional / final|1.543 / 3.312|1.278 / 1.545|
|Warm workflow through authorization|5.673|3.558|

English 10.56 s and Hindi 9.12 s. Acknowledgement-paced frames wait for first provisional after two seconds of audio. Provisional clock starts at first frame, final at finalize. Fresh process, no OS cache flush. First service included 9.820 s initialization before. Afterward 9.242 s moved into startup, recreation to healthy 32.246 s. Six timed calls fell to four. Timed CPU 45.627 to 23.640 CPU seconds excludes later preload. Cache and scheduling varied. These are neither paced microphone timings nor an isolated speedup estimate.

|Other trials|Observation and limit|
|---|---|
|[17 native and queue](../phase17-results.md)|Separate warm median native 4.495 for 2 s window and 5.058 for full clip, at least 96.7% provider wall time. Single native slot, four waiting places, 5 s queue expiry. Two workflows queued up to 1.414 with final p95 2.994. Four finished one wave at 0.281 workflows/s with provisional/final p95 6.561/7.055. No passing concurrency level.|
|[16 faults](../phase16-results.md)|Worker kill interrupted two with 503. Provider available after 11.471, valid inference after 32.725. DB stop caused both readiness checks to fail, sequential recovery 1.154/1.163 from restart command.|
|[16 monitoring](../phase16-results.md)|Median livez delta +0.035 ms and SQLite readyz −0.136 ms, consistent with noise. Counter 0.837 µs mean, snapshot 24.036 µs. No isolated end-to-end overhead estimate.|
|[18A hardened TLS](../phase18-results.md)|Two startup timeouts preceded adjusted startup allowance. Healthy 99.79, unpaced English 2.284/3.354. Broken web exit 42, prior health 59.06 excluding drain/teardown. Encrypted snapshot age 18.55, quarantine restore through purge 3.88. No production RPO/RTO.|
|[19A offline evaluation](../phase19-results.md)|Two typical clips per run, loads 17.078/16.332. Original mean ASR 23.244/23.741 and normalized 7.418/6.232. Ordered runs confound cache and processing. No quality inference.|
|[20A rehearsal](regression.md)|Existing h26 stack healthy 61.56, English 2.157/3.357, snapshot age 16.48 and restore 2.51. Single integration check under variable host load.|

Two seconds of capture precede first dispatch. Keep the original under-one-second provisional, under-three-second short final, 50 active sessions and 99.9% availability requirements open. [Representative test plan](../phase17-capacity.md).
