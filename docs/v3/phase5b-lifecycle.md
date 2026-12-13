# Phase 5B lifecycle and operator notes

**2026-12-12 | Phase 13 update.** PostgreSQL uses durable explicit dispatch, 20-second leases, monotonic attempt fencing and bounded retries for synthetic jobs. SQLite retains the earlier local-only path. No real adaptation or promotion enabled. [Evidence and reproduction](phase13-results.md).

This is a **test-only** infrastructure path. It never trains a neural model and cannot change speech recognition. The Phase 4 provider remains the baseline. Dataset manifests contain private reference transcripts; keep the configured `STORAGE_DIR` private, outside the checkout, with retention and backup controls.

## Dataset and job

An authenticated owner submits three explicit lists of calibration clip IDs to `POST /api/v1/adaptation/datasets`: `train`, `validation`, and `final_test`. Each split needs at least one confirmed, separately training-consented retained original. The server checks checksum and retention, rejects duplicate recordings and cross-split session or normalized-utterance overlap, assigns an HMAC pseudonym, and writes a canonical JSON manifest. The manifest revision is its SHA-256. References are never returned in the response. Consent or source changes invalidate it. Final-test clips never enter the worker; the worker receives no clips at all.

The owner creates a job with a versioned `TrainingConfig`. Only `deterministic_test`, `test_only`, `synthetic_control`, and `server_private` are accepted. `base` is metadata, not a client-selected path. A snapshot and its SHA-256 are persisted. In development/test only, `POST /jobs/{id}/execute` launches the fixed worker. It writes actual step counts and a synthetic JSON artifact. The parent checks status, deadline, dataset and output before committing a model version. A cancelled, revoked or stale process cannot commit success. The `running` partial unique index and local launch lock limit concurrent work. Startup invalidates interrupted jobs; it does not resume them.

Owner-scoped job status, cancellation and model history are available in every environment. Production rejects dataset/job creation and test execution. `GET /eligibility` always says real training unavailable. Model activation and rollback return an unavailable error. `POST /models/deactivate` selects baseline; model deletion marks the record first and retries unlink on repeated calls. There is no real active model in 5B.

## Reproduce the test trainer

Use a disposable private account and storage path. Obtain three consented calibration clips from separate sessions with distinct phrases. In a development or test backend, POST their IDs to `/api/v1/adaptation/datasets`, then POST `/api/v1/adaptation/jobs` with a configuration shaped as follows. Replace IDs and revision with the response and use an actual base metadata record only when validating a real checkpoint later. This example's fixture checksum is **not** an admitted model artifact.

```json
{
  "schema_version": 1,
  "trainer": "deterministic_test",
  "execution_mode": "test_only",
  "base": {"identity": "fixture/whisper", "revision": "fixture", "artifact_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "format": "native_safetensors", "license_status": "unverified", "trainer_compatible": false, "runtime_compatible": false},
  "dataset_id": 1,
  "dataset_revision": "<64-character revision from dataset response>",
  "method": "synthetic_control", "seed": 7, "device": "cpu", "steps": 3,
  "output_artifact_location": "server_private", "evaluation": "none"
}
```

Call `/jobs/{id}/execute`, poll `/jobs/{id}`, then inspect `/models`. The completed status is `completed_test_only`; the artifact format is `synthetic_json`, and `real_inference_eligible` is false. The fixture base is intentionally unverified and is acceptable only because the worker performs no model training or loading. The test worker never outputs accuracy, WER or weights.

Existing SQLite databases require the explicit `backend/scripts/migrate_phase5b_sqlite.py --database <private.db>` after stopping the app and making a private backup. PostgreSQL uses `alembic upgrade head`. A new test SQLite database uses `create_all` as before.

## Consent and cleanup

Withdrawing one clip's training consent conservatively revokes all existing owner datasets, jobs and models. Storage revocation or retention expiry invalidates dependent Phase 5B records in the same database transaction as the source update, then removes private derived files. Account deletion invalidates and removes Phase 5B files and rows before deleting the account. If unlink fails, the invalid state remains and cleanup can be retried. This covers active storage; existing backup and replica expiry policy remains a Gate C issue.

## Registry and evaluation gate

The registry's only creatable 5B status is `test_only`; `deleted` and `revoked` are terminal for use. Future states `real_candidate`, `evaluated`, `eligible`, `active`, `rejected` and `deactivated` are reserved for trusted 5C workflows. No endpoint can set these states today. The evaluation contract checks real provenance, model/dataset revisions, distinct validation/final partitions, failure accounting and declared regression policy. An internal test helper can persist a clearly labelled synthetic evaluation decision in the model's evaluation field while leaving status `test_only`. A trusted evaluator and a real model artifact must be implemented and verified in Phase 5C before activation is possible.
