# ADR 0013: Assignment of the original Phase 7 load target

**Status: Accepted by owner, 2026-12-06.**

## Context

The original specification says “Initial load test target of 50 concurrent streaming sessions” (`master-prompt.md`, final production readiness targets). It does not define how many of those sessions send audio or run ASR simultaneously, nor an error budget for that scenario. The adjacent original requirements are first partial `<1 s`, short final `<3 s`, latency percentiles, and resource/reliability measurement. A connected-idle-only result would therefore be insufficient evidence for a useful streaming load claim. The current single-process design deliberately caps at **four** WebSockets and **one** local native ASR call. Four synthetic sessions connected; a fifth was refused. No 50-session load or concurrent real-ASR throughput has been measured. Relaxing caps on this i5-1340P/16 GiB development laptop would trade away bounded work without proving the requirement.

## Accepted decision

1. Keep Phase 7A responsible for functional authenticated streaming, physical-microphone latency measurement, bounded resources, safe overload/fallback, privacy, cancellation, and confirmed-only speech. Do not call Phase 7A verified before its applicable evidence exists.
2. Assign **implementation** of distributed session coordination, global admission limits, cross-worker ticket replay protection, cross-worker cancellation and horizontal scaling to Phase 13. Retain single-worker deployment as the current supported boundary.
3. Assign **verification** of the **unchanged original target of 50 concurrent streaming sessions** to Phase 17 in an appropriate load environment, after Phase 13 controls exist. The Phase 17 plan must specify a representative mix of connected sessions, simultaneous audio ingestion, active communication workflows, and concurrent ASR requests; report accepted/refused sessions, failures, p50/p95/p99 first-partial and short-final latency, queue delay, CPU, memory, model instances, and cleanup. It must preserve the original `<1 s` first-partial and `<3 s` short-final thresholds, not reinterpret them as offline provider timings. Define the workload and failure budget before executing the test; do not retrospectively narrow it to idle sockets.
4. Gate C stays blocked until all applicable original capacity, latency, reliability, privacy and release requirements pass. Phase 7B target-speaker streaming effectiveness and Gate B remain separate and outstanding.

## Consequences

The current four-connection cap remains. This decision changes milestone ownership of load implementation and verification, **not** the numerical target or release gate. Phase 13 owns distributed coordination and scaling; Phase 17 verifies the unchanged 50-session target and its associated workload/reliability evidence. The target remains unsatisfied until that evidence passes. Phase 7A's own physical-microphone latency, long-pause, cancellation and audible speech requirements remain outstanding; no Phase 7A criterion is marked satisfied by this assignment. Gate C stays blocked until every applicable original requirement passes.
