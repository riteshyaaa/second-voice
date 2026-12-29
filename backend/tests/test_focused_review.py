import json

from app import models
from app.core.database import SessionLocal
from app.services import muse_spark_service as spark, personalization_service as ps
from test_voice_journey import api, client, correct, manual, owner, suggestion
from test_audio_utils import valid_wav


def test_batch_short_check_is_opt_in_local_and_failure_is_visible(owner, monkeypatch):
    from app.services import asr_orchestration as pipeline, asr_providers
    calls = []
    words = "Call Arav"
    fail = False

    async def fake(provider, *_):
        calls.append(provider.name)
        if fail and provider.name == "local-whisper":
            raise asr_providers.ASRFailure("ASR_MODEL_UNAVAILABLE", "unavailable")
        return {"provider": provider.name, "language": "en", "model_version": "fixture",
                "text": words if provider.name == "meta-asr" else "Call Aarav"}

    monkeypatch.setattr(pipeline, "_execute", fake)
    monkeypatch.setattr(pipeline.settings, "META_API_KEY", "fixture")
    session = client.post(api + "/audio/sessions", headers=owner, json={}).json()["id"]

    def transcribe(check, consent=True):
        return client.post(api + "/transcription/file", headers=owner,
            params={"session_id": session, "asr_provider": "meta-asr", "check_short": check,
                    "allow_external_processing": consent},
            files={"file": ("test.wav", valid_wav()[:44] + b"\x01\x02" * 1600, "audio/wav")})

    assert transcribe(True, False).status_code == 403 and not calls
    assert transcribe(False).is_success and calls == ["meta-asr"]
    monkeypatch.setattr(pipeline.settings, "LOCAL_ASR_MODEL", "")
    assert any(u["kind"] == "secondary_failed" for u in transcribe(True).json()["uncertainty"])
    monkeypatch.setattr(pipeline.settings, "LOCAL_ASR_MODEL", "test-fixture")
    result = transcribe(True).json()
    assert result["text_original"] == words and calls[-2:] == ["meta-asr", "local-whisper"]
    with SessionLocal() as db:
        ev = db.get(models.Transcript, result["transcript_id"]).evidence
        assert ev["secondary_text"] == "Call Aarav"
    fail = True
    assert any(u["kind"] == "secondary_failed" for u in transcribe(True).json()["uncertainty"])
    calls.clear()
    words = "Please call Arav tomorrow"
    assert transcribe(True).is_success and calls == ["meta-asr"]


def test_repeated_pattern_is_visible_and_deletion_invalidates_review(owner):
    correct(owner, "Arav", "Aarav")
    first = suggestion(owner, manual(owner, "Arav"))
    assert not first["review"]["personal_choices"]
    assert not first["review"]["matching_corrections"]
    cid = correct(owner, "Call Arav tomorrow", "Call Aarav tomorrow")
    tid = manual(owner, "Please call Arav today")
    s = suggestion(owner, tid)
    assert "Aarav" in s["proposed_text"]
    assert s["review"]["matching_corrections"][0]["count"] == 2
    assert client.delete(f"{api}/personalization/corrections/{cid}", headers=owner).is_success
    result = client.post(api + "/confirmation", headers=owner, json={
        "suggestion_id": s["suggestion_id"], "review_revision": s["review"]["review_revision"],
        "final_text": s["proposed_text"]})
    assert result.status_code == 409
    assert "Aarav" not in suggestion(owner, tid)["proposed_text"]


def test_focused_spark_payload_and_approval_scope(owner, monkeypatch):
    uid = client.get(api + "/auth/me", headers=owner).json()["id"]
    tid = manual(owner, "Call Arav")
    with SessionLocal() as db:
        prefs = db.get(models.UserPreference, uid)
        if not prefs:
            prefs = models.UserPreference(user_id=uid)
            db.add(prefs)
        prefs.use_personalization = prefs.cloud_personalization = prefs.use_history = True
        for term in ("Aarav", "all", "Call my private contact"):
            ps.upsert_vocab(db, uid, term, "en")
        db.add(models.ApprovedMessage(user_id=uid, final_text="Call secret", language="en"))
        db.get(models.Transcript, tid).evidence = {"secondary_text": "Call Aarav"}
        db.commit()

    captured = []
    async def fake(payload):
        captured.append(json.loads(payload["input"]))
        return {"proposed_text": "Call Arav", "needs_clarification": True}
    monkeypatch.setattr(spark.settings, "META_API_KEY", "fixture")
    monkeypatch.setattr(spark, "_call", fake)
    def review():
        r = client.post(api + "/reconstruction", headers=owner, json={
            "transcript_id": tid, "reasoning_provider": "meta", "allow_external_processing": True})
        assert r.is_success, r.text
        return r.json()
    result = review()
    payload = captured[-1]
    assert payload["asr_transcript"] == "Call Arav"
    assert payload["secondary_transcript"] == "Call Aarav"
    assert payload["approved_vocabulary"] == ["Aarav"]
    assert "communication_history" not in payload and "secret" not in str(payload)
    q = result["review"]["questions"][0]
    assert "Arav" in q["question"] and "Aarav" in q["question"]
    with SessionLocal() as db:
        db.get(models.UserPreference, uid).cloud_personalization = False
        db.get(models.Transcript, tid).evidence = {"secondary_text": "Call Arav"}
        db.commit()
    review()
    assert "secondary_transcript" not in captured[-1]
    assert captured[-1]["approved_vocabulary"] == []
