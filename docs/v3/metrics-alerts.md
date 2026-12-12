# Metrics, objectives and alert reference

Every snapshot identifies one process boot. Each row contains count, sum and noncumulative bin counts through the supplied inclusive upper bounds plus overflow. All timings use monotonic seconds. RTF uses the same bins for a dimensionless ratio. Dashboard p50/p95/p99 are lifetime bucket upper bounds. Compute rates and window means from deltas within the same boot. Missing samples are unknown. Do not add worker counts from both replicas.

| Series | Meaning |
|---|---|
| http.1xx through 5xx | Requests through response headers excluding health and diagnostics. Divide the 5xx delta by all classes. Named route or unknown rows include probes. Interrupted is a separate signal. |
| query, database, coordination | Cursor execution on either pool, readiness SELECT including connection, distributed ticket redemption or transaction failure. No SQL dimensions. |
| auth, rate, overload | HTTP 401/403 and stream ticket denial, revoked commit or stream, HTTP 429 including busy, distributed admission refusal. Categories overlap. |
| websocket, stream | Open and close counts, cancellation, failed events, interruption and start through final send. A stream can produce several errors. |
| provisional, final | First provisional from start command and final from finalize through send. Missing responses require counting separately from observed latencies. |
| audio, transcribe, reconstruct, speech, meta | Normalization, recognition and HTTP classes, rules fallback and rejected suggestions, server rendering and unconfirmed gate rejection, external attempt durations. Device fallback means handoff only. No proof of playback, meaning, user benefit or cost. |
| socket, worker | API transport including encoding, busy, timeout, interruption, logical cancellation. Worker start duration, client disconnect, queue expiry, timeout and execution failure. Deadline cancellation may surface as socket.cancelled plus transcribe.timeout. |
| queue, cold, warm | Wait through dequeue including abandoned entries separately, immediate busy rejection, execution including setup and discarded native completions. Depth excludes running work. Capacity four waiting and one executing. |
| load, native, rtf | Constructor wall time, native provider call including segment iteration, native seconds divided by decoded audio seconds. CPU seconds span threads. RSS is process resident memory. |
| lease, job, publication | Invalid stream fence, dispatcher sweep with expired jobs, late revision, consent or publication rejection. A sweep counts once. |
| integrity, evaluation, experiment, promotion, reconciliation | Bundle/checksum or incompatible target, synthetic evaluation and tracking durations, unconditional blockers, inventory completion and review. Offline logs require separate operator review. No model activation. |

## Local alerts and proposed operating policy

Watch mode evaluates deltas over up to 13 observations spaced at least five seconds apart. Early windows are provisional. A reset starts a new window. Require two consecutive complete minute windows before escalating sustained rate/CPU alerts. The CLI prints warnings and recovery observations only. No automatic paging or remediation.

| Signal | Trigger |
|---|---|
| Availability | Any failed API, DB, private socket poll or detected DB probe/query disconnect. Investigate immediately. A failed operator request can also mean wrong credentials. |
| Error rate | More than 5% 5xx with at least 20 requests per replica per window |
| Queue | Full sample, any busy rejection or mean dequeued wait above 1 s |
| Authorization | At least 10 combined unauthorized or forbidden events per replica per window |
| Integrity | At least two failures in one minute, including startup and offline stderr across boots reviewed manually. Quarantine even the first suspect artifact. |
| Resource | RSS above 85% of configured memory or mean process CPU above 90% of 1 API or 3 worker cores |

Pilot objective remains **99.9% availability**. Proposed rolling 30-day SLI uses successful eligible authenticated communication probes divided by scheduled probes, with missing probes counted as failures and separately investigated. Define safe synthetic accounts and probe authorization before operating. Track device handoff, user-confirmed completion and playback separately. Preserve first provisional **under 1 s**, short final **under 3 s** and **50 concurrent active streaming sessions**. Report misses, incomplete streams and latency distributions by controlled workload. No percentile substitution for the original criteria. Define representative device, capture, utterance and concurrency cohorts before acceptance. No observed pilot window exists.
