# Phase 16A results | 2026-12-12

**Local instrumentation implemented. Full Phase 16 remains open.** [ADR 0023](decisions/0023-phase16-observability.md) limits the dependency exception to independent engineering. [Runbook](observability-local.md) · [Architecture](monitoring-architecture.md) · [Metrics](metrics-alerts.md)

## Environment and measurement boundaries

Disposable Linux Docker Compose, existing sv13-focused API and ASR images with current backend/app mounted read-only. PostgreSQL 16, two loopback APIs, network-isolated worker, private socket, pinned local Whisper small Hindi CT2 CPU INT8 and existing development timing switch. No download or new dependency. Synthetic accounts and the same authorized typical English and Hindi recordings as [Phase 13](phase13-results.md). Frames sent on acknowledgement with a pause for the first provisional. One sequential pair per run. No live capture, real participant, intelligibility, neural adaptation, promotion, production or 50-session evidence.

| Client measurement | Phase 13 s | 16A first pair s | 16A repeat during suite s |
|---|---:|---:|---:|
| English cold provisional | 17.655 | 22.697 | 17.629 |
| English cold final | 3.692 | 3.619 | 3.796 |
| Hindi warm provisional | 1.548 | 2.076 | 2.107 |
| Hindi warm final | 6.252 | 6.956 | 7.858 |

Same driver boundaries and fixtures. Different cache, scheduling and host load. Prior cold run had a subsequent cleanup failure. These differences cannot isolate monitoring overhead. Both exact confirmations and account cleanup passed here. Two concurrent English batches completed in 1.881 and 3.470 s, wall 3.521 s versus Phase 13 wall 3.158 s. Only one native call ran at a time.

First cold construction 11.108 s within 22.457 s worker execution. Across ten real calls in the repeat streams and privacy run, mean native 3.046 s, mean per-call RTF 0.594, snapshot RSS 736 MiB. Includes overlapping provisional windows. Process CPU time can exceed wall time with three threads. The snapshot was taken after workload completion and does not measure peak RSS.

## Monitoring overhead

Synthetic Windows in-process ASGI benchmark via `python -m scripts.phase16_bench`. Alternating paired blocks, five warmups per block, 300 requests per state per route. Control replaces telemetry.observe with a no-op. SQLAlchemy hooks and their bound query counter remain in both states. No network or native execution. Probe successes do not write structured events.

| Route | Control median / p95 ms | Enabled median / p95 ms | Median difference |
|---|---:|---:|---:|
| livez | 1.124 / 1.533 | 1.158 / 1.566 | +0.035 ms |
| readyz SQLite | 1.382 / 2.329 | 1.246 / 2.388 | −0.136 ms |

The negative difference is consistent with measurement noise. A counter with duration averaged 0.837 microseconds over 100,000 calls. A small snapshot averaged 24.036 microseconds over 10,000 calls. Separate Docker loopback sample using one HTTPX client alternating replicas, 5 warmups and 50 timed requests each. PostgreSQL readyz median/p95 5.378/7.973 ms. Protected ops including worker fetch 20.658/29.300 ms, last payload 2,953 bytes. Poll cost is separate from request instrumentation. Full logging, contention and inference overhead need controlled repeated comparisons.

## Verification and incidents

- Five Phase 16 tests passed. Injected arbitrary private markers, ASGI exception and WebSocket path suppression, ID filtering, 10,000 unsupported dimensions, fixed bins, disabled and incorrect credentials, local alert simulation and offline lifecycle counters. Tests use synthetic evaluation only. No new UI or frontend suite.
- Real Docker unauthenticated ops returned 403. Cold polling showed connected, unloaded and unverified. After inference verified became true. JSON events joined ticket, database-backed redemption, socket and native execution on three distinct boot IDs for both languages and a cancelled stream. Initial Uvicorn error logs contained peer and session paths despite disabled access logging. Added filtering. Rechecked the repeat window with zero matching stream paths.
- Opposite-replica logout, consent revocation and deletion during inference returned 401, 410 and 410 on the pending requests. One auth.revoked and two publication.revoked. Cancellation acknowledgement 24 ms. Worker noticed cancellation after 207 ms. Native work completed and was discarded after 2.644 s. The one-second API deadline returned 503 in 1.705 s, recorded transcribe.timeout and socket.cancelled, and produced no publication.
- Forced stream lease expiry passed generation rollover and stale publication rejection. One lease.expired observation. Worker kill interrupted both requests with 503 and no publication. Restart to provider availability 11.471 s, to valid inference 32.725 s. DB stop left both live, both degraded, both readyz 503. From DB start command to sequential readiness checks 1.154 and 1.163 s. Fault checks ran during implementation before final clock cleanup.
- Initial project prefix failed the harness safety check. A resulting cold burst failed its warm priority assumption. Recreated a correctly prefixed fresh stack. Under concurrent suite load, the warm final also expired when the first call took 5.370 s. **Deadline sensitivity remains.** Idle warm repeat passed with two successes at 3.854 and 6.997 s, three queued expiries near 5.03 s and sixth rejected in 7 ms. Counters showed one busy rejection, three expiries and three abandoned entries dequeued. No guarantee of fairness.
- First full suite exposed a scheduler timeout from assuming every provider had a private model field. Fixed observation for the fixture without changing scheduler behavior. Review also separated the capture timer from the original 180-second admission clock.

## Final regression after separating clocks

Full backend `python -m pytest -q -rs --tb=short` passed 315 tests in 92.27 s. Two Windows symlink checks skipped due to privileges (Phase 15 and remediation). One Starlette deprecation warning. Final Docker streams during the suite passed evidence, exact confirmation and deletion. Client English cold first/final 21.740/3.220 s and Hindi warm 1.744/6.157 s. Server start-to-first and finalize-to-send 21.921/3.216 and 1.758/6.143 s respectively. Six native calls averaged 1.958 s with mean RTF 0.454. Construction 9.426 s within 21.595 s cold execution. Five warm calls averaged 2.058 s. No target achievement inferred.

## Changed files and next boundary

Under backend/app, changes cover main, asr_worker, core/{telemetry,logging,database,coordination,deps}, api/{streaming,transcription,reconstruction,speech}, services/{adaptation,asr_orchestration,asr_providers,asr_socket,audio_service,meta_http,reconstruction_service} and research/{phase15,lifecycle}. Added backend/scripts/{phase16,phase16_bench}.py and backend/tests/test_phase16.py. Updated docker-compose.phase13.yml, ADR, phase plan, roadmap, status, criteria, debt, architecture, design, build log and linked operator documents.

Instrumentation can support future Phase 17 observations. Phase 17 has not begun. Retain under-one-second first provisional, under-three-second short final, 50 concurrent active streaming sessions and 99.9% pilot availability. No target accepted. Before 16B acceptance require representative workloads and environments, production retention, shutdown, recovery and alert delivery evidence, live lifecycle and provider monitoring, applicable GPU and cost signals and independent outcome measurement. Gates B and C remain open.
