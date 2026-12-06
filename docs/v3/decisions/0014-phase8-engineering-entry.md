# ADR 0014: Begin independently testable Phase 8 engineering

**Status: Accepted by owner, 2026-12-06.**

## Context

Phase 8's original dependency list names Phases 3–4 and 6. Phase 7A's authenticated transport, provider labelling, consent boundaries and confirmed-only speech flow are also useful reusable engineering prerequisites. Phase 7A remains in progress: physical-microphone latency, long-pause behavior, cancellation timing, audible output, and the original 50-session target still need evidence. Distributed coordination and scale implementation now belong to Phase 13, with verification of the unchanged capacity target in Phase 17, under accepted ADR 0013.

## Decision

Allow the **independently testable Phase 8 engineering subset** to proceed using verified Phase 7 transport, session, privacy and confirmation components. This is a sequencing adjustment only. It does not mark Phase 7A fully verified, satisfy any outstanding Phase 7 or Phase 8 effectiveness criteria, or open Gate B or Gate C.

Keep Phase 8 bounded to deterministic language selection/preference, truthful English/Hindi/Hinglish routing hints, preservation of the user's chosen language, language display and explicit translation safeguards. Language quality, code-switch detection quality, entity retention, Hindi/Hinglish reconstruction quality, pronunciation and user outcomes require separate empirical evidence. Do not claim additional languages based on database or UI storage alone.

## Consequences

Phase 13 owns distributed session coordination and horizontal scaling. Phase 17 verifies the original 50 concurrent streaming-session requirement and associated unchanged latency/reliability targets. Physical microphone latency, extended pauses, cancellation timing and audible speech remain owner-assisted Phase 7 work. Gate C remains blocked until all applicable original requirements pass. Phase 8 engineering does not start Phase 9 or Phase 10.
