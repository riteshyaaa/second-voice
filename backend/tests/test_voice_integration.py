"""Local launcher defaults and the confirmation boundary across requests."""
import pytest

from scripts.local_voice import local_env
from app import models
from app.core.database import SessionLocal
from test_voice_journey import api, client, correct, manual, owner, suggestion


@pytest.mark.parametrize("edit_second", [True, False])
def test_reused_legacy_spelling_binds_only_one_creation_event(owner, edit_second):
    uid = client.get(api + "/auth/me", headers=owner).json()["id"]
    url = api + "/vocabulary"
    first = client.post(url, headers=owner, json={"term": "Read"}).json()["id"]
    assert client.patch(f"{url}/{first}", headers=owner, json={"term": "Write"}).is_success
    second = client.post(url, headers=owner, json={"term": "Read"}).json()["id"]
    with SessionLocal() as db:
        events = db.query(models.LearningEvent).filter_by(user_id=uid, kind="vocab").order_by(
            models.LearningEvent.id).all()
        assert len(events) == 2
        for event in events:
            event.detail = {"term": "Read", "language": "en"}
        second_event = events[-1].id
        db.commit()
    if edit_second:
        assert client.patch(f"{url}/{second}", headers=owner, json={"term": "Book"}).is_success
        with SessionLocal() as db:
            assert db.get(models.LearningEvent, second_event).detail["term"] == "Book"
    assert client.delete(f"{url}/{first}", headers=owner).is_success
    with SessionLocal() as db:
        saved = db.query(models.LearningEvent).filter_by(user_id=uid, kind="vocab").one()
        assert saved.id == second_event
        assert saved.detail["term"] == ("Book" if edit_second else "Read")
    assert client.delete(f"{url}/{second}", headers=owner).is_success
    assert not client.get(api + "/learning", headers=owner).json()


def test_private_start_has_fresh_credentials_and_no_cloud(tmp_path):
    first = local_env(tmp_path, 3100, tmp_path / "model")
    second = local_env(tmp_path, 3100, tmp_path / "model")
    assert first["JWT_SECRET"] != second["JWT_SECRET"]
    assert first["PRIMARY_ASR_PROVIDER"] == "local-whisper"
    assert first["HF_HUB_OFFLINE"] == "1"
    assert first["CORS_ORIGINS"] == "http://localhost:3100"
    assert first["DATABASE_URL"] == "sqlite:///" + (tmp_path / "local.db").as_posix()
    assert not any(value for key, value in first.items() if key.endswith("_KEY"))


def test_deleted_choice_invalidates_open_review_and_cannot_create_history(owner):
    cid = correct(owner, "wa", "Please bring some water")
    sg = suggestion(owner, manual(owner, "Wa."))
    current = sg["review"]
    assert current["personal_choices"]
    assert client.delete(f"{api}/personalization/corrections/{cid}", headers=owner).is_success
    result = client.post(api + "/confirmation", headers=owner, json={
        "suggestion_id": sg["suggestion_id"], "review_revision": current["review_revision"],
        "final_text": current["personal_choices"][0]["text"]})
    assert result.status_code == 409 and result.json()["error"]["code"] == "STALE_REVIEW"
    assert client.get(api + "/history/messages", headers=owner).json()["items"] == []


def test_skip_preserves_the_draft_and_requires_separate_confirmation(owner):
    correct(owner, "here", "home")
    correct(owner, "here", "there")
    sg = suggestion(owner, manual(owner, "I am here"))
    result = client.post(f"{api}/reconstruction/questions/{sg['suggestion_id']}/answer", headers=owner,
        json={"kind": "skip", "question_id": "q1", "draft": "Still here",
              "review_revision": sg["review"]["review_revision"]})
    assert result.status_code == 200
    assert result.json()["preview_status"] == "skipped"
    assert result.json()["unresolved_blockers"] == []
    assert client.get(api + "/history/messages", headers=owner).json()["items"] == []
