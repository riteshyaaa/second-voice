"""Phase 5A engineering fixtures. No acoustic training/effectiveness evidence."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from app import models
from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.main import app
from app.services import personalization_service as ps, reconstruction_service, audio_service
from test_audio_utils import valid_wav

init_db()
client = TestClient(app)


@pytest.fixture
def owner(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "META_API_KEY", "")
    email = f"p5-{uuid4().hex}@example.com"
    result = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert result.status_code == 200, result.text
    with SessionLocal() as db:
        uid = db.query(models.User).filter_by(email=email).one().id
    return {"Authorization": f"Bearer {result.json()['access_token']}"}, uid


def recording(headers):
    session = client.post("/api/v1/audio/sessions", json={"title": "Calibration fixture"}, headers=headers).json()["id"]
    result = client.post(f"/api/v1/audio/sessions/{session}/audio", content=valid_wav(),
        headers={**headers, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    assert result.status_code == 200, result.text
    return session, result.json()["audio_id"]


def calibration(headers, aid, **extra):
    return client.post("/api/v1/calibration", headers=headers, json={
        "audio_id": aid, "prompt_text": "Please wait", "reference_text": "Please wait for me",
        "storage_consent": True, "reference_confirmed": True, **extra})


def test_demo_local_without_cloud_permission(owner, monkeypatch):
    h, _ = owner
    monkeypatch.setattr(settings, "META_API_KEY", "fixture-only-not-a-credential")
    async def prohibited(*args, **kwargs):
        pytest.fail("Unconsented demo contacted provider")
    monkeypatch.setattr(reconstruction_service, "suggest", prohibited)
    response = client.post("/api/v1/evaluation/pipeline-demo", headers=h, json={"transcript": "please wait"})
    assert response.status_code == 200, response.text
    assert response.json()["personalized"]["provider"] == "local-context-rules"


def test_demo_cloud_requires_separate_private_context_permission(owner, monkeypatch):
    h, _ = owner
    client.post("/api/v1/vocabulary", headers=h, json={"term": "Aarav"})
    monkeypatch.setattr(settings, "META_API_KEY", "fixture-only-not-a-credential")
    seen = []
    async def fake(text, vocab, *args):
        seen.append(vocab)
        return {**reconstruction_service.rules_only_suggestion(text, vocab), "provider": "fake"}, None
    monkeypatch.setattr(reconstruction_service, "suggest", fake)
    request = {"transcript": "Aarav needs help", "allow_external_processing": True}
    assert client.post("/api/v1/evaluation/pipeline-demo", headers=h, json=request).status_code == 200
    assert seen[-1] == {}
    client.patch("/api/v1/preferences", headers=h, json={"cloud_personalization": True})
    client.post("/api/v1/evaluation/pipeline-demo", headers=h, json=request)
    assert "aarav" in seen[-1]


def test_cloud_clarification_excludes_saved_local_context(owner, monkeypatch):
    from app.api import reconstruction
    h, _ = owner
    client.post("/api/v1/personalization/corrections", headers=h, json={
        "original_text": "Call Arav", "corrected_text": "Call Aarav", "confirmed": True})
    client.post("/api/v1/personalization/corrections", headers=h, json={
        "original_text": "Arav", "corrected_text": "Aarav", "confirmed": True})
    sid, _ = recording(h)
    transcript = client.post("/api/v1/transcription/manual", headers=h,
        params={"session_id": sid, "manual_transcript": "Arav"}).json()["transcript_id"]
    suggestion = client.post("/api/v1/reconstruction", headers=h,
        json={"transcript_id": transcript}).json()
    assert "Aarav" in suggestion["proposed_text"]
    captured = []
    async def fake_resolve(original, candidates, history):
        captured.append((original, candidates, history))
        return {"ranked": [], "contradiction": ""}, type("S", (), {"name": "fake"})()
    monkeypatch.setattr(reconstruction.muse_wonder_service, "resolve", fake_resolve)
    monkeypatch.setattr(settings, "META_API_KEY", "fixture-only-not-a-credential")
    result = client.post(f"/api/v1/reconstruction/clarify/{suggestion['suggestion_id']}",
        headers=h, params={"allow_external_processing": True})
    assert result.status_code == 200, result.text
    assert len(captured) == 1
    original, candidates, history = captured[0]
    assert original == "Arav" and history == []
    assert candidates and all("Aarav" not in candidate for candidate in candidates)


def test_bounded_approved_relevant_context_and_opt_out(owner):
    h, uid = owner
    with SessionLocal() as db:
        for i in range(40):
            db.add(models.VocabularyEntry(user_id=uid, term=f"help {i}", normalized=f"help {i}", language="en"))
        db.add_all([
            models.VocabularyEntry(user_id=uid, term="provisional", normalized="provisional", status="provisional"),
            models.VocabularyEntry(user_id=uid, term="unconfirmed", normalized="unconfirmed", source="ai-generated"),
            models.VocabularyEntry(user_id=uid, term="पानी", normalized="पानी", language="hi"),
            models.LearningEvent(user_id=uid, kind="correction", detail={"from": "ghost", "to": "invented"}),
            models.Correction(user_id=uid, original_text="bad", corrected_text="learned", kind="reject"),
            models.Correction(user_id=uid, original_text="pending", corrected_text="learned", provenance="unconfirmed"),
        ])
        db.commit()
        terms = ps.asr_vocabulary(db, uid, "en", ["help 39"])
        assert terms[0] == "help 39" and len(terms) == 20 and sum(map(len, terms)) <= 1000
        assert not {"provisional", "unconfirmed", "पानी"} & set(terms)
        assert ps.asr_vocabulary(db, uid, "hi", []) == ["पानी"]
        assert ps.asr_vocabulary(db, uid, "en", [], cloud=True) == []
        assert not {"ghost", "bad", "pending", "provisional", "unconfirmed"} & ps.vocab_map(db, uid).keys()
        assert len(ps.retrieve_context(db, uid, "help", "en")["spark_vocabulary"]) <= 20
    client.patch("/api/v1/preferences", headers=h, json={"use_personalization": False})
    with SessionLocal() as db:
        assert ps.asr_vocabulary(db, uid, "en", []) == []
        assert ps.vocab_map(db, uid) == {}
        assert ps.retrieve_context(db, uid, "help", "en")["history"] == []


def test_correction_edit_forget_ownership_and_revision(owner):
    h, uid = owner
    request = {"original_text": "Arav", "corrected_text": "Aarav", "confirmed": False}
    assert client.post("/api/v1/personalization/corrections", headers=h, json=request).status_code == 422
    request["confirmed"] = True
    row = client.post("/api/v1/personalization/corrections", headers=h, json=request).json()
    before = client.get("/api/v1/personalization/review", headers=h).json()["profile_revision"]
    with SessionLocal() as db:
        assert "arav" not in ps.vocab_map(db, uid)
        assert ps.recognition_patterns(db, uid)[0]["to"] == "Aarav"
        db.add(models.LearningEvent(user_id=uid, kind="correction", detail={"from": "arav", "to": "Aarav", "correction_id": row["id"]}))
        db.commit()
    url = f"/api/v1/personalization/corrections/{row['id']}"
    assert client.patch(url, headers=h, json={"corrected_text": "Arun"}).status_code == 422
    assert client.patch(url, headers=h, json={"corrected_text": "Arun", "confirmed": True}).status_code == 200
    with SessionLocal() as db:
        assert "arav" not in ps.vocab_map(db, uid)
        assert ps.recognition_patterns(db, uid)[0]["to"] == "Arun"
        assert db.query(models.LearningEvent).filter_by(user_id=uid, kind="correction").count() == 0
    assert client.get("/api/v1/personalization/review", headers=h).json()["profile_revision"] != before
    assert client.delete(url, headers=h).status_code == 200
    with SessionLocal() as db:
        assert "arav" not in ps.vocab_map(db, uid)
    assert client.delete(url, headers=h).status_code == 404


@pytest.mark.parametrize("field", ["storage_consent", "reference_confirmed"])
def test_calibration_requires_separate_confirmation(owner, field):
    h, _ = owner
    _, aid = recording(h)
    assert calibration(h, aid, **{field: False}, training_consent=True).status_code == 403
    assert client.get("/api/v1/calibration", headers=h).json()["samples"] == []


def test_calibration_defaults_reference_and_revoke(owner):
    h, uid = owner
    sid, aid = recording(h)
    created = calibration(h, aid, language="hi", reference_text="मुझे पानी चाहिए")
    assert created.status_code == 200, created.text
    sample = created.json()
    assert not sample["training_consent"] and not sample["research_consent"]
    assert sample["reference_text"] == "मुझे पानी चाहिए" and len(sample["checksum"]) == 64
    assert sample["reference_confirmed_at"] and sample["acoustic_training"] == "not_performed"
    assert calibration(h, aid).status_code == 409
    url = f"/api/v1/calibration/{sample['id']}/training-consent"
    assert client.patch(url, headers=h, json={"granted": True}).json()["training_consent"]
    assert not client.patch(url, headers=h, json={"granted": False}).json()["training_consent"]
    with SessionLocal() as db:
        assert db.get(models.AudioAsset, aid).consent_stored  # training revoke does not revoke storage
        assert not ps.vocab_map(db, uid)  # reference never becomes learned vocabulary
    assert client.delete(f"/api/v1/audio/sessions/{sid}/audio/{aid}/storage", headers=h).status_code == 200
    sample = client.get("/api/v1/calibration", headers=h).json()["samples"][0]
    assert not sample["storage_consent"] and not sample["training_consent"]
    assert sample["reference_text"] == "" and sample["status"] == "released"
    assert client.patch(url, headers=h, json={"granted": True}).status_code == 410


def test_calibration_owner_isolation_and_deletion(owner):
    h, uid = owner
    _, aid = recording(h)
    sample = calibration(h, aid, training_consent=True).json()
    email = f"other-{uuid4().hex}@example.com"
    token = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"}).json()["access_token"]
    other = {"Authorization": f"Bearer {token}"}
    assert calibration(other, aid).status_code == 404
    assert client.get("/api/v1/calibration", headers=other).json()["samples"] == []
    assert client.patch(f"/api/v1/calibration/{sample['id']}/training-consent", headers=other, json={"granted": False}).status_code == 404
    assert client.delete(f"/api/v1/calibration/{sample['id']}", headers=other).status_code == 404
    row = client.post("/api/v1/personalization/corrections", headers=h, json={"original_text": "Arav", "corrected_text": "Aarav", "confirmed": True}).json()
    url = f"/api/v1/personalization/corrections/{row['id']}"
    assert client.patch(url, headers=other, json={"corrected_text": "private", "confirmed": True}).status_code == 404
    assert client.delete(url, headers=other).status_code == 404
    with SessionLocal() as db:
        path = db.get(models.AudioAsset, aid).file_path
    assert client.delete(f"/api/v1/calibration/{sample['id']}", headers=h).status_code == 200
    assert not Path(path).exists()
    assert client.get("/api/v1/calibration", headers=h).json()["samples"] == []


def test_calibration_expiry_and_account_deletion(owner):
    h, uid = owner
    _, aid = recording(h)
    sample = calibration(h, aid, training_consent=True).json()
    with SessionLocal() as db:
        db.get(models.AudioAsset, aid).created_at = datetime.now(timezone.utc) - timedelta(days=40)
        db.commit()
        assert audio_service.purge_expired_audio(db, user_id=uid) == 1
        clip = db.get(models.CalibrationClip, sample["id"])
        assert not clip.training_consent and not clip.reference_text
    assert client.delete("/api/v1/account/data", headers=h).status_code == 200
    with SessionLocal() as db:
        assert not db.query(models.CalibrationClip).filter_by(user_id=uid).first()


def test_rejected_transcript_feedback_not_learned(owner):
    h, uid = owner
    sid, _ = recording(h)
    t = client.post("/api/v1/transcription/manual", headers=h, params={"session_id": sid, "manual_transcript": "Arav"}).json()
    response = client.post("/api/v1/feedback", headers=h, json={"transcript_id": t["transcript_id"], "kind": "reject", "final_text": "Aarav", "save": True})
    assert response.status_code == 422
    with SessionLocal() as db:
        assert not db.query(models.Correction).filter_by(user_id=uid).first()


def test_unconfirmed_suggestion_cannot_learn_its_own_text(owner):
    h, uid = owner
    sid, _ = recording(h)
    t = client.post("/api/v1/transcription/manual", headers=h,
        params={"session_id": sid, "manual_transcript": "Arav"}).json()
    sg = client.post("/api/v1/reconstruction", headers=h, json={"transcript_id": t["transcript_id"]}).json()
    assert client.post("/api/v1/feedback", headers=h, json={
        "suggestion_id": sg["suggestion_id"], "kind": "edit", "final_text": sg["proposed_text"], "save": True
    }).status_code == 200
    with SessionLocal() as db:
        assert not db.query(models.Correction).filter_by(user_id=uid).first()
    # An explicit correction with different user wording remains learnable.
    assert client.post("/api/v1/feedback", headers=h, json={
        "suggestion_id": sg["suggestion_id"], "kind": "edit", "final_text": "Aarav", "save": True
    }).status_code == 200
    with SessionLocal() as db:
        assert "arav" not in ps.vocab_map(db, uid)
        assert ps.recognition_patterns(db, uid)[0]["count"] == 1


def test_baseline_asr_when_personalization_disabled(owner, monkeypatch):
    from app.api import transcription
    h, _ = owner
    _, aid = recording(h)
    client.post("/api/v1/vocabulary", headers=h, json={"term": "PrivateName"})
    client.patch("/api/v1/preferences", headers=h, json={"use_personalization": False})
    calls = []
    async def fake(data, mime, language, keywords, **kwargs):
        calls.append((language, keywords))
        return {"primary": {"text": "मुझे पानी चाहिए", "language": "hi", "provider": "fake-baseline",
                             "model_version": "test-only", "confidence": None, "timestamps": None},
                "secondary": None, "comparison": {"verdict": "single"}, "evidence_package": {"providers": []}}
    monkeypatch.setattr(transcription.meta_asr_service, "transcribe_multi", fake)
    result = client.post("/api/v1/transcription", headers=h, json={"audio_id": aid, "language_hint": "hi"})
    assert result.status_code == 200, result.text
    assert result.json()["text_original"] == "मुझे पानी चाहिए" and result.json()["language"] == "hi"
    assert calls == [("hi", [])]
    # No confirmation was created by recognition or contextual configuration.
    with SessionLocal() as db:
        assert not db.query(models.ApprovedMessage).filter_by(transcript_id=result.json()["transcript_id"]).first()


def test_learning_disabled_does_not_save_corrections(owner):
    h, uid = owner
    client.patch("/api/v1/preferences", headers=h, json={"learning_enabled": False})
    assert client.post("/api/v1/personalization/corrections", headers=h,
        json={"original_text": "Arav", "corrected_text": "Aarav", "confirmed": True}).status_code == 403
    sid, _ = recording(h)
    t = client.post("/api/v1/transcription/manual", headers=h, params={"session_id": sid, "manual_transcript": "Arav"}).json()
    client.post("/api/v1/feedback", headers=h, json={"transcript_id": t["transcript_id"], "final_text": "Aarav", "save": True})
    with SessionLocal() as db:
        assert not db.query(models.Correction).filter_by(user_id=uid).first()


def test_calibration_failed_delete_can_be_retried(owner, monkeypatch):
    h, _ = owner
    _, aid = recording(h)
    sample = calibration(h, aid).json()
    original = audio_service.revoke_audio
    def failed(*args):
        raise OSError("fixture")
    monkeypatch.setattr(audio_service, "revoke_audio", failed)
    url = f"/api/v1/calibration/{sample['id']}"
    assert client.delete(url, headers=h).status_code == 500
    with SessionLocal() as db:
        assert db.get(models.CalibrationClip, sample["id"]) is not None
    monkeypatch.setattr(audio_service, "revoke_audio", original)
    assert client.delete(url, headers=h).status_code == 200


def test_migration_preserves_legacy_data_without_granting_training(tmp_path):
    import sqlite3
    from scripts.migrate_phase5a_sqlite import upgrade
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as conn:
        conn.executescript("""
        CREATE TABLE user_preferences (user_id INTEGER PRIMARY KEY);
        CREATE TABLE calibration_clips (id INTEGER PRIMARY KEY, consent_granted BOOLEAN, prompt_text TEXT);
        INSERT INTO user_preferences VALUES (1);
        INSERT INTO calibration_clips VALUES (1, 1, 'legacy prompt');
        """)
    assert upgrade(path).startswith("upgraded")
    assert upgrade(path) == "already upgraded"
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT training_consent, reference_confirmed_at, reference_text, prompt_text FROM calibration_clips").fetchone() == (0, None, "", "legacy prompt")
        assert conn.execute("SELECT use_personalization, cloud_personalization FROM user_preferences").fetchone() == (1, 0)
