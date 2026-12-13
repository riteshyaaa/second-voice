# Final local regression and security review · 2026-12-13

**14 December 2026 | Sanitized candidate.** Full pytest from a clean staged export without SV_BENCH_ROOT or recordings passed 382 tests with two Windows symlink skips and two warnings in 140.96 s. The two additional checks cover missing inputs, synthetic WAV lookup, path refusal and tampering. Selected Ruff checks passed. Independently matched the private manifest and all 16 clip hashes. No new inference, browser, Docker, coverage or image scan claim.

**Historical evidence.** The 27- and 37-file ZIP checks below describe earlier internal packages. [Publication remediation](publication.md) supersedes those handoff instructions.

**Scope.** Disposable local Git clone at e5af6d0 without owner changes, .env, weights or databases. Fresh venv and npm install using available caches. Windows Python 3.13.0, Node 24.21.0, Linux Docker 29.9.2. Applied the two reviewed browser harness changes to that clone for the final run. [Commands](setup.md) and [CI flags](../ci-cd.md). No hosted execution.

|Check|Observed result|
|---|---|
|Backend|requirements-ci install and pip check clean. Selected Ruff checks passed. Full scripts.phase17_coverage ran 360 passes, two Windows symlink privilege skips, two warnings in 79.41 s. Includes consent, authorization, speech and deletion regressions. Prior 19A count of 380 included local tests absent from Git.|
|PostgreSQL|scripts.phase17_postgres exited zero. Fresh migrations through 0018_speech, interrupted upgrade and lock checks, data preservation, replay, duplicate speech, in-flight revocation and interrupted deletion retry.|
|Frontend|npm ci, TypeScript noEmit, 57 Vitest cases across 12 files and Next production build passed. React 18 support warning. Chrome with Playwright Core 1.56.1 passed 0-gate-a, 8, 9, 10 and 11 after correction. Screenshots captured locally with a synthetic account in a disposable copy of the Phase 10 flow.|
|Coverage|Full unit context plus Vitest V8. scripts.quality development exit 0. **Strict exit 1**, 37 critical modules below 90% on statements or applicable branches, zero missing. [Table](coverage.md). Integrated and browser hits cannot substitute.|
|TLS and model|All four files matched check_bundle. Existing hardened h26 API, web and worker with pg16-18a1 and edge-18a1. scripts.stage h26 --exercise exited 0. Secure cookie, logout replay denial across replicas, provisional and final WSS, timestamps, original equality, rejection of unknown approval, exact edited speech authorization, cross-account denial and remote cancellation passed.|
|Recovery|Encrypted local snapshot, withdrawal and deletion, tamper rejection, isolated restore with matching fixture and purge passed. Killed worker lost readiness, restarted and completed real batch inference. Project volumes and networks torn down. [Timing](benchmarks.md).|
|Reused evidence|[18A](../phase18-results.md) no-cache builds of five targets, broken candidate rollback, Python lock audits and image findings. Compared local Docker archive configuration digests to [after entries](../phase18-image-evidence.json). No fresh image builds, vulnerability DB refresh, rollback, DB outage or large load rerun. No guarantee of identical rebuilds.|

## Release integrity checkpoint · 13 December 2026

**380 passed, two skipped, two warnings in 183.06 s** with the full coverage runner. Both skips required Windows symlink privileges (Phase 15 and remediation). Selected Ruff checks passed. Development coverage passed, strict coverage failed again for 37 modules with zero missing. The refreshed table records one fewer covered branch in frontend lib/api.ts (70/150 versus 71/150 earlier). No application code changed. The cause of that single-branch variation was not isolated.

The Phase 19A run included two untracked test modules. On the same environment, `python -m pytest --collect-only -q` in backend collected 362 IDs at e5af6d0 and 382 in the preview. Comparing the IDs retained all 362. The only additions were 19 cases in [test_phase5b.py](../../../backend/tests/test_phase5b.py) and one in [test_phase5b_migration.py](../../../backend/tests/test_phase5b_migration.py). The latter imports the [SQLite helper](../../../backend/scripts/migrate_phase5b_sqlite.py). The difference arose from files missing in Git. Neither test filtering nor a change in the collection rules accounts for it.

The disposable clone used fresh dependency installations and only the reviewed code changes. All 57 frontend tests, TypeScript, production build and five browser programs passed. The earlier staging and image results remain dated evidence. The checkpoint did not start services outside the disposable browser tests or repeat inference benchmarks.

The original 27-file ZIP lacked the historical tests. The updated 37-file overlay includes the reviewed Phase 5B status corrections and historical tools. Its files plus e5af6d0 reproduce the preview source tree. Both ZIPs were checked for path membership, duplicate names, symlinks, encryption, CRC failures, unexpected binary content and common credential patterns. Only the two reviewed screenshots are binary. Synthetic test credentials do not grant access to a live service. The earlier Trivy scan applies to the initial package. Docker was unavailable for a fresh Trivy scan at this checkpoint.

## Integration finding

The original Phase 11 browser test failed twice at offline /board navigation, reaching /login despite page offline emulation. Worker network behavior made that simulation unreliable. [Runner](../../../backend/scripts/phase17_browser.py) now stops only its own loopback Next process and restarts it on the [test's signal](../../../frontend/tests/phase11-browser.cjs). Original fallback, reconnect and no-upload assertions remain. The test passed with the origin actually down. No critical local demo blocker remains under the stated prerequisites. Real devices and arbitrary browser network transitions remain unverified.

## Security and privacy

- Production npm audit reported zero. Prior 18A pip-audit found no advisories across 54 locked entries. [Trivy inventory](../phase18-vulnerabilities.csv) and [triage](../container-security.md) still block release with 11 unique high IDs, 94 high package matches across API and worker, zero critical in that scan. No waiver or assurance against newer findings.
- Keep secure staging cookies separate from local development credentials. Validate speaker control, ownership, edit invalidation and cancellation before output. Local drills do not settle independent review, live processor consent, owner backup expiry, selective restore or deletion across replicas. [Threat model](../security-threat-model.md) and [Phase 14](../phase14-results.md).
- Reviewed tracked file names and sanitized source for accidental inclusion. Pinned Trivy source secret scan exited zero on the extracted Git archive with the preview changes. Only archived benchmark WAVs expected. No model, owner DB or private backup needed in source. Secret scanning cannot certify Git history, ignored material or external storage.

## Repository review

The separate lifecycle fixture supports Phase 15 independently. The final checkpoint also includes the Phase 5B tests themselves, their SQLite helper, the historical 5B report, lifecycle, prerequisites and ADR 0009, and the Phase 7 probes and benchmark Dockerfile referenced in earlier reports. Earlier Compose, SQLite and benchmark paths serve distinct historical or development purposes. Use the staging overlay for TLS and rebuild the web image for its own origin.

Preserved unrelated drafts, generated Next declarations, debug scripts, caches and private assets. Ignore only specific local cache and test output paths. The new package links to tracked sources or its own files. See [next steps](next.md) for closure.
