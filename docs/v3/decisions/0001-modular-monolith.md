# ADR 0001: Retain the modular monolith

Status: accepted for planning, 2026-12-03.

## Context and problem

The current FastAPI backend owns authentication, session state, provider calls, learning, and the confirmation gate. The v3 plan adds streaming and training, but no measured scale result yet requires service decomposition. More services would add operational failure modes during a safety and evidence audit.

## Alternatives

- Rewrite as multiple independently deployed services now.
- Retain the current API and isolate long-running inference/training in workers when measured need appears.
- Keep all work synchronously in the API forever.

## Decision

Use the existing modular monolith with explicit interfaces and separate inference/background workers where needed. Keep the server confirmation gate in the API and database transaction boundary.

## Trade-offs and consequences

Deployment and debugging stay simpler, while the API may need later scale work and careful bounded provider calls. Phase 13 must re-evaluate this decision using actual concurrency, latency, and queue measurements.
