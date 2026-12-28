"""Regression checks for replay-safe, editable, owner-scoped reviews."""
from uuid import uuid4

import pytest

from app import models
from app.core.database import SessionLocal
from app.services import clarification_service as cs
from test_voice_journey import api, client, correct, manual, owner, suggestion


def other_user():
    result = client.post(api + "/auth/register", json={
        "email": f"{uuid4().hex}@example.com", "password": "example-only"})
    return {"Authorization": "Bearer " + result.json()["access_token"]}


def test_revision_binds_question_options_and_answer_state(owner):
    correct(owner, "here", "home")
    correct(owner, "here", "there")
    sg = suggestion(owner, manual(owner, "I am here"))
    url = f"{api}/reconstruction/questions/{sg['suggestion_id']}"
    review = client.get(url, headers=owner).json()
    assert review == sg["review"] and review["audio_url"] is None
    answer = {"kind": "select", "question_id": "q1", "value": "q1a", "review_revision": review["review_revision"]}
    assert client.post(url + "/answer", headers=other_user(), json=answer).status_code == 404
    first = client.post(url + "/answer", headers=owner, json=answer).json()
    assert first["preview_text"] == "I am home" and first["unresolved_blockers"] == []
    assert client.post(url + "/answer", headers=owner, json=answer).status_code == 409
    correct(owner, "here", "away")  # q1a changed to a different word
    changed = client.get(url, headers=owner).json()
    assert changed["answers"] == {} and changed["unresolved_blockers"] == ["q1"]
    body = {"suggestion_id": sg["suggestion_id"], "final_text": "I am home"}
    r = client.post(api + "/confirmation", headers=owner, json={**body, "review_revision": first["review_revision"]})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "STALE_REVIEW"
    assert client.post(api + "/confirmation", headers=owner, json=body).status_code == 409


@pytest.mark.parametrize("span,draft", [
    ("here", "here and here"), ("here", "there"), ("can", "I can't"),
    ("can", "I can’t"), ("कल", "कला"), (None, "en"),
])
def test_manual_preview_does_not_guess(span, draft):
    result = cs.preview({"span": span}, {"skipped": False, "value": "yes"}, draft)
    assert result == {"preview_text": None, "preview_status": "manual"}


def test_insertion_shows_full_readings_and_keeps_edited_draft():
    original, second = "I want to go", "I do not want to go"
    q = cs.build_questions(original, {"secondary_text": second}, None, [], "a", "b")[0]
    assert [o["label"] for o in q["options"]] == [original, second]
    record = cs.apply_answer(q, "select", "q1b")
    assert cs.preview(q, record, original) == {"preview_text": second, "preview_status": "ready"}
    assert cs.preview(q, record, "Please wait. " + original)["preview_status"] == "manual"
    assert cs.preview(q, cs.apply_answer(q, "skip", None), original)["preview_status"] == "skipped"


def test_owner_choices_follow_preferences_and_are_never_implicit(owner):
    correct(owner, "call si", "Please call my sister")
    sg = suggestion(owner, manual(owner, "call si"))
    assert sg["review"]["personal_choices"] == [{"source": "correction", "text": "Please call my sister"}]
    assert sg["original_text"] == "call si"
    assert client.patch(api + "/preferences", headers=owner, json={"use_personalization": False}).status_code == 200
    url = f"{api}/reconstruction/questions/{sg['suggestion_id']}"
    assert client.get(url, headers=owner).json()["personal_choices"] == []
    assert client.get(url, headers=other_user()).status_code == 404


def test_history_is_owner_only_paginated_and_binding_checked(owner):
    url = api + "/history/messages"
    for value in ("one", "two", "three"):
        r = client.post(api + "/speech/authored", headers=owner, json={
            "language": "en", "final_text": value, "confirm": True})
        assert r.status_code == 200
    first = client.get(url, headers=owner, params={"limit": 2}).json()
    assert [m["text"] for m in first["items"]] == ["three", "two"]
    second = client.get(url, headers=owner, params={"limit": 2, "before": first["next_before"]}).json()
    assert [m["text"] for m in second["items"]] == ["one"] and second["next_before"] is None
    assert client.get(url, headers=owner, params={"limit": 51}).status_code == 422
    assert client.get(url, headers=other_user()).json()["items"] == []
    with SessionLocal() as db:
        db.get(models.ApprovedMessage, first["items"][0]["id"]).final_text = "different"
        db.commit()
    assert [m["text"] for m in client.get(url, headers=owner).json()["items"]] == ["two", "one"]
