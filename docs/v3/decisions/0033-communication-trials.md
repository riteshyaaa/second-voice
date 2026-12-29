# ADR 0033 · Focused speech review and private comparison

2026-12-29 · Gate A engineering. The [Phase 19B decision](../phase19b-checklist.md) remains no-go.

## Decision

Keep the two questions separate. Recognition is compared with an independent acoustic reference. Human reviewers compare a reading with the speaker's confirmed intent. A lower word error rate alone cannot justify a change in meaning or a training decision.

- Preserve one primary reading. A new opt-in batch check asks local Whisper for another reading only when Meta returns zero to two words. Shortness is a routing heuristic, never a probability. Differences go through the existing evidence, question, draft and confirmation path. Explicit Meta request failures remain errors. The offline policy can separately simulate recovery after failures.
- Give Spark bounded, whole-term matches from either reading, including eligible saved spellings, only with cloud personalization. Omit history and phrase expansions. Request at most two alternatives and ask about specific differences locally. Keep the guards and existing confirmation protocol. No new provider, telemetry stream, schema or training process.
- Require two agreeing saved observations of an isolated change. Competing targets block automatic reuse. A conflict can still require clarification. Intentional saved expansions remain optional choices. Recompute matches from the current owner's rows, bind matches to review revisions and check for withdrawals during provider calls. Existing corrections remain editable and deletable. One prior spelling save now needs a second confirmation to affect future suggestions.
- The browser can replay an unsaved batch capture while reviewing it. Release the object URL on discard, confirmation, replacement or unmount. Retained replay still goes through authorized storage. Live streaming has no temporary replay. Draft word edits use exact offsets and never change the source transcript.
- Keep [private evaluation](../communication-trials.md) outside the app. Require registry permission plus a per-recording grant. Human ratings are entered privately and summarized in memory. No implicit promotion or training.

## Costs and limits

Extra local inference can delay short messages. The policy misses some longer recognition errors. Matching an approved spelling in a model response does not prove the provider relied on that spelling. A saved correction belongs to the account, with no speaker identification on shared accounts. The correction window is the latest 256 approved rows. Saved phrases, approved history and vocabulary have separate lifecycles. Local timing covers the current review, not delivery to a listener. These choices require user evaluation before effectiveness claims.
