# ADR 0017 — Independent Phase 10 UI engineering

Accepted 2026-12-12 under explicit owner authorization. Use Gate A, Phase 6 safety engineering, Phase 7 transport, Phase 8 routing and Phase 9 confirmed playback for Phase 10 engineering only. Retain every original prerequisite for full acceptance, including multilingual and target-speaker evaluation, listening and measured hardware cancellation. ADRs 0003, 0013, 0015 and 0016 remain in force. No Phase 11 entry, effectiveness claim or release.

Keep account display fields on the existing preferences API. Additional device layout choices use a fixed allowlist of visual values only to avoid a schema migration. Shared browsers share those layout choices. Use native controls, direct Playwright Core and test-only axe-core (MPL-2.0). Browser simulation cannot establish motor usability, listening or screen reader quality. Keep owner verification separate.
