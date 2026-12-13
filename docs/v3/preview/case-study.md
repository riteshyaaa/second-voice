# Second Voice · Engineering case study

A person may need to communicate even when recognition fails or changes a key word. The central design decision was to treat a transcript as evidence to review and the speaker's explicit choice as authority to speak. Writing and phrase cards keep communication possible during service outages.

A FastAPI modular monolith keeps ownership, confirmation and persistence in one transaction boundary where possible. Process-local state alone cannot protect a session served by multiple replicas. PostgreSQL tickets, locks and generation checks let another replica cancel work without adding a separate coordination service. A networkless CPU worker isolates native code. Once started, decoding can outlive cancellation, so publication must check authority again.

Loading the model on first use delayed the first provisional transcript. Preloading shifted that cost to startup. Coalescing avoided redundant windows and preserved the final pass. In a matched local sequence, six calls fell to four. One later full-clip native median exceeded five seconds. More API replicas cannot remove that cost. [Measurements and confounders](benchmarks.md).

The privacy trade-off is visible when restoring a backup. Restoring data can also restore revoked permissions. The drill quarantines recovered records and purges access. Selective, durable reconciliation remains open. Contextual preferences and a synthetic model registry allow lifecycle tests without granting training or deployment authority. Pinned hashes establish local identity while conversion provenance remains incomplete.

Tests layer unit checks, browser controls, real PostgreSQL races and TLS fixture inference. A browser offline flag left the origin reachable in a test. Stopping only the disposable web process made the fallback test exercise the installed writer. Real speaker benefit, physical accessibility, representative capacity and operational reliability remain unanswered.

## Resume wording

Use only bullets reflecting your own contribution.

- Tested a two-replica FastAPI and PostgreSQL communication prototype with cross-replica cancellation, session revocation and exact-text speech authorization.
- Measured local CPU speech inference before and after preload and window coalescing, reducing timed decode calls from six to four in a fixed fixture sequence.
- Exercised HTTPS/WSS, worker restart, tamper rejection and encrypted quarantine restore using synthetic accounts and a pinned local model.

## Interview prompts

- Trace a stale final transcript through lease expiry and explain which write must fail.
- Explain how speech approval binds to an edit and why a suggestion cannot serve as acoustic evidence.
- Separate startup, capture, queue and native time. Which optimization would require a fresh accuracy comparison?
- Design a restore that respects later withdrawals. Which recovery guarantees are still missing?
- Explain why a successful browser audit or typical-speech fixture cannot establish intended-user benefit.
