# Second Voice · Internal engineering preview

**Release notes · 13 December 2026** · Local preview label `v1.1.0-preview.1`. Both frontend and API declare 1.0.0. “v3” identifies the engineering roadmap. No application version bump, public release or deployment.

## Changelog

- Consolidated the [verified claims and remaining phase criteria](inventory.md), [architecture](architecture.md), [benchmark record](benchmarks.md) and [portfolio case study](case-study.md).
- Replaced stale quick-start and indefinite retention claims with [installation and demonstration instructions](setup.md) and actual browser captures.
- Made the Phase 11 regression exercise a real disposable origin outage. Added [quality, security and privacy evidence](regression.md) and [per-module coverage](coverage.md). No schema, runtime provider, consent or speech change.

## Local handoff

Start with a fresh local checkout of the preview tag and follow [setup](setup.md). This checkout needs no overlay or files from the developer's working directory. Real ASR requires separately authorized existing weights.

The optional internal ZIP contains the changes relative to e5af6d0. Extract it only at the root of a disposable copy of that base revision. Never unpack over an active workspace. It includes the Phase 5B regression tests and SQLite helper, the historical Phase 7 probes and benchmark Dockerfile, and four documents previously missing from the base commit — [ADR 0009](../decisions/0009-phase5b-test-lifecycle.md), [5B lifecycle](../phase5b-lifecycle.md), [results](../phase5b-results.md) and [5C prerequisites](../phase5c-prerequisites.md). It contains no audio, database, environment file, weights or container archive. Existing authorized benchmark fixtures remain in the base checkout.

## Disposition

Gate A supports local engineering. Local writing, review, board and staged fixture recognition can be demonstrated separately. Requires an existing approved model for inference. The synthetic adaptation lifecycle does not demonstrate personalized acoustic benefit. Browser checks do not prove physical access or audible output. No representative scalability, service availability, clinical or user-effectiveness claim.

**Controlled pilot NO-GO. Public release NO-GO.** Security, coverage, external staging, physical devices and approved target evaluation remain open. Phase 19A preparation is complete within scope. Phase 19B and Gates B and C are unverified. [Remaining execution and sign-offs](next.md) · [ADR 0027](../decisions/0027-internal-preview.md) · [Original acceptance](../acceptance-criteria.md).
