"""Fixed, synthetic regression cases for the local review journey."""
import asyncio
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import transcription
from app.core.config import settings
from app.core.database import init_db
from app.main import app
from app.services import asr_orchestration, asr_providers, reconstruction_service as rules
from test_audio_utils import valid_wav

init_db()
client = TestClient(app)
api = "/api/v1"


@pytest.fixture
def owner(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "META_API_KEY", "")
    r = client.post(api + "/auth/register", json={"email": f"{uuid4().hex}@example.com",
                                                  "password": "example-only"})
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def manual(h, words):
    session = client.post(api + "/audio/sessions", headers=h, json={}).json()["id"]
    result = client.post(api + "/transcription/manual", headers=h, params={"session_id": session},
                         json={"typed_text": words})
    assert result.status_code == 200
    return result.json()["transcript_id"]


def correct(h, before, after):
    r = client.post(api + "/personalization/corrections", headers=h, json={
        "original_text": before, "corrected_text": after, "confirmed": True})
    assert r.status_code == 200
    return r.json()["id"]


def suggestion(h, tid):
    result = client.post(api + "/reconstruction", headers=h, json={"transcript_id": tid})
    assert result.status_code == 200
    return result.json()


def test_remove_renamed_vocabulary_forgets_original_learning_snapshot(owner):
    path = api + "/vocabulary"
    entry = client.post(path, headers=owner, json={"term": "Initial sample"}).json()
    url = f"{path}/{entry['id']}"
    assert client.patch(url, headers=owner, json={"term": "Final sample"}).status_code == 200
    assert client.delete(url, headers=owner).status_code == 200
    assert client.get(url + "/revisions", headers=owner).json() == []
    events = client.get(api + "/learning", headers=owner).json()
    assert not [e for e in events if e["kind"] == "vocab"]


@pytest.mark.parametrize("original, changed, swaps", [
    ("Send money from Maya to Riya", "Send money from Riya to Maya", {}),
    ("I do not agree to sell, I agree to buy.", "I agree to sell, I do not agree to buy.", {}),
    ("I need one tablet", "I need two tablet", {"one": "two"}),
    ("मुझे दो गोली चाहिए", "मुझे तीन गोली चाहिए", {"दो": "तीन"}),
])
def test_order_and_quantity_are_protected_even_for_saved_corrections(original, changed, swaps):
    assert rules.violates_guards(original, changed, swaps)
    if swaps:
        out = rules.rules_only_suggestion(original, swaps)
        assert out["proposed_text"].rstrip(".") == original


def test_spelling_replacement_is_single_pass_and_respects_whole_words():
    out = rules.rules_only_suggestion("Call Arav and Aarav", {"arav": "Aarav"})
    assert out["proposed_text"] == "Call Aarav and Aarav."
    assert rules.violates_guards("Call Arav", "Call Aarav", {"arav": "Aarav"}) == []


def test_local_review_is_explicit_even_when_a_key_is_configured(owner, monkeypatch):
    tid = manual(owner, "Please wait for me")
    monkeypatch.setattr(settings, "META_API_KEY", "fixture-only")
    calls = []

    async def forbidden(*args, **kwargs):
        calls.append(True)
        raise AssertionError("External processing was disabled")

    monkeypatch.setattr(rules.muse_spark_service, "reconstruct", forbidden)
    body = {"transcript_id": tid}
    assert client.post(api + "/reconstruction", headers=owner, json=body).status_code == 403
    local = client.post(api + "/reconstruction", headers=owner, json={**body, "local_only": True})
    assert local.status_code == 200
    assert local.json()["provider"] == "local-rules"
    assert local.json()["original_text"] == "Please wait for me"
    assert not calls


def test_ambiguous_pattern_is_visible_before_confirmation(owner):
    correct(owner, "here", "home")
    correct(owner, "here", "there")
    sg = suggestion(owner, manual(owner, "I am here"))
    assert sg["needs_clarification"]
    assert sg["proposed_text"].rstrip(".") == "I am here"
    assert sg["review"]["unresolved_blockers"] == ["q1"]
    assert client.post(api + "/confirmation", headers=owner, json={
        "suggestion_id": sg["suggestion_id"], "final_text": "I am here"}).status_code == 409


def test_answer_previews_the_intended_edit_without_restarting_or_auto_approving(owner):
    correct(owner, "here", "home")
    correct(owner, "here", "there")
    tid = manual(owner, "I am here")
    sid = suggestion(owner, tid)["suggestion_id"]
    url = f"{api}/reconstruction/questions/{sid}"
    question = client.get(url, headers=owner).json()["questions"][0]
    opt = next(o for o in question["options"] if o["label"] == "there")
    body = {"question_id": question["id"], "kind": "select", "value": opt["id"],
            "draft": "Please wait, I am here."}
    answer = client.post(url + "/answer", headers=owner, json=body)
    assert answer.status_code == 200
    assert answer.json().get("preview_text") == "Please wait, I am there."
    assert answer.json()["unresolved_blockers"] == []
    assert "approved_message_id" not in answer.json()
    confirmed = client.post(api + "/confirmation", headers=owner, json={
        "suggestion_id": sid, "final_text": answer.json()["preview_text"]})
    assert confirmed.status_code == 200
    synth = client.post(api + "/speech/synthesize", headers=owner, json={
        "approved_message_id": confirmed.json()["approved_message_id"], "provider": "device"})
    assert synth.json()["confirmed_text"] == "Please wait, I am there."
    assert client.post(url + "/answer", headers=owner, json=body).status_code == 409


def test_valid_answer_on_superseded_suggestion_is_rejected(owner):
    tid = manual(owner, "Water")
    sid = suggestion(owner, tid)["suggestion_id"]
    suggestion(owner, tid)
    result = client.post(f"{api}/reconstruction/questions/{sid}/answer", headers=owner,
                         json={"question_id": "q1", "kind": "type", "value": "Water please"})
    assert result.status_code == 409


def test_shortcut_offers_exact_approved_phrase_only_for_review(owner):
    cid = correct(owner, "wa", "Please bring some water")
    tid = manual(owner, "Wa.")
    sg = suggestion(owner, tid)
    url = f"{api}/reconstruction/questions/{sg['suggestion_id']}"
    choices = client.get(url, headers=owner).json().get("personal_choices", [])
    assert [c["text"] for c in choices] == ["Please bring some water"]
    assert sg["original_text"] == "Wa." and sg["proposed_text"] == "Wa."
    assert client.delete(f"{api}/personalization/corrections/{cid}", headers=owner).status_code == 200
    assert client.get(url, headers=owner).json()["personal_choices"] == []


def test_secondary_only_transcript_is_labelled_and_primary_evidence_preserved(owner, monkeypatch):
    async def secondary_only(*args, **kwargs):
        first = {"text": "", "provider": "fixture-primary", "language": "en"}
        other = {"text": "Please wait", "provider": "fixture-secondary", "language": "en"}
        return {"primary": first, "secondary": other,
                "comparison": asr_orchestration.compare_transcripts(first, other),
                "evidence_package": asr_orchestration.evidence_package(first, other, {}, "primary-empty")}

    monkeypatch.setattr(transcription.meta_asr_service, "transcribe_multi", secondary_only)
    session = client.post(api + "/audio/sessions", headers=owner, json={}).json()["id"]
    signal = valid_wav()[:44] + b"\x01\x02" * 1600
    r = client.post(api + "/transcription/file", headers=owner, params={"session_id": session},
                    files={"file": ("test.wav", signal, "audio/wav")})
    assert r.status_code == 200
    data = r.json()
    assert data["provider"] == "fixture-secondary" and data["text_original"] == "Please wait"
    assert any(x["kind"] == "secondary_only" for x in data["uncertainty"])
    item = client.get(f"{api}/sessions/{session}", headers=owner).json()["items"][0]
    assert [c["text"] for c in item["evidence"]["candidates"]] == ["", "Please wait"]


def test_hinglish_hint_reaches_the_existing_meta_auto_mapping(monkeypatch):
    monkeypatch.setattr(settings, "META_API_KEY", "")
    provider = asr_providers.MetaASRProvider()
    result = asyncio.run(asr_orchestration._execute(provider, b"", "audio/wav", "hinglish", []))
    assert result["fallback"] and result["language"] == "unknown"


def test_direct_authored_confirmation_appears_in_owner_history(owner):
    ok = client.post(api + "/speech/authored", headers=owner, json={
        "language": "en", "final_text": "Please give me time.", "confirm": True})
    assert ok.status_code == 200
    history = client.get(api + "/history/messages", headers=owner)
    assert history.status_code == 200
    first = history.json()["items"][0]
    assert first["text"] == "Please give me time." and first["source"] == "authored"
