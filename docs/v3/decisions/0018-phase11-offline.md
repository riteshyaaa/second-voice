# ADR 0018 — Phase 11 engineering entry

2026-12-12. Accepted for independent public-shell engineering.

The owner permits independently verifiable Phase 11 engineering to use the
[Phase 10 browser subset](../phase10-results.md) while manual accessibility,
physical-device and target-user evidence remains outstanding. This supersedes
ADR 0017's Phase 11 hold only for that dependency. Retain every original
criterion for full acceptance.

The [Phase 11 plan](../phases/phase-11-offline.md) also names
[Phase 14](../phases/phase-14-security.md). The roadmap treats privacy and
security as continuous. Its abbreviated diagram does not waive this explicit
dependency. Phase 14 is recorded as NOT STARTED. This decision alone does
not by itself waive that prerequisite. The owner separately approved the
public shell with scoped, continuous Phase 14 security checks. Full Phase 14
remains mandatory for acceptance.

The distinction matters because a persistent service worker can intercept
authenticated navigation after logout and across account changes. A candidate
independent subset would isolate anonymous writing and public phrases from
account state, cache only reviewed static bytes, and verify exclusion of API,
RSC and private content under real browser network loss. No authorization for
offline speech, private persistence, background sync or Phase 12 follows.

Gate A stands. Gates B and C remain unverified. ADR 0013 retains distributed
implementation in Phase 13 and verification of 50 concurrent sessions in
Phase 17. All earlier empirical and safety obligations remain.

Use one self-contained public document embedded in a small custom worker.
This avoids a new dependency, asset discovery, Next build skew and runtime
response caching. Browser-managed waiting protects active clients. Keep
private IndexedDB, sync and conflicts outstanding. A possible future device
speech action would display exact authored text, require explicit one-use
approval bound to that revision and local voice, expire on edits or exit,
and confer no server authority. It is neither approved nor implemented.
