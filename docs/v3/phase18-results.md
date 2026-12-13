# Phase 18 results | 2026-12-13

## Current decision after focused hardening

**18A remains in progress. 18B is blocked. Phase 19B is not ready.** Security and unit coverage gates fail. Phase 17 remains incomplete and neither Gate B nor Gate C is verified. [ADR 0026](decisions/0026-phase19-preparation-proposal.md) was subsequently approved for internal 19A preparation only.

### Supply chain

The [security report](container-security.md) and [inventory](phase18-vulnerabilities.csv) supersede the earlier scan below. Unique IDs fell from 255 to 97 at all severities. Unique critical and high IDs fell from 90 to 11. The remaining 94 high package matches are 47 in each Python image, with no compatible fixes reported for those packages on Debian 13. Zero critical matches remain. No finding waived. PostgreSQL 16.16 runs as UID 70, without gosu in the running filesystem. nginx uses updated Alpine packages. Next standalone runs without npm. Both Python images received stable security patches. The worker remains offline and separate.

### Clean source and CI

The owner's HEAD was still Phase 17. Made candidate snapshots only in disposable local clones, with the reviewed Phase 18 files and existing Phase 10 browser changes. No owner index changes, push or remote execution. Included no owner .env, node_modules, databases, weights or unrelated Phase 5B tests. The original test_phase15 import failed in a clean tree. It now uses tests/lifecycle_fixtures.py. No ignored test module is needed. Use [CI commands](ci-cd.md) and the [staging build](local-staging.md). These results apply to the candidate files. They cannot certify an unchanged upstream checkout.

| Check | Actual result |
|---|---|
| Fresh installation | Isolated Windows Python 3.13 venv with the requirements-ci.txt inputs installed without pip cache, pip check clean. Empty npm cache, npm ci installed 152 packages. No package or lockfile diff. No-cache builds of all five targets passed on Docker Desktop Linux. Python 3.12 image installs passed pip check. Version and digest pins do not freeze OS repository contents or guarantee bit-identical builds. |
| Static and dependency checks | Ruff selected rules, scoped mypy, Biome 41 files, TypeScript and actionlint passed. GitHub API returned matching verified commits for all four action pins. Local production config without credentials exited 1. Trivy source secret scan exited zero. pip-audit found no advisory across 54 locked Python entries and npm audit --omit=dev reported zero. React 18 deprecation warning remains. |
| Backend | 348 passed, two Windows symlink privilege skips and two warnings. Fast selection 64 passed, one deselection. Security unit tests exercise ticket expiration and replay, password and deletion fences, generation-bound cancellation, speech binding changes, withdrawal and checksum refusal, model manifest integrity, snapshot rejection and rollback preflight. Mocked policy tests are separate from live service evidence. |
| Frontend | 57 Vitest passes. Production build passed. All five Playwright programs exited zero against disposable SQLite and Next, including offline navigation. Gate A had 17 checks. Axe reported no violations across 18 states and ten incomplete contrast checks. Browser hardware and speech remain simulated. |
| Acceptance | [40-module report](phase18-coverage.md). A clean suite initially omitted an unimported module. Re-rendered its saved unit contexts across all sources and enabled namespace package discovery. Fast coverage independently confirmed no missing modules. Regression exit 0, strict exit 1 with 37 below target. |
| PostgreSQL | Isolated 16.16 upgrade through 0018 and 0019, failed DDL, advisory lock, prior synthetic record, replay, both cancellation lock orders, in-flight revocation and interrupted account deletion retry passed. |

### Staging rehearsal

Ran scripts.stage h26 --exercise --candidate broken26 with the existing authorized model mounted explicitly read-only and synthetic fixtures. Two attempts hit the worker startup health limit. The first overlapped builds and scans. On the second, preload alone took about 31 seconds, with repeated reads of the verified artifact over the Windows bind. The cause of variation remains unresolved. Increased only the bounded startup grace and wait, retained bundle checks, queue limits and original user-facing targets. Fresh HTTPS health then passed at 99.79 seconds. No public domain validation.

The TLS redirect, operator endpoint controls, secure cookie, cross-replica logout and replay rejection passed. Real CPU INT8 English WSS reached review and exact confirmation. A different replica cancelled the remote stream and another account was denied. The 10.56 s unpaced fixture took 2.284 s to first provisional and 3.354 s after finalize. These samples cannot establish the original latency or 50-session targets.

After encrypted backup, consent withdrawal and account deletion, tampering was rejected. Restored into a networkless temporary database, validated artifact and schema, purged historical access and rejected deleted login. Measured snapshot age 18.55 s and restore through purge 3.88 s. Quarantine does not deliver selective or durable production recovery. Worker termination, readiness loss, restart and real batch inference passed.

The deliberately broken web image exited 42. The prior version regained verified health in 59.06 s of startup, excluding teardown and drain. The runner propagated the candidate failure with exit 1. All temporary staging projects were torn down. Startup during a failed release can consume the worker shutdown grace. No zero-downtime claim.

### Remaining dependencies

Require hosted evidence for the actual reviewed commit, patched or independently resolved image findings, 90% critical coverage, external TLS and secrets, persistent independent backup and revocation reconciliation, device and manual accessibility, measured capacity and uptime, and every outstanding original phase requirement. No Phase 19 implementation, partner sharing, adaptation, participant activity or promotion.

## Historical initial 18A run

**18A in progress. 18B blocked.** [Accepted ADR 0025](decisions/0025-phase18-local-entry-proposal.md) changes engineering entry only. Phase 17 remains incomplete. Gates B and C remain unverified. No Phase 19 authorization, recruitment, partner sharing, neural adaptation, live promotion, public deployment or hosted execution.

## What changed

- Added .github/workflows/checks.yml and integration.yml, backend/scripts/critical.py and quality.py, reused phase17_tables.py and phase17_coverage.py, expanded phase17_postgres.py and tests. [Pipeline and commands](ci-cd.md).
- Added backend/Dockerfile.stage, its context allowlist, api.lock and asr.lock. Updated frontend/Dockerfile, context rules, development build argument and root exclusions. The development image and historical ASR bench file are unsuitable for release. The separate staging image excludes bench recordings, scripts, tests, caches, model weights and research sidecar dependencies. Dependency versions derive from the working Linux images, validated by fresh installation with runtime pins and pip check. Wheel hashes and reproducible binary identity remain open.
- Added docker-compose.stage.yml, infrastructure/stage/nginx.conf and a placeholder production template. Reused the Phase 13 topology, socket, limits, private volumes and existing Phase 16 telemetry. Corrected production checks in backend/app/core/config.py, database.py and init_db.py. Previously each API ran upgrades alongside the migrate service. No schema revision added. [Configuration](environment-configuration.md).
- Added backend/scripts/stage.py, stage_checks.py and stage_recovery.py. [Local operation](local-staging.md), [application rollout](deployment-rollback.md), [quarantine recovery](backup-disaster-recovery.md), [security inventory](container-security.md) and [future options](production-infrastructure.md). Updated v3 status, roadmap, criteria, debt, architecture, system design, strategy, log and phase plan.

## Evidence and failures

| Check | Local outcome |
|---|---|
| CI syntax and static analysis | actionlint 1.7.12 both workflows passed. Ruff selected correctness rules passed. Scoped mypy passed on two modules. Biome three correctness rules passed on 41 TS/TSX files. No repository-wide type safety or hosted pass claimed. |
| Backend | Phase 17 coverage suite 335 passed, two Windows symlink privilege skips. A subsequent disposable tracked-source copy initially failed because test_phase15 imports the existing untracked test_phase5b. With that fixture included and new configuration cases, 342 passed and two skipped. Final focused configuration and quality tests 20 passed, including five new gate tests. Runs overlap. |
| Fixture fixes | An inherited Windows path caused one production fixture failure. Made the Linux path explicit. Two unrelated auth tests exhausted the shared synthetic IP budget on a faster rerun. Reset only the in-memory limiter between pytest cases. Production limits unchanged. |
| Web | Clean npm install, 57 Vitest passes, TypeScript noEmit, production Next build and standalone Docker build passed. Five Phase 17 browser programs exited zero against disposable SQLite. Gate A had 17 checks. Axe recorded 18 states with no reported violations, ten incomplete contrast checks. Phase 11 tested offline navigation and recovery. Synthetic capture and speech spy only. |
| Coverage | [40 modules measured](phase18-coverage.md). Development regression check exited zero. Acceptance exited 1 with 37 below 90% on at least one measure. No unit credit for mixed integration or browser work. |
| Database | New PostgreSQL volume to head and separate 0018 to 0019 test passed. Conflicting DDL failed without advancing revision. Stale API and competing migration refused. Synthetic record survived. Phase 17 transaction, revocation and retry probe passed. No arbitrary legacy upgrade claim. |
| Local staging | Fresh project HTTPS health in 39.81 s on the integrated run. Independent starts varied up to 79.56 s. First proxy startup collided with a dynamically allocated address, corrected to .254. Verified HTTP redirect, certificate chain against temporary anchor, web, readiness, unauthorized auth and diagnostics denials plus authorized diagnostics. Later rehearsal checked /write and /sw.js origin too. |
| Real path | Synthetic registration/login, secure Strict HttpOnly host cookie, cross-replica logout and replay rejection passed. Verified WSS ticket, English PCM, real isolated local-whisper provisional and final, pinned revision, original transcript preserved, review, edited exact confirmation and device response. Invalid approval rejected. Remote cancellation reached a different replica, denied another account and prevented final publication. Forced worker death removed readiness for inference. Restart and actual batch recognition passed. |
| Backup | Initial inventory counted empty directories. Corrected to inspect regular files and reject symlinks. First encrypted drill passed at snapshot age 16.22 s and 2.56 s quarantine verification. Final standalone --recovery also restored and hashed the WAV on tmpfs, checked 0019, rejected tampering and purged after withdrawal and deletion. Age 18.01 s and restore through purge 3.50 s. No active restore or historical backup access. |
| Rollback | r1 to r2 and back verified health in 44.76 and 51.65 s for the respective startup portions. Same bytes under two tags. A separate broken18 web build exited 42. Prior r1 became healthy again in 41.49 s of startup and the candidate command failed as required. Drain and stop time are additional. All temporary project volumes and networks removed. |
| Supply chain | Local pip-audit and production npm audit clear within scope. Trivy source secret scan clear on the selected copy. Five local CycloneDX inventories. Image acceptance fails with one critical and 195 high package/advisory pairs across five images. See versions, fixes and exposure in the security report. |

## Bounded performance observation

Docker Desktop Linux 29.9.2, 16 logical CPUs, 8,139,235,328 bytes available to Docker on the existing laptop. API limits 1 CPU and 1 GiB each, web 1 CPU and 512 MiB, PostgreSQL 1 CPU and 768 MiB, proxy 0.5 CPU and 128 MiB. One networkless CPU int8 worker, three CPU quota and OMP threads, 4 GiB, baseline preload enabled, four waiting positions and unchanged four-stream protection. Local Docker displayed sizes in MB were API 402, ASR 834, web 323, PostgreSQL 420 and nginx 102.

Two single-stream English fixture trials with the same preloaded worker settings and 10.56 s clip gave first provisional 2.143 and 1.481 s, finalize-to-final 2.865 and 2.202 s. The first worker logged native 2.050 and 2.387 s. In the second trial worker elapsed times were 1.351 and 1.645 s with 4.068 and 4.931 process CPU seconds and peak 1,042,476 KiB. Native service remains material. Phase 17 warm medians were 4.495 and 5.058 s under different conditions. Overlapping checks, CPU clocks, thermals and host scheduling were uncontrolled. No causal conclusion or performance improvement claim. Frames were sent without microphone pacing. First partial under one second remains unmet and short final under three seconds needs physical paced evidence. No new load sweep.

## Remaining acceptance

Staging exercised actual HTTPS and WSS clients. Full browser flows used separate loopback servers. Public trust, continuous long-stream draining, real devices and audible output, manual accessibility, clean hosted execution, complete dependency provenance, independent security, durable off-host recovery, selective deletion reconciliation, representative 50-stream capacity, original latency, pilot availability and all remaining 13-17 criteria stay open. 18B needs separate authorization and infrastructure. Phase 19B is not ready. No owner credentials, private recordings, application database or model versions were changed.
