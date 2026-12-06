# ADR 0011: Proposed Phase 7 engineering dependency split

**Status:** Accepted by owner, 2026-12-06. Phase 7A engineering is authorized after verified Phase 6A engineering. Phase 6B, Phase 7B, Gate B, and Gate C remain unverified.

## Context

The accepted roadmap has a Phase 6 to Phase 7 dependency and the Phase 7 plan names Phase 6 as a prerequisite. Phase 6 engineering can be checked with deterministic safety and workflow tests, but its meaning-preservation effectiveness requires authorized target-speaker recordings, independent intended-message references and held-out multilingual evaluation. Those Gate B inputs are unavailable. Phase 7's transport, state, sequencing, buffer, reconnection and confirmation controls can be tested without asserting ASR or reconstruction effectiveness. Phase 7's target-speaker streaming outcomes cannot.

## Accepted decision

Split the existing milestones for dependency scheduling only:

1. **Phase 6A — semantic safety engineering:** source-labelled proposals, conservative discrepancy prompts, cancellation, bounded provider calls, revision and confirmation integrity, and fallback. This remains subject to Gate A engineering verification.
2. **Phase 6B — empirical semantic evaluation:** every original Phase 6 effectiveness criterion, including independently referenced target-speaker English, Hindi and Hinglish meaning, entity, intent, uncertainty, clarification burden and false-alarm/miss evaluation. Gate B remains required.
3. **Phase 7A — real-time infrastructure engineering:** state machine, authenticated streaming transport, start/pause/resume/stop/cancel, reconnect, sequence/dedupe, heartbeat, backpressure, bounded buffers, timeouts, failure recovery and measured engineering latency/capacity on labelled synthetic or otherwise authorized non-target fixtures. Reuse Phase 6A confirmation and privacy controls; never speak partial or unconfirmed AI text. No accuracy or meaning-preservation claim follows from this milestone.
4. **Phase 7B — target-speaker streaming effectiveness:** all original real-microphone, target-speaker, slow-pause, no-duplicate-final, latency, communication and accessibility acceptance work, using authorized evidence under Gates B/C as applicable.

Phase 7A depends on verified Phase 6A and Phase 1/4 engineering. Provider capability must be labelled honestly; bounded incremental batch inference is permitted without a native-streaming claim. Phase 7B depends on Phase 6B and authorized target-speaker evidence. All original Phase 6 and Phase 7 acceptance criteria remain intact; Gate B still controls effectiveness claims and Gate C still controls public release. Phase 5C prerequisites remain unchanged.

## Decision requested

Owner approval was supplied in the Phase 7A task on 2026-12-06. This record changes dependency scheduling only, not empirical acceptance.

## Risks and limits

Streaming architecture developed before target-speaker evaluation may need revisions after real slow-pause and multilingual observations. Its latency measurements must state fixture, hardware, provider and sample count; synthetic timing is not user effectiveness. A Phase 7A result cannot be called overall Phase 7 acceptance.
