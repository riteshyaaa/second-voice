# Testing strategy

Keep a verification ladder: pure unit → database/API integration → browser E2E → real external-provider and microphone checks → atypical-speaker evaluation → load/reliability/pilot. Label each result by level; mocks do not satisfy live gates.

Current baseline commands and outcomes are in [baseline evaluation](baseline-evaluation.md). For substantial changes, add focused tests for behavior and failure paths, then run relevant full regression. Critical invariants require direct API and browser tests: confirmation-to-speech, user isolation, consent, retention, deletion, evidence immutability and provider error transparency. Use disposable databases and test accounts only; do not touch user data or production resources.

Planned coverage: backend unit/integration/contract/migration/worker/authorization; frontend component/state/keyboard/screen reader/responsive/offline; Playwright for real user paths; AI evaluation with licensed versioned speaker-disjoint data; k6/Locust for concurrency and percentiles; outage/dedup/reconnect/restore faults. Record environment, commands, test count, failures, skipped checks, and resource use. Define critical modules before applying the 90% coverage target. Never suppress a failed gate to report green.
