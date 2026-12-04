# Prioritized technical debt

See [audit](repository-audit.md) for Phase 0 evidence and [ADR 0004](decisions/0004-phase1-boundaries-errors-transactions.md) for Phase 1 dispositions. Phase 1 engineering acceptance is verified under Gate A; this register does not authorize public release.

| Priority | Debt | Owner phase | Completion evidence |
|---|---|---|---|
| Critical, corrected for new requests | Browser fallback used mutable edit text after confirmation | 0 safety triage / 6 | Chromium synthetic-input edit/reject/confirm spy passed; physical device speech and manual accessibility remain |
| Critical, active local data corrected | Audio persisted with false storage-consent flag | 0 privacy triage / 14 | New storage paths tested; owner-authorized 14-file remediation and independent row/file check passed. Backup/replica inventories and expiry remain |
| High, corrected in Phase 0 | PostgreSQL startup could create tables and stamp head after migration failure | 0 prerequisite / 1 | Isolated invalid-revision startup exited 1; revision/table count unchanged; fresh/upgrade migrations passed |
| High, active-storage fix verified | Account wipe left user and dependent data | 0 / 14 | Owner-scoped rows/files, cross-user isolation, partial failure retry and revoked token tests passed; backups/replicas remain |
| High, partially corrected | Misleading calibration, adaptation, retention and landing claims | 0 / 10, 14, 20 | Inactive settings controls and false calibration completion removed; audit remaining voice/acoustic claims with users |
| High | Insecure production defaults and long-lived localStorage token | 14, 18 | Fail-closed production config, session strategy and security checks |
| High, app-layer fix verified | Multipart admission and audio duration/decoder work were unbounded | 0 / 2, 14 | Pre-parser actual-body cap, count/duration/decode/concurrency/time limits and focused tests passed; proxy limits and Starlette patch remain |
| Critical package findings corrected in development | Old Next/PostCSS and Starlette parser/FileResponse advisories | 0 Gate A / 14, 18 Gate C | Next 16.5.0, direct/nested PostCSS 8.5.34/8.5.23, FastAPI 0.165.1/Starlette 1.10.0; clean scans show zero production npm and zero Starlette findings; updated Linux images and authenticated Next 16 browser flow passed isolated smoke |
| High, operational | Database-only remediation backup, external replicas/exports and account-deletion backups need expiry policy | 0 / 14, 16 | Current copy ACL restricted and restore startup fails closed; owner decision on proposed 2027-01-03 expiry, then exact-file deletion and external copy reconciliation |
| High, research-only deployment blocker | Optional inference service pins Torch 2.7.0 with 16 scanner records; upstream model/weights compatibility and license unverified | 3–5, 14 | Default Compose omits inference via `research` profile; do not enable in staging/public until compatible patched Torch/torchaudio pair and model security/license checks pass |
| Medium, security follow-up | `python-jose`/`ecdsa` findings and Vitest/Vite development-tool advisories remain | 14, 18 | Maintain HS256 symmetric-key restriction and loopback-only dev servers; assess maintained JWT replacement and upgrade/test dev tools before public release CI |
| Medium | Language list exceeds measured support | 8 | Per-language evaluation and transparent unsupported response |
| Medium | Single-process rate limits; no durable jobs/metrics | 13, 16 | Multi-replica/load and restart evidence |
| Medium | Dated CLARIS vocoder availability assertion | 3, 4 | Current official checkpoint/license/compatibility review |
| Low | Historical test counts and schema diagram drift | 0, 20 | Dated v3 links and updated public summary |
| Medium, Phase 1 disposition | Account deletion and storage revocation unlink files before DB commit; commit failure may leave references to missing media | 13–14, 16 | Design a durable private file/DB reconciliation protocol with crash tests before multi-worker/public release; current failures return error and rows remain retryable, never a success claim |
| Medium, Phase 1 disposition | Restoration job may remain `running` after process interruption even when a consented derivative was committed | 13, 15 | Stale-job reconciliation with owner-scoped retry and process restart evidence; no completed waveform or speech claim |
| Medium, Phase 1 observation | Development navigation hydration warning in authenticated Chromium run | 10, 17 | Reproduce and remove server/client render mismatch, then browser/accessibility regression |
| Medium, Phase 1 boundary | Meta ASR/reconstruction timeout is configured, while other speech providers retain existing local timeouts | 13, 16 | Unified provider timeout/status policy with live-provider failure and shutdown tests |

Phase 1 engineering acceptance was verified on 2026-12-04; the historical sequence paragraph below describes the earlier Gate A prerequisite and does not override this status.

Sequence: accepted ADR 0003 opens Phase 1 after verified Phase 0 **Gate A**. AI effectiveness evidence remains **Gate B** in Phases 3–6/8/17/19. Physical-device/provider/manual accessibility, backup decisions, deployment security and operational proof remain **Gate C** in Phases 7/9–10/13–14/16–20. The pending backup expiry was not approved or executed. No debt item is `VERIFIED` by a passing unrelated suite.
