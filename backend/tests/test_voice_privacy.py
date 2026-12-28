"""No real recordings, provider keys or model dependencies."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import models
from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.main import app
from test_audio_utils import valid_wav

init_db()
client = TestClient(app)
api = "/api/v1"


@pytest.fixture
def account():
    def create():
        r = client.post(api + "/auth/register", json={
            "email": f"{uuid4().hex}@example.com", "password": "example-only"})
        assert r.status_code == 200
        return {"Authorization": "Bearer " + r.json()["access_token"]}
    return create


def test_vocab_delete_preserves_reused_spelling_and_other_account(account):
    h, other = account(), account()
    vocab = api + "/vocabulary"
    first = client.post(vocab, headers=h, json={"term": "Read"}).json()["id"]
    url = f"{vocab}/{first}"
    assert client.patch(url, headers=h, json={"term": "Write"}).status_code == 200
    rev = client.get(url + "/revisions", headers=h).json()[0]["id"]
    assert client.get(api + "/learning", headers=h).json()[0]["detail"]["term"] == "Write"
    new = client.post(vocab, headers=h, json={"term": "Read"}).json()["id"]
    assert client.post(vocab, headers=other, json={"term": "Read"}).status_code == 200
    assert client.post(f"{url}/rollback/{rev}", headers=h).status_code == 409
    assert client.delete(url, headers=other).status_code == 404
    assert client.delete(url, headers=h).status_code == 200
    own_events = client.get(api + "/learning", headers=h).json()
    assert [e["detail"]["entry_id"] for e in own_events] == [new]
    assert client.get(api + "/learning", headers=other).json()[0]["detail"]["term"] == "Read"


def test_legacy_creation_snapshot_is_removed_after_multiple_edits(account):
    h = account()
    uid = client.get(api + "/auth/me", headers=h).json()["id"]
    entry = client.post(api + "/vocabulary", headers=h, json={"term": "A word"}).json()["id"]
    url = f"{api}/vocabulary/{entry}"
    for name in ["Another word", "Last spelling"]:
        assert client.patch(url, headers=h, json={"term": name}).status_code == 200
    with SessionLocal() as db:
        event = db.query(models.LearningEvent).filter_by(user_id=uid, kind="vocab").one()
        event.detail = {"term": "  A   word ", "language": "en"}
        db.commit()
    assert client.delete(url, headers=h).status_code == 200
    assert client.get(api + "/learning", headers=h).json() == []


def test_retention_changed_before_batch_storage_fails_without_writing(account, monkeypatch, tmp_path):
    h = account()
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    sid = client.post(api + "/audio/sessions", headers=h, json={}).json()["id"]
    assert client.patch(api + "/preferences", headers=h, json={"audio_retention_days": 90}).is_success
    url = f"{api}/audio/sessions/{sid}/audio"
    opts = dict(headers={**h, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"},
                content=valid_wav())
    result = client.post(url, params={"expected_retention_days": 30}, **opts)
    assert result.status_code == 409 and result.json()["error"]["code"] == "RETENTION_CHANGED"
    assert list(tmp_path.iterdir()) == []
    result = client.post(url, params={"expected_retention_days": 90}, **opts)
    assert result.status_code == 200
    aid = result.json()["audio_id"]
    assert client.delete(f"{url}/{aid}/storage", headers=h).status_code == 200
    assert client.get(f"{url}/{aid}", headers=h).status_code == 410
    assert list(tmp_path.iterdir()) == []
