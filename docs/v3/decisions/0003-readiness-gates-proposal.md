# ADR 0003 — Separate engineering, effectiveness, and release readiness

**Status:** Accepted by owner, 2026-12-04. Applies to the Phase 0 → Phase 1 prerequisite; no Phase 1 implementation was started by this decision.

## Context

The present Phase 1 prerequisite treats every unfinished Phase 0 audit criterion as a blocker to architecture work. Phase 0 also lists target-speaker effectiveness, live-provider output, physical-device and comprehensive accessibility evidence. Some of those checks depend on the data, ASR, speech, accessibility, QA and pilot work in later phases. Treating all of them as prerequisites for Phase 1 creates a circular dependency. The original criteria remain mandatory for the relevant claims and release.

## Decision

Use three separate gates without weakening the hard safety and privacy criteria in `acceptance-criteria.md`.

| Gate | When it applies | Mandatory evidence |
|---|---|---|
| A — Engineering development readiness | Before normal Phase 1 architectural development | Critical active-storage privacy defects corrected and verified; server and browser confirmation gate verified; available core workflows and failure paths tested; clean, reproducible backend/frontend development setup; fresh and supported PostgreSQL migration path with fail-closed startup; security findings scanned, fixed where feasible and risk-triaged; current limitations recorded. No unconfirmed AI text may be spoken at any stage. |
| B — AI effectiveness | Before claiming atypical-speech, personalization or multilingual effectiveness | Lawfully accessible and licensed atypical-speech data; relevant ASR benchmark with speaker-disjoint splits; personalized recognition comparison; meaning/entity preservation; separate English, Hindi and Hinglish measures; target-speaker evidence where the claim requires it. Assign to Phases 3–6, 8 and later AI validation, with consent and no proxy claims. |
| C — Public production release | Before deployment to public users or release claims | No unacceptable unresolved security/privacy risks; live-provider and physical-device workflow checks; comprehensive keyboard/screen-reader/WCAG assessment; backup/restore/expiry validation; production monitoring, reliability and incident response; real-user evaluation appropriate to the claims; explicit known limitations. Assign to Phases 9–10 and 14–20, with continuous checks. |

Gate A does not authorize public deployment, live-provider or acoustic effectiveness claims. A later-phase placement does not defer a known critical safety or privacy defect: such defects block development until corrected. Gate B remains mandatory before effectiveness claims. Gate C remains mandatory before public release. Existing phase-specific acceptance criteria remain intact and require their own dated evidence.

## Adopted prerequisite changes and reasons

| Changed prerequisite | New gate and phase owner | Reason |
|---|---|---|
| All Phase 0 audit evidence before Phase 1 | Gate A, Phase 0 → Phase 1 | The existing safety, consent, browser, clean-install and migration checks establish a safe engineering baseline. Physical and model-effectiveness checks depend on later deliverables and would create a circular prerequisite. |
| Atypical-speech data, ASR, personalization, meaning and multilingual proof before architectural work | Gate B, Phases 3–6 and 8, evaluated in Phase 17/19 | Those claims require licensed data, completed ASR/adaptation work and target-speaker evaluation. They cannot honestly be certified by an architectural baseline. |
| Live provider, physical device, comprehensive accessibility and user evaluation before architectural work | Gate C, Phases 7, 9–10, 17–20 | The integration, hardware and user evidence depends on those later implementations and is mandatory before public deployment or corresponding claims. |
| Backup/replica expiry, recovery, deployment security and operational reliability before architectural work | Gate C, Phases 13–14 and 16–20 | The active-storage defect and restored-consent guard are Gate A; operational retention, restore, infrastructure and production controls require a deployment design. The restricted historical backup remains pending owner policy. |
| Known critical safety or active-storage privacy failure | Immediate stop at every phase; Gate A and Gate C | Moving a milestone cannot defer a discovered defect that could harm users during development or release. |

The requirement-to-gate matrix in `acceptance-criteria.md` preserves every original hard gate and measured target. Phase-specific acceptance remains mandatory even when a later gate owns final verification.

## Consequences and risks

Engineering can proceed once Gate A has dated evidence without fabricating AI or clinical evidence. The distinction must remain visible in status and release copy; otherwise a development-ready system could be mistaken for a deployable assistive product. The owner approved the dependency move on 2026-12-04. No Phase 1 implementation is part of this decision record.
