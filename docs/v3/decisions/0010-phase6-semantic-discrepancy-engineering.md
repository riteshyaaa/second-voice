# ADR 0010: Phase 6 semantic discrepancy engineering

**Status:** Implemented engineering decision, 2026-12-06. No dependency change or effectiveness claim.

## Context and scope

The accepted roadmap connects Phase 6 to Gate A, Phase 1 and available Phase 4 evidence. Phase 5C is a separate branch and remains blocked. Existing reconstruction, ASR evidence, personalization, clarification, confirmation and speech boundaries are reusable. The prior deterministic guard missed question-form changes, added names, pronoun/direction/refusal changes and unsupported content substitutions. Its alternatives endpoint offered punctuation changes that could imply a different intent. A provider error was copied into a user-facing suggestion.

## Decision

Extend the existing guard with conservative discrepancy prompts. Treat every flag as a request to review, never as a proof of intended meaning. Keep the original transcript and labelled provider candidates. Reject a provider proposal when a guard fires, retain the rejected candidate with its flags, and allow user editing or exact confirmation through the existing confirmation event. Filter unguarded alternatives. Derive the displayed word diff from actual proposal text rather than a provider-authored diff. Validate and bound the provider object and response size; return a labelled deterministic fallback with a generic error message. Keep private personalization behind its current approval and cloud-context permissions. Disallow confirmation of a suggestion after it was explicitly rejected; the original transcript remains confirmable. The browser requires “Confirm my edit” when the visible edit differs from the proposal. Its cancel action aborts the client request and ignores a late result, while preserving the original and fallback communication routes. Server/provider cancellation after an HTTP disconnect is not proven.

No new semantic model, product dependency, database table, acoustic adaptation, external API use or automatic speech path is introduced. The existing eight-category `guard_scores` format remains stable for API compatibility; new discrepancy categories are available from the guard messages and candidate flags. The preservation report now lists those additional discrepancies and explicitly says its rate is not correctness. The old eight-category score is not a complete Phase 6 semantic coverage score.

## Limits and follow-up

Lexical checks have false positives and misses, especially across Hindi inflections, transliteration, names without capitalization and code switching. They cannot establish semantic correctness. Synthetic cases verify engineering behavior only. Gate B still needs authorized target-speaker source audio, independent intended-message references, frozen splits, language-specific error review, and measured false alarms, omissions, clarification burden and actual communication outcomes. Gate C requires physical-device, accessibility, live-provider and operational proof. Phase 5C prerequisites are unchanged.
