"""Synthetic Phase 5B infrastructure checks; no neural training or accuracy claims."""
import time
import threading
import os
import hashlib
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import models
from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.main import app
from app.services import adaptation
from app.services.adaptation_evaluation import EvaluationEvidence, PromotionPolicy, promotion_decision, record_test_evaluation
from test_audio_utils import valid_wav

init_db()
client = TestClient(app)


@pytest.fixture
def user(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "APP_ENV", "test")
    email = f"p5b-{uuid4().hex}@example.com"
    result = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert result.status_code == 200, result.text
    with SessionLocal() as db:
        uid = db.query(models.User).filter_by(email=email).one().id
    return {"Authorization": f"Bearer {result.json()['access_token']}"}, uid


def sample(headers, number, reference):
    sid = client.post("/api/v1/audio/sessions", json={"title": f"Session {number}"}, headers=headers).json()["id"]
    content = valid_wav()[:-2] + bytes([number, 0])
    upload = client.post(f"/api/v1/audio/sessions/{sid}/audio", content=content,
        headers={**headers, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    assert upload.status_code == 200, upload.text
    clip = client.post("/api/v1/calibration", headers=headers, json={"audio_id": upload.json()["audio_id"],
        "prompt_text": reference, "reference_text": reference, "storage_consent": True,
        "reference_confirmed": True, "training_consent": True})
    assert clip.status_code == 200, clip.text
    return clip.json()["id"]


def dataset(headers):
    ids = [sample(headers, i, phrase) for i, phrase in enumerate(("Please wait", "I need water", "Call my friend"), 1)]
    result = client.post("/api/v1/adaptation/datasets", headers=headers,
        json={"train": [ids[0]], "validation": [ids[1]], "final_test": [ids[2]]})
    assert result.status_code == 200, result.text
    return result.json(), ids


def config(data):
    return {"base": {"identity": "bohraanuj23/whisper-small-hindi", "revision": "fixture",
        "artifact_sha256": "a" * 64, "format": "native_safetensors", "license_status": "unverified"},
        "dataset_id": data["id"], "dataset_revision": data["revision"], "seed": 7}


def test_dataset_manifest_and_stale_consent(user):
    h, uid = user
    data, ids = dataset(h)
    eligibility = client.get("/api/v1/adaptation/eligibility", headers=h).json()
    assert eligibility["real_training_available"] is False
    assert eligibility["saved_training_permission_count"] == 3
    assert "not dataset eligibility" in eligibility["count_note"]
    with SessionLocal() as db:
        row = db.get(models.AdaptationDataset, data["id"])
        manifest = adaptation.verify_dataset(db, row)
        assert [r["split"] for r in manifest["samples"]] == ["train", "validation", "final_test"]
        assert len({r["audio_sha256"] for r in manifest["samples"]}) == 3
        assert manifest["samples"][0]["speaker_id"] != str(uid)
    response = client.patch(f"/api/v1/calibration/{ids[0]}/training-consent", headers=h, json={"granted": False})
    assert response.status_code == 200
    with SessionLocal() as db:
        with pytest.raises(Exception):
            adaptation.verify_dataset(db, db.get(models.AdaptationDataset, data["id"]))


def test_split_leakage_and_cross_user(user):
    h, _ = user
    a = sample(h, 4, "Same words")
    b = sample(h, 5, "Same words")
    c = sample(h, 6, "Other words")
    response = client.post("/api/v1/adaptation/datasets", headers=h,
        json={"train": [a], "validation": [b], "final_test": [c]})
    assert response.status_code == 409
    registered = client.post("/api/v1/auth/register", json={
        "email": f"other-{uuid4().hex}@example.com", "password": "password123"})
    assert registered.status_code == 200
    other_h = {"Authorization": f"Bearer {registered.json()['access_token']}"}
    response = client.post("/api/v1/adaptation/datasets", headers=other_h,
        json={"train": [a], "validation": [b], "final_test": [c]})
    assert response.status_code == 404


def test_test_trainer_lifecycle_and_activation_block(user):
    h, _ = user
    data, _ = dataset(h)
    created = client.post("/api/v1/adaptation/jobs", headers=h, json=config(data))
    assert created.status_code == 200, created.text
    jid = created.json()["id"]
    assert client.post(f"/api/v1/adaptation/jobs/{jid}/execute", headers=h).status_code == 200
    for _ in range(100):
        status = client.get(f"/api/v1/adaptation/jobs/{jid}", headers=h).json()
        if status["status"] not in {"queued", "running"}:
            break
        time.sleep(0.05)
    assert status["status"] == "completed_test_only", status
    assert status["completed_control_steps"] == 3
    assert client.post(f"/api/v1/adaptation/jobs/{jid}/execute", headers=h).status_code == 409
    listed = client.get("/api/v1/adaptation/models", headers=h).json()
    model = listed["models"][0]
    assert model["status"] == "test_only" and model["artifact_integrity"]
    assert client.post(f"/api/v1/adaptation/models/{model['id']}/activate", headers=h).status_code == 409
    assert client.delete(f"/api/v1/adaptation/models/{model['id']}", headers=h).status_code == 200
    assert client.get("/api/v1/adaptation/models", headers=h).json()["asr_fallback"] == "baseline"


def test_cancel_and_config_rejection(user):
    h, _ = user
    data, _ = dataset(h)
    bad = config(data)
    bad["trainer"] = "python.module.from.client"
    assert client.post("/api/v1/adaptation/jobs", headers=h, json=bad).status_code == 422
    created = client.post("/api/v1/adaptation/jobs", headers=h, json=config(data)).json()
    jid = created["id"]
    assert client.post(f"/api/v1/adaptation/jobs/{jid}/cancel", headers=h).json()["status"] == "cancelled"
    assert client.post(f"/api/v1/adaptation/jobs/{jid}/execute", headers=h).status_code == 409


def test_duplicate_recording(user):
    h, _ = user
    a = sample(h, 7, "First reference")
    b = sample(h, 8, "Second reference")
    c = sample(h, 9, "Third reference")
    with SessionLocal() as db:
        first = db.get(models.CalibrationClip, a)
        second = db.get(models.CalibrationClip, b)
        audio = db.get(models.AudioAsset, second.audio_id)
        source = db.get(models.AudioAsset, first.audio_id)
        # A copied recording with a matching checksum must be rejected even
        # when the source has a distinct database identifier.
        from pathlib import Path
        Path(audio.file_path).write_bytes(Path(source.file_path).read_bytes())
        second.checksum = first.checksum
        db.commit()
    duplicate = client.post("/api/v1/adaptation/datasets", headers=h,
        json={"train": [a], "validation": [b], "final_test": [c]})
    assert duplicate.status_code == 409


def test_manifest_tamper_and_revision_invalidation(user):
    h, _ = user
    data, ids = dataset(h)
    with SessionLocal() as db:
        row = db.get(models.AdaptationDataset, data["id"])
        path = adaptation._private_file(row.user_id, f"dataset-{row.revision}.json")
        path.write_text("{}", encoding="utf-8")
        with pytest.raises(Exception):
            adaptation.verify_dataset(db, row)
    assert client.post("/api/v1/adaptation/jobs", headers=h, json=config(data)).status_code == 409


def test_worker_timeout_and_partial_cleanup(user, monkeypatch):
    h, uid = user
    data, _ = dataset(h)
    body = {**config(data), "timeout_s": 1}
    created = client.post("/api/v1/adaptation/jobs", headers=h, json=body)
    assert created.status_code == 200
    jid = created.json()["id"]

    class StuckProcess:
        returncode = None
        def poll(self):
            return self.returncode
        def terminate(self):
            self.returncode = -15
        def kill(self):
            self.returncode = -9
        def wait(self, timeout=None):
            return self.returncode

    monkeypatch.setattr(adaptation.subprocess, "Popen", lambda *args, **kwargs: StuckProcess())
    adaptation.run_job(jid)
    with SessionLocal() as db:
        job = db.get(models.AdaptationJob, jid)
        assert job.status == "timed_out" and job.artifact_id is None
    assert not (adaptation._owner_dir(uid) / f"work-{jid}").exists()


def test_startup_marks_interrupted_job(user):
    h, uid = user
    data, _ = dataset(h)
    created = client.post("/api/v1/adaptation/jobs", headers=h, json=config(data)).json()
    with SessionLocal() as db:
        row = db.get(models.AdaptationJob, created["id"])
        row.status = "running"
        db.commit()
        assert adaptation.recover_interrupted(db) == 1
        db.refresh(row)
        assert row.status == "interrupted" and row.error_code == "PROCESS_INTERRUPTED"


def test_cancel_running_worker_cannot_publish(user):
    h, uid = user
    data, _ = dataset(h)
    body = {**config(data), "steps": 20}
    jid = client.post("/api/v1/adaptation/jobs", headers=h, json=body).json()["id"]
    worker = threading.Thread(target=adaptation.run_job, args=(jid,))
    worker.start()
    for _ in range(100):
        status = client.get(f"/api/v1/adaptation/jobs/{jid}", headers=h).json()["status"]
        if status == "running":
            break
        time.sleep(0.01)
    assert status == "running"
    assert client.post(f"/api/v1/adaptation/jobs/{jid}/cancel", headers=h).json()["status"] == "cancelled"
    worker.join(timeout=5)
    assert not worker.is_alive()
    with SessionLocal() as db:
        assert db.query(models.AdaptationModel).filter_by(job_id=jid).count() == 0
    assert not (adaptation._owner_dir(uid) / f"work-{jid}").exists()
    assert client.get(f"/api/v1/adaptation/jobs/{jid}", headers=h).json()["status"] == "cancelled"


def test_consent_withdrawal_during_execution_revokes_job(user):
    h, uid = user
    data, clips = dataset(h)
    jid = client.post("/api/v1/adaptation/jobs", headers=h,
        json={**config(data), "steps": 20}).json()["id"]
    worker = threading.Thread(target=adaptation.run_job, args=(jid,))
    worker.start()
    for _ in range(100):
        status = client.get(f"/api/v1/adaptation/jobs/{jid}", headers=h).json()["status"]
        if status == "running":
            break
        time.sleep(0.01)
    assert status == "running"
    revoked = client.patch(f"/api/v1/calibration/{clips[0]}/training-consent", headers=h,
        json={"granted": False})
    assert revoked.status_code == 200, revoked.text
    worker.join(timeout=5)
    assert not worker.is_alive()
    with SessionLocal() as db:
        job = db.get(models.AdaptationJob, jid)
        assert job.status == "revoked" and job.artifact_id is None
        assert db.query(models.AdaptationModel).filter_by(user_id=uid).count() == 0
    assert not (adaptation._owner_dir(uid) / f"dataset-{data['revision']}.json").exists()


def test_artifact_tamper_detected(user):
    h, uid = user
    data, _ = dataset(h)
    jid = client.post("/api/v1/adaptation/jobs", headers=h, json=config(data)).json()["id"]
    adaptation.run_job(jid)
    with SessionLocal() as db:
        model = db.query(models.AdaptationModel).filter_by(job_id=jid).one()
        assert adaptation.verify_artifact(model)
        path = adaptation._private_file(uid, model.storage_key)
        path.write_text("tampered", encoding="utf-8")
        assert not adaptation.verify_artifact(model)
    assert client.get("/api/v1/adaptation/models", headers=h).json()["models"][0]["artifact_integrity"] is False


def test_synthetic_evaluation_record_never_promotes(user):
    h, uid = user
    data, _ = dataset(h)
    jid = client.post("/api/v1/adaptation/jobs", headers=h, json=config(data)).json()["id"]
    adaptation.run_job(jid)
    with SessionLocal() as db:
        model = db.query(models.AdaptationModel).filter_by(job_id=jid).one()
        evidence = EvaluationEvidence(mode="synthetic_test", status="completed",
            baseline_model="synthetic-baseline", candidate_model_id=model.id,
            candidate_artifact_sha256=model.checksum, dataset_revision=model.dataset_revision,
            validation_split_sha256="b" * 64, final_split_sha256="c" * 64,
            metric_provenance="synthetic unit fixture only", baseline_validation_wer=0.5,
            candidate_validation_wer=0.1, baseline_final_wer=0.5,
            candidate_final_wer=0.1, validation_failures=0, final_failures=0)
        result = record_test_evaluation(db, user_id=uid, model_id=model.id,
            evidence=evidence, policy=PromotionPolicy())
        assert result == {"eligible": False, "reason": "artifact_not_real_candidate",
                          "decision_mode": "engineering_gate"}
        db.refresh(model)
        assert model.status == "test_only"
        assert model.evaluation["execution_mode"] == "synthetic_test"
        assert model.evaluation["warning"].startswith("Synthetic fixture")


def test_revocation_cleanup_failure_is_retryable(user, monkeypatch):
    h, uid = user
    data, _ = dataset(h)
    path = adaptation._private_file(uid, f"dataset-{data['revision']}.json")
    assert path.exists()
    original = adaptation._stop_user_processes
    def failed_cleanup(*args, **kwargs):
        raise OSError("synthetic cleanup interruption")
    monkeypatch.setattr(adaptation, "_stop_user_processes", failed_cleanup)
    with SessionLocal() as db:
        with pytest.raises(OSError):
            adaptation.revoke_user(db, uid)
        assert db.get(models.AdaptationDataset, data["id"]).status == "revoked"
    assert path.exists()  # unusable because the DB was invalidated first
    monkeypatch.setattr(adaptation, "_stop_user_processes", original)
    with SessionLocal() as db:
        adaptation.revoke_user(db, uid)
        adaptation.revoke_user(db, uid)
    assert not path.exists()


def test_revocation_refuses_unknown_private_file(user):
    h, uid = user
    data, _ = dataset(h)
    unknown = adaptation._owner_dir(uid) / "unrelated.txt"
    unknown.write_text("do not delete", encoding="utf-8")
    try:
        with SessionLocal() as db:
            with pytest.raises(Exception):
                adaptation.revoke_user(db, uid)
            assert db.get(models.AdaptationDataset, data["id"]).status == "revoked"
        assert unknown.read_text(encoding="utf-8") == "do not delete"
    finally:
        unknown.unlink(missing_ok=True)
        with SessionLocal() as db:
            adaptation.revoke_user(db, uid)


def test_job_owner_and_account_deletion(user):
    h, uid = user
    data, _ = dataset(h)
    created = client.post("/api/v1/adaptation/jobs", headers=h, json=config(data)).json()
    registered = client.post("/api/v1/auth/register", json={
        "email": f"other-{uuid4().hex}@example.com", "password": "password123"})
    other_h = {"Authorization": f"Bearer {registered.json()['access_token']}"}
    assert client.get(f"/api/v1/adaptation/jobs/{created['id']}", headers=other_h).status_code == 404
    assert client.post(f"/api/v1/adaptation/jobs/{created['id']}/cancel", headers=other_h).status_code == 404
    assert client.delete("/api/v1/account/data", headers=h).status_code == 200
    with SessionLocal() as db:
        assert db.query(models.AdaptationJob).filter_by(user_id=uid).count() == 0
        assert db.query(models.AdaptationDataset).filter_by(user_id=uid).count() == 0


def test_evaluation_fails_closed():
    digest = "a" * 64
    arguments = dict(policy=PromotionPolicy(), model_id=1, artifact_sha256=digest,
        dataset_revision=digest, artifact_class="real_candidate", consent_valid=True)
    assert not promotion_decision(evidence=None, **arguments)["eligible"]
    evidence = EvaluationEvidence(mode="synthetic_test", status="completed", baseline_model="baseline",
        candidate_model_id=1, candidate_artifact_sha256=digest, dataset_revision=digest,
        validation_split_sha256="b" * 64, final_split_sha256="c" * 64,
        metric_provenance="synthetic fixture", baseline_validation_wer=0.5,
        candidate_validation_wer=0.1, baseline_final_wer=0.5, candidate_final_wer=0.1,
        validation_failures=0, final_failures=0)
    assert promotion_decision(evidence=evidence, **arguments)["reason"] == "synthetic_evidence"
    assert not promotion_decision(evidence=evidence, **{**arguments, "artifact_class": "test_only"})["eligible"]
    assert not promotion_decision(evidence=evidence, **{**arguments, "consent_valid": False})["eligible"]
    # A synthetic fixture exercises gates that would apply to a future trusted
    # evaluator. There is no API route accepting this claim from a client.
    trusted_fixture = evidence.model_copy(update={"mode": "trusted_real"})
    assert promotion_decision(evidence=trusted_fixture,
        **{**arguments, "dataset_revision": "d" * 64})["reason"] == "artifact_or_dataset_revision_mismatch"
    assert promotion_decision(evidence=trusted_fixture,
        **{**arguments, "artifact_sha256": "d" * 64})["reason"] == "artifact_or_dataset_revision_mismatch"
    regressed = trusted_fixture.model_copy(update={"candidate_validation_wer": 0.9})
    assert promotion_decision(evidence=regressed, **arguments)["reason"] == "validation_regression"
    failed = trusted_fixture.model_copy(update={"final_failures": 1})
    assert promotion_decision(evidence=failed, **arguments)["reason"] == "evaluation_failures"
    overlap = trusted_fixture.model_copy(update={"final_split_sha256": "b" * 64})
    assert promotion_decision(evidence=overlap, **arguments)["reason"] == "evaluation_split_overlap"


def test_checkpoint_classification():
    from app.services.adaptation import Checkpoint, checkpoint_compatibility
    candidate = Checkpoint(identity="local/whisper", revision="r1", artifact_sha256="a" * 64,
        format="ctranslate2", license_status="verified", trainer_compatible=False)
    assert not checkpoint_compatibility(candidate, real_training=False)["trainable"]
    with pytest.raises(Exception):
        checkpoint_compatibility(candidate, real_training=True)


def test_trusted_checkpoint_record_integrity_and_resources(tmp_path):
    from app.services.adaptation import Checkpoint, TrustedCheckpointRecord, validate_checkpoint_record
    artifact = tmp_path / "inference.bin"
    artifact.write_bytes(b"synthetic metadata fixture; not weights")
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    requested = Checkpoint(identity="fixture/ct2", revision="r1", artifact_sha256=digest,
        format="ctranslate2", license_status="verified", trainer_compatible=False,
        runtime_compatible=True)
    record = TrustedCheckpointRecord(identity=requested.identity, revision=requested.revision,
        artifact_sha256=digest, format=requested.format, license_status=requested.license_status,
        trainer_compatible=False, runtime_compatible=True, path=artifact,
        required_memory_mb=64, required_disk_mb=1)
    checked = validate_checkpoint_record(requested, record, allowed_root=tmp_path,
        trainer="deterministic_test", memory_mb=64, disk_mb=1, real_training=False)
    assert checked["trainable"] is False and checked["runtime_compatible"] is True
    with pytest.raises(Exception):
        validate_checkpoint_record(requested, record, allowed_root=tmp_path,
            trainer="future_whisper_trainer", memory_mb=64, disk_mb=1, real_training=True)
    with pytest.raises(Exception):
        validate_checkpoint_record(requested, record, allowed_root=tmp_path,
            trainer="deterministic_test", memory_mb=1, disk_mb=1, real_training=False)
    artifact.write_bytes(b"tampered")
    with pytest.raises(Exception):
        validate_checkpoint_record(requested, record, allowed_root=tmp_path,
            trainer="deterministic_test", memory_mb=64, disk_mb=1, real_training=False)


@pytest.mark.skipif(os.name != "nt", reason="Windows short-path alias only")
def test_private_root_accepts_windows_short_path_alias(monkeypatch, tmp_path):
    from ctypes import create_unicode_buffer, windll
    long_path = str(tmp_path)
    buffer = create_unicode_buffer(4096)
    length = windll.kernel32.GetShortPathNameW(long_path, buffer, len(buffer))
    if not length or buffer.value == long_path:
        pytest.skip("8.3 alias unavailable")
    monkeypatch.setattr(settings, "STORAGE_DIR", buffer.value)
    assert adaptation.private_root() == (Path(long_path) / "adaptation").resolve()
