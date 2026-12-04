# Legacy audio consent remediation procedure

Initial finding: 2026-12-03. Constrained dry-run and authorized execution: 2026-12-04. No recording contents were opened.

## Restricted database-only safety backup — retention decision pending

Purpose: a short rollback and independent comparison point for the **already authorized** 14-record remediation. Exact location: `C:\Users\RITESH YADAV\AppData\Local\Temp\secondvoice-remediation-20261204.db` (139,264 bytes, last modified 2026-12-04). It contains **no copied audio bytes**, but does contain sensitive user/transcript metadata and 14 historical paths to the deleted files. Read-only inspection on 2026-12-04 found SQLite integrity `ok`, 5 users, 21 transcripts, 14 false-consent path references and **0 existing files at those referenced paths**. Do not print paths or transcript values in logs.

The backup's inherited ACL initially allowed additional sandbox groups. The ACL was restricted on 2026-12-04 to explicit FullControl entries for the owner account, Windows SYSTEM and Administrators only; a read-back verified exactly these three entries and no inheritance. Keep it local and out of Git, exports and shared backups. Its presence in the OS Temp directory does not itself establish an expiration policy or guarantee that another backup system has not copied it.

**Proposed retention:** 30 calendar days from remediation, expiring **2027-01-03**, unless the owner identifies a documented legal/recovery need for a shorter or longer period. This is a proposal requiring owner decision; no automatic deletion is configured and the file was **not** deleted. On owner approval at expiry: stop any restore operation, confirm the active database is healthy and the comparison is no longer needed, verify the exact resolved path and file identity, delete that one database file with `Remove-Item -LiteralPath`, verify `Test-Path` is false, and record the timestamp without private contents. Do not remove a directory, volume, or other backup. The owner must separately review any OS backups, replicas and exports; deletion of this copy does not prove those are gone.

After that explicit owner decision, an operator can use this **single-file** PowerShell step; it deliberately rejects a directory or reparse point and must not be generalized to wildcards or recursive deletion:

```powershell
$backup = 'C:\Users\RITESH YADAV\AppData\Local\Temp\secondvoice-remediation-20261204.db'
$item = Get-Item -LiteralPath $backup -Force
if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $item.FullName -ne $backup) { throw 'Unexpected backup target' }
Remove-Item -LiteralPath $backup
if (Test-Path -LiteralPath $backup) { throw 'Backup still present' }
```

**Restore rule:** Never restore this backup over a live operational database. Stop the app and restore only into a quarantined, access-restricted database without mounted audio storage or provider access. Check integrity and false-consent references first. The new application startup check rejects any database with non-consented original or derivative file references before serving traffic, so a direct restore of this legacy copy fails closed. Run the reviewed remediation inventory and, with proper scope authorization, clear unauthorized references in quarantine; independently verify zero such references and migration revision before promotion. A database administrator able to bypass the app still needs this operating procedure; backup/restore automation and external replicas are not independently verified.

## Authorized execution and independent verification, 2026-12-04

The owner explicitly authorized execution for the 14 identified non-consented records in the preceding task. The utility was run with the reviewed fingerprint `1f8acc1768039872`, explicit IDs 1–14, `backend/secondvoice.db`, storage root `C:\data\audio`, and `secondvoice.db` as a protected cross-reference database. It created a **database-only** safety backup in the operator's restricted local Temp directory (`secondvoice-remediation-20261204.db`); it did not copy audio. This backup contains private transcript and account metadata and needs an owner-defined expiry and access review. Do not commit or distribute it.

Execution returned **completed IDs 1–14; failures 0; verified true**. A separate read-only comparison against the database backup confirmed **14 deleted files and cleared paths**, **0** false-consent rows with paths remaining, **0** failed IDs, and unchanged counts of **5 users** and **21 transcripts**. The utility rechecked database integrity and foreign keys. Unrelated files, users, transcripts, databases, and Docker volumes were not deleted. The 754 other files in the storage root stayed outside scope. No known shared reference or linked derivative was found; unknown external backups, replicas or exports were not inspected. The active-storage privacy finding for these 14 rows is closed; backup expiration and independent environment inventories remain open operational work.

## Reviewed dry-run, 2026-12-04

Utility: `backend/scripts/remediate_unconsented_audio.py` (default read-only). The source is `backend/secondvoice.db`; `secondvoice.db` was scanned separately to protect cross-database references. Database integrity and foreign-key checks passed. Fourteen false-consent rows (audio IDs **1–14**) each resolve through a session to one existing **8-byte** file under the configured audio directory. This older database has no `audio_derivatives` table; no linked derivative rows exist. Each target file has one hardlink and no shared reference in either SQLite database. The storage directory contains **768** files; the other **754** are outside this deletion scope. Filename-related unreferenced derivative candidates: **0**. No recording bytes or transcript text were read. The 8-byte size is metadata only and does not establish audio content.

| Audio row | Session row | File reference (path hash prefix) | Planned change |
|---:|---:|---|---|
| 1 | 1 | `03afc6be32f5b3ab` | Remove this file; clear this row's path |
| 2 | 2 | `ea7cb2fe2b225637` | Same |
| 3 | 4 | `db385c1670fd53cd` | Same |
| 4 | 5 | `d69b5f9e1a99b1a9` | Same |
| 5 | 7 | `6790be7850ecce48` | Same |
| 6 | 8 | `4eb56f55cd0f353b` | Same |
| 7 | 10 | `00a48fde462f840e` | Same |
| 8 | 11 | `8a779c796fa2f94f` | Same |
| 9 | 13 | `078ff6ccff3f7f98` | Same |
| 10 | 14 | `2277f24f103fdda1` | Same |
| 11 | 16 | `7e9176d89e1f14eb` | Same |
| 12 | 17 | `6f7fec9b6e74aa68` | Same |
| 13 | 19 | `875a50c31ecd01d5` | Same |
| 14 | 20 | `25ad3b4128c4b807` | Same |

The dry-run fingerprint with the second database protected is `1f8acc1768039872`. Execution rechecks this fingerprint, exact IDs, database consistency, safe root, path type, hardlinks and all known database references before each deletion. It makes a database-only backup and commits one record at a time; a failed file operation leaves that row for a fresh dry-run/retry. No unrelated file, user, transcript, database or volume is in scope. Synthetic utility tests: **4 passed, 1 Windows symlink test skipped** because creating a symlink requires a privilege unavailable on this runner.

## Finding

A read-only scan before execution found **14** `audio_assets` rows with `consent_stored=0`, nonempty `file_path`, and 14 existing files. The root `secondvoice.db` had zero such rows. These counts identified suspect retained audio, not proof of each person's historical consent choice. The API returned 410 and the retention worker intentionally skipped them. Authorized execution later removed the 14 files and cleared their paths as recorded above.

## Procedure reviewed before execution and for other environments

1. Identify the database and storage directory for each environment. Restrict the inventory to authorized operators; collect row ID, session/user owner ID, consent flag, path, derivative IDs, creation/retention dates and file existence. Do not copy audio content or paths into public logs.
2. Check whether a verifiable, explicit, unrevoked storage-consent record exists outside the false flag. If none exists, treat retention as unauthorized. Ask the data controller/owner for a documented disposition and notification/backup policy before deleting historical user files.
3. Take an access-restricted database backup and record its deletion expiry; do not create an unrestricted audio backup. Test a dry-run manifest first. For every approved row, remove original and derivative files, verify removal, clear paths, set `consent_stored=false`, and mark derivatives revoked/remediated in one controlled maintenance operation. Preserve transcripts, confirmation events and other evidence unless the owner requests broader deletion. Record failed file removals for retry; do not report a successful revocation when files remain.
4. Recheck the false-consent/nonempty-path inventory and private storage for orphan files. Reconcile backups, replicas and exports under the approved retention policy. Record counts and an audit event without transcript or audio content. Obtain sign-off before marking the privacy finding closed.

No automatic migration or background task deleted these historical files. The live revocation API applies to newly consented recordings and does not silently reinterpret legacy rows. The same inventory and approval process is required before acting in another environment.
