# ADR 0025 | Independent local Phase 18 entry

**Accepted by the owner on 2026-12-13 for independent 18A engineering only.** The [roadmap](../implementation-roadmap.md) and [Phase 18](../phases/phase-18-cicd.md) require 13 through 17. ADR 0024 authorizes Phase 17 only. Full acceptance still depends on 13 through 17.

Local reproducible builds, offline CI checks, clean migration and restore exercises with disposable data, isolated staging configuration validation, release manifest checks and simulated rollback can technically run before pilot availability, 50 real streams, licensed target-speaker outcomes or physical-device accessibility evidence. Automating these checks could help resolve gaps. A passing local pipeline could also be mistaken for readiness if missing evidence is treated as success.

Permit only local engineering on the tested 13-17 subsets, retaining failed and blocked gates as explicit outcomes. Require isolated fixtures, no owner credentials, no public exposure and no external publishing. Block on a critical safety or active-storage privacy defect. Keep all original 13-18 acceptance criteria, security review, measured capacity, accessibility, coverage and evidence requirements. Actual staging infrastructure, secrets, remote automation, deployments and production remain in 18B and require separate authorization. No Gate B or C change.

## Consequences

Use the Phase 13 topology with a Compose override and private network. Staging uses production checks, one migration job, a single isolated baseline worker and synthetic data. Avoid topology drift by inheriting the socket and volume contracts. Accept brief maintenance downtime for coordinated application changes. Refuse reversible rollout across a schema change. The temporary recovery environment has no network and no promote operation because no independently current consent or deletion ledger exists. Full-fidelity recovery, durable off-host backups, infrastructure, hosted execution and external readiness remain open. See [evidence](../phase18-results.md).
