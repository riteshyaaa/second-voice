# ADR 0002: Consent controls durable audio; request audio stays transient

Status: accepted for Phase 0 correction, 2026-12-03. Phase 1 has not started.

## Evidence and decision

The old raw upload endpoint wrote to private storage without a storage-consent input while `AudioAsset.consent_stored` defaulted to false. The old multipart transcription endpoint also called `save_audio` and committed the asset with that false default. The browser used the raw endpoint even when the user had not asked to keep a recording. Typed communication uploaded a fabricated one-byte WAV. TTS also left generated files on disk regardless of recording consent.

The raw upload now requires an explicit `X-Audio-Storage-Consent: true` header, records true, and removes the file if analysis or database work fails. The communication UI defaults to request-only `/transcription/file`; it can opt into the durable route per recording. Request-only processing may use the framework's multipart spool and in-memory audio during a request, but closes the upload, keeps no private-storage file, and commits only transcript/evidence plus a pathless audio metadata row on success. Manual typing creates a pathless metadata row. Cloud ASR, reconstruction and TTS need separate per-request permission. A storage-revocation endpoint removes the original and derivatives while preserving transcript/approval history. A retention task removes expired, consented originals and derivatives. TTS response audio is returned from a temporary file and then removed; browser fallback speaks server-confirmed text only.

The no-schema-change contract preserves existing transcript foreign keys and old API paths. `consent_stored=false` now means no *retained recording*; it does not mean no transcript or metadata. Existing false-consent rows with files are denied by API access and excluded from automatic cleanup pending an authorized review. See [remediation](../audio-consent-remediation.md).

## Consequences and limits

The server can still temporarily spool multipart bytes before the route's 15 MB read limit. The path is closed on success, failure and cancellation, but hostile multipart admission needs a pre-parser bound. Existing legacy files require an owner-approved decision. Cloud permissions are request-scoped; this is separate from storage, training, personalization and future voice banking. This correction does not validate any live AI provider or establish physical-microphone usability.

PostgreSQL startup also now fails when Alembic cannot migrate; it never creates tables and stamps head to mask an error. This minimal Phase 0 change was required to trust the isolated migration baseline. SQLite remains a test/local `create_all` path pending an explicit migration policy.

## 2026-12-04 follow-up

The owner authorized the reviewed 14-file historical remediation. The exact set was deleted with zero failures, paths were cleared and a database-only backup comparison independently verified users/transcripts were preserved. See the [execution record](../audio-consent-remediation.md). App-layer middleware now caps streamed request bytes, multipart admission, concurrent uploads and processing time before parser spooling; audio decoding is duration/time bounded. A reverse proxy still needs matching limits, and Starlette parser advisories require a compatible upgrade. Account deletion now explicitly removes the user's active rows/files and identity with cross-user and partial-failure tests. These corrections preserve the transient-versus-stored consent decision above. The physical-device, live-provider, accessibility, backup-policy and framework-security gates remain open.

Further Phase 0 closure on the same date upgraded FastAPI/Starlette to patched compatible versions, verified a separate clean backend install and 162-pass regression, and added an API startup integrity check for restored false-consent original/derivative references. This check refuses service rather than deleting data or claiming a valid restore. The database-only historical backup remains restricted but still contains 14 old references; owner-approved expiry and quarantined restore procedure are documented in the remediation record. Live-provider and physical-device evidence remains open. ADR 0003 proposes, but does not enact, a separate engineering readiness gate.
