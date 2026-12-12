"""Security regression checks with disposable identities."""
import uuid

import pytest
from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text

from app.core import security
from app.core.config import Settings, settings
from app.core.database import init_db
from app.main import app
from app.services import audio_service

init_db()
api = "/api/v1"
auth = api + "/auth"
origin = "http://localhost:3000"


def register(client, headers=None):
    response = client.post(auth + "/register", headers=headers, json={
        "email": f"{uuid.uuid4()}@example.org", "password": "fixture-only"})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_cookie_binding_origin_rotation_logout():
    client = TestClient(app)
    browser = {"origin": origin, "x-sv-browser": "1"}
    key = register(client, browser)
    assert security.marker(client.cookies[security.COOKIE]) == key
    cookie = next(iter(client.cookies.jar))
    assert cookie.has_nonstandard_attr("HttpOnly") and cookie.get_nonstandard_attr("SameSite") == "strict"
    headers = {**browser, "x-sv-session": key}
    assert client.get(auth + "/me", headers=headers).status_code == 200
    assert client.get(auth + "/me", headers=browser).status_code == 401
    assert client.get(auth + "/me", headers={"Authorization": "Bearer " + key}).status_code == 401
    assert client.post(auth + "/logout", headers={**headers, "origin": "https://other.test"}).status_code == 403
    assert client.post(auth + "/logout", headers={"x-sv-session": key}).status_code == 401
    new = register(client, browser)
    assert client.get(auth + "/me", headers=headers).status_code == 401
    assert security.identity(key) is None
    saved = client.cookies[security.COOKIE]
    assert client.post(auth + "/logout", headers={**headers, "x-sv-session": new}).status_code == 200
    assert client.get(auth + "/me", headers={"authorization": "Bearer " + saved}).status_code == 401


def test_expiry_and_stream_logout(monkeypatch):
    client = TestClient(app)
    token = register(client)
    headers = {"authorization": "Bearer " + token}
    sid = client.post(api + "/audio/sessions", headers=headers, json={}).json()["id"]
    path = f"{api}/audio/sessions/{sid}/stream"
    ticket = client.post(path + "-ticket", headers=headers).json()["ticket"]
    with client.websocket_connect(path, headers={"origin": origin},
                                  subprotocols=["sv-stream-v1", "ticket." + ticket]) as ws:
        assert ws.receive_json()["type"] == "session_ready"
        assert client.post(auth + "/logout", headers=headers).status_code == 200
        ws.send_json({"v": 1, "type": "ping"})
        assert ws.receive()["type"] == "websocket.close"
    assert client.get(auth + "/me", headers=headers).status_code == 401
    key = security.marker(register(client))
    now = security.time.monotonic()
    monkeypatch.setattr(security.time, "monotonic", lambda: now + 3601)
    assert security.identity(key) is None


def test_private_export_and_ownership():
    client = TestClient(app)
    a, b = [{"authorization": "Bearer " + register(client)} for _ in range(2)]
    title = uuid.uuid4().hex
    sid = client.post(api + "/audio/sessions", headers=a, json={"title": title}).json()["id"]
    assert client.get(f"{api}/sessions/{sid}", headers=b).status_code == 404
    assert title not in client.get(api + "/sessions", headers=b).text
    for headers in (a, b):
        export = client.post(api + "/account/data", headers=headers)
        assert export.status_code == 200 and "password_hash" not in export.text
        assert (title in export.text) == (headers == a)
        assert headers["authorization"][7:] not in export.text
    assert client.delete(api + "/account/data", headers=a).status_code == 200
    assert client.delete(api + "/account/data", headers=a).status_code == 401
    assert client.get(auth + "/me", headers=b).status_code == 200


def test_limits_and_paths(tmp_path, monkeypatch):
    client = TestClient(app)
    assert client.patch(api + "/preferences", content=b"x" * 262145).status_code == 413
    assert client.post(auth + "/register", json={"email": "example@example.org",
                       "password": "é" * 37}).status_code == 422
    with pytest.raises(ValueError):
        Settings(_env_file=None, CORS_ORIGINS="*")
    root = tmp_path / "audio"
    monkeypatch.setattr(settings, "STORAGE_DIR", str(root))
    other = tmp_path / "outside.wav"
    other.write_bytes(b"synthetic")
    for action in (audio_service.revoke_audio, lambda p: audio_service.load_audio(p, 1)):
        with pytest.raises(HTTPException):
            action(str(other))
    assert other.exists()
    link = root / "linked.wav"
    link.hardlink_to(other)
    with pytest.raises(HTTPException):
        audio_service.load_audio(str(link), 1)


def test_sqlite_upgrade_with_records(tmp_path, monkeypatch):
    url = "sqlite:///" + (tmp_path / "migration.db").as_posix()
    monkeypatch.setenv("DATABASE_URL", url)
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "0008_comm_cards")
    engine = create_engine(url)
    with engine.begin() as db:
        db.execute(text("INSERT INTO users(id,email,password_hash) VALUES(7,'fixture','dummy')"))
        db.execute(text("INSERT INTO communication_sessions(id,user_id) VALUES(9,7)"))
        db.execute(text("INSERT INTO approved_messages(id,user_id,session_id,final_text) VALUES(2,7,9,'kept')"))
    command.upgrade(cfg, "0011_drop_non_model_defaults")
    command.upgrade(cfg, "head")
    command.check(cfg)
    with engine.begin() as db:
        assert db.scalar(text("SELECT final_text FROM approved_messages WHERE session_id=9")) == "kept"
        assert db.scalar(text("SELECT version_num FROM alembic_version")) == "0019_coordination"
        assert db.execute(text("PRAGMA foreign_key_check")).first() is None
        assert next(c for c in inspect(db).get_columns("approved_messages") if c["name"] == "session_id")["nullable"]
    engine.dispose()


def test_account_budget_and_password_change(monkeypatch):
    from app.core.database import SessionLocal
    from app.models import User

    client = TestClient(app)
    headers = {"authorization": "Bearer " + register(client)}
    uid = client.get(auth + "/me", headers=headers).json()["id"]
    monkeypatch.setattr(settings, "WRITES_PER_MINUTE", 1)
    assert client.patch(api + "/preferences", headers=headers, json={}).status_code == 200
    assert client.patch(api + "/preferences", headers=headers, json={}).status_code == 429
    with SessionLocal() as db:
        db.get(User, uid).password_hash = security.hash_password("replacement")
        db.commit()
    assert client.get(auth + "/me", headers=headers).status_code == 401


def test_sqlite_failure_keeps_old_revision(tmp_path, monkeypatch):
    url = "sqlite:///" + (tmp_path / "failure.db").as_posix()
    monkeypatch.setenv("DATABASE_URL", url)
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "0008_comm_cards")
    engine = create_engine(url)
    with engine.begin() as db:
        db.execute(text("INSERT INTO users(id,email,password_hash) VALUES(7,'fixture',NULL)"))
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):
        command.upgrade(cfg, "head")
    with engine.begin() as db:
        assert db.scalar(text("SELECT version_num FROM alembic_version")) == "0008_comm_cards"
        assert db.scalar(text("SELECT email FROM users WHERE id=7")) == "fixture"
        assert not any(name.startswith("_alembic_tmp") for name in inspect(db).get_table_names())
    engine.dispose()
