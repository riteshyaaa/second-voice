# Deployment strategy

**2026-12-12 | Phase 13 update.** Use the isolated Phase 13 Compose file for synthetic local tests only. Keep the production TLS, secret management, backup, image review, capacity and isolation gates open. [Evidence and reproduction](phase13-results.md).

Current Compose is a local development topology, not evidence of production readiness. It declares PostgreSQL, backend, CLARIS sidecar and frontend; `docker compose ps` could not connect to Docker Desktop on 2026-12-03. Existing `../deployment.md` and infrastructure scripts are historical starting points.

Sequence: (1) reproduce clean local build and migration; (2) close critical safety/privacy/dependency findings; (3) add environment-specific fail-closed secrets/TLS/auth settings; (4) measure load and provider failure to justify Redis, workers and object storage; (5) build CI gates and isolated staging; (6) run migration/backup/restore/rollback and readiness smoke; (7) seek explicit authorization before paid provisioning or production deployment. Use non-root, multistage containers, resource bounds, private persistent storage and health checks where appropriate. Document costs and recovery objectives with actual measurements.

Keep API replicas stateless only after distributed rate/session/job coordination is proven. Separate latency-sensitive speech paths from training/long jobs. Use TLS and a proxy that supports streaming if Phase 7 is implemented. Do not introduce Kubernetes or Kafka without benchmark evidence.

## Phase 18A | 2026-12-13

Use the [local runbook](local-staging.md) for disposable exercises. Review [future requirements](production-infrastructure.md) before any separate infrastructure decision. [Evidence](phase18-results.md).
