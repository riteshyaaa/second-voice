# Phase 14 — Security/privacy/data control

**2026-12-28 · Gate A engineering.** Renamed vocabulary snapshots are removed with their entry. Check retention at upload and publication. Owner-bound confirmed history supports bounded cursor pages. PostgreSQL concurrency remains unverified. [Details and limits](../decisions/0030-local-voice-review.md).

**2026-12-12 | Phase 13 update.** Shared PostgreSQL checks are partial evidence only. Phase 13 engineering entry under ADR 0021 does not grant acceptance or authorize partner access. [Evidence and reproduction](../phase13-results.md).

**Priority/class:** M / critical. **Prerequisites/dependencies:** 0; continuous. **Status:** IN PROGRESS.

## Objective and technical requirements

Threat-model access leakage, auth/token/CSRF/XSS/SQLi/SSRF/injection, uploads/path traversal/exhaustion, model/voice misuse, hijack, dependencies, logging. Implement secure auth, hashing, short-lived access/refresh rotation where appropriate, revocation, secure cookies if used, resource roles, strict CORS/headers/TLS/secrets, distributed limits, upload validation/scanning, audit. Make consent granular for storage, history, personalization, adaptation, voice banking, third-party processing and research. Export/delete audio, transcript, history, vocab, profile, embeddings, training sets, adapters, voices and cache; document backup expiration. Review law before public deployment; security features alone do not establish compliance. Cross-user tests pass, logs avoid sensitive content, insecure dev config is rejected in production, critical findings closed.

## Existing components to reuse

Auth, ownership queries, privacy API.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Threat model, critical remediation, consent and deletion tests. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## 2026-12-12 implementation and acceptance

[ADR 0020](../decisions/0020-phase14-security.md) authorizes this work first. Use disposable migrations and isolated sessions, then negative ownership, confirmation, streaming and retention tests, full regressions and production-build browser exercises. [Results including remaining controls](../phase14-results.md) and [inventory](../phase14-inventory.md) record local evidence. Require a clean deployment review, operational recovery, complete permission matrix, backup disposition and distributed evidence before full verification. Preserve the criteria above.
