# ADR 0020 — Security before distributed processing and partner access

**2026-12-12 | Phase 13 update.** ADR 0021 changes only Phase 13 engineering entry and the PostgreSQL process boundary. No original security or partner prerequisites waived. [Evidence and reproduction](../phase13-results.md).

Accepted for engineering by owner, 2026-12-12. Gate A permits Phase 14 before 13 and 12B. Preserve ADRs 0003, 0013, 0018 and 0019 and all original criteria. Neither follow-on phase is authorized. No empirical or release gate advances.

Keep one API worker. Use 256-bit random opaque sessions with absolute expiry, storing only SHA-256 digests in a bounded, locked process registry. An HttpOnly cookie keeps the secret out of browser storage APIs. Require its matching public digest in a custom header and a trusted origin. A different cookie invalidates a stale tab's header. Keep explicit bearer transport for non-browser scripts. Both use the same account validation and revocation. Separate single-use stream tickets remove the last need for JWT parsing.

An in-memory access token alone loses state on navigation. Rotating refresh credentials would add a second replay and recovery lifecycle. We accept renewed login after 30 minutes or restart and no cross-worker use. Reassess accessibility of expiry with users. A live bearer or cookie stolen from a compromised device remains replayable until expiry or revocation. XSS can issue requests as the browser. Keep those risks in release review.

Repair the historical chain where SQLite actually fails. Use Alembic batch operations and explicit transactional DDL. A later revision alone cannot repair an unreachable head. Preserve PostgreSQL operations, refuse incompatible legacy files and never infer a revision from table names. See [results and recovery](../phase14-results.md).
