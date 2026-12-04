# ADR 0004: Phase 1 transaction, error and lifecycle boundaries

Status: accepted for Phase 1 engineering, 2026-12-04. Gate A only.

## Context

The modular monolith already has `/api/v1` routers, Pydantic input schemas, a request scoped SQLAlchemy session, an ASR provider ABC/registry, service modules, Alembic and a server confirmation gate. Registration, confirmation, card speech and vocabulary learning committed related rows in stages. Some read transactions stayed open across provider awaits. HTTP errors had mixed string/dict `detail` values, with no single request ID contract. Development JWT and SQLite defaults could be used in an intended production process.

## Decision

- Keep the existing monolith, routers, schema and provider registry. The router owns the final commit for registration, confirmation plus optional learning, card confirmation, feedback learning and vocabulary plus its event. The database dependency rolls back escaped failures. A failed final commit cannot leave a partial approved message, audit event or user preference.
- Materialize owner checked ASR/reconstruction/TTS inputs, release read transactions before slow provider calls, and open a new write transaction after the result. TTS checks ownership and the confirmation event again before recording completion. External provider effects are not treated as database transactions.
- Return `{error:{code,message,request_id,retryable,details?},detail}` for errors. `detail` remains for old clients; `details` contains only validation field locations and types. The frontend reads the new envelope first. Error handlers and request middleware generate server IDs; they do not trust a client supplied ID. Provider response bodies, exception messages, request bodies and transcripts are excluded from the public error/log path.
- Validate `APP_ENV=production` against PostgreSQL, a unique JWT secret, explicit HTTPS CORS origins, selected TTS credentials and disabled research restoration. Keep fallback behavior explicit in development. Use the existing ASR ABC/registry and TTS dispatch; no new provider hierarchy or infrastructure is justified. Keep research dependencies separate.
- Use FastAPI lifespan for startup migration, consent integrity check, retention task and shutdown disposal. `/healthz` is process liveness and labelled provider configuration; `/readyz` checks database connectivity and reports whether research inference is enabled. Structured JSON application logs include event metadata but no user content.

## External resource boundaries and limits

Raw audio upload writes a consented private file and unlinks it if analysis or database commit fails. Transient multipart upload closes its spool and commits pathless metadata plus transcript together. TTS temp output is removed even on provider failure. Storage revocation and account deletion unlink files before committing row changes: rollback cannot restore an already removed file. This intentionally favors deletion/privacy over availability; a failed unlink leaves retryable rows, while a later database failure can leave a row pointing to a missing file. Recovery is a retry or operator review, never a successful deletion response. A durable cross-resource journal would need a scoped design and evidence before introduction. Restoration may retain a consented derivative while its job remains `running` after process interruption; it does not claim a completed waveform or speak it. A new job can be created, and stale-job reconciliation remains technical debt.

## Alternatives and trade-offs

An ORM unit-of-work framework or new microservices would duplicate current ownership and deployment boundaries. A blanket request-commit dependency would blur the existing file compensation and independent read routes. A file quarantine with rename/manifest could improve crash recovery, but requires atomic recovery and privacy semantics across databases, replicas and backups; Phase 1 keeps explicit compensation and records the limit. Removing `detail` would break existing clients. No schema migration is needed, so the verified PostgreSQL migration path is unchanged.

## Verification

See the dated Phase 1 build log and phase file. Tests use local SQLite and simulated providers; neither live provider behavior nor physical microphone/speaker output is claimed. Gates B and C remain open.
