"""Isolated policy decisions. Distributed evidence is collected separately."""

from contextlib import nullcontext
from types import SimpleNamespace as Obj
from unittest.mock import Mock
import hashlib

import pytest
from fastapi import HTTPException

from app import models
from app.api import calibration, speech, streaming
from app.core import security, coordination
from app.services import adaptation, tts_service
from app.research.lifecycle import check_bundle


@pytest.fixture
def local(monkeypatch):
    monkeypatch.setattr(coordination, "shared", False)
    for name in ("_tickets", "_sessions", "_writes"):
        monkeypatch.setattr(security, name, {})
    now = Obj(value=10)
    monkeypatch.setattr(security, "time", Obj(monotonic=lambda: now.value))
    return now


def test_ticket_cannot_outlive_or_change_session(local):
    key = security.marker(security.create_token(12, "salted"))
    ticket = security.issue_ticket(key, 3)
    assert security.consume_ticket(ticket, 4) is None
    assert security.consume_ticket(ticket, 3) is None
    expired = security.issue_ticket(key, 3)
    local.value += 60
    assert security.consume_ticket(expired, 3) is None
    active = security.issue_ticket(key, 3)
    assert security.consume_ticket(active, 3) == (12, security.account_tag("salted"), key)
    assert security.consume_ticket(active, 3) is None
    revoked = security.issue_ticket(key, 3)
    security.revoke(key)
    assert security.consume_ticket(revoked, 3) is None


def test_account_deletion_does_not_reauthorize_reused_id(local):
    keys = [security.marker(security.create_token(5, value)) for value in ("old", "old", "new")]
    security.revoke_account(5, security.account_tag("old"))
    assert all(security.identity(k) is None for k in keys[:2])
    assert security.identity(keys[2]) == (5, security.account_tag("new"))
    local.value += security.settings.SESSION_MINUTES * 60
    assert security.identity(keys[2]) is None
    security.create_token(6, "other")
    assert len(security._sessions) == 1


@pytest.mark.parametrize("reason", ["missing", "password", "deleting"])
def test_shared_revocation_blocks_renewal_and_cancel(monkeypatch, reason):
    conn = Mock()
    tag = security.account_tag("old")
    row = Obj(owner=5, binding=tag)
    conn.execute.return_value.first.return_value = None if reason == "missing" else row
    conn.scalar.side_effect = ["changed", None] if reason == "password" else ["old", 1]
    monkeypatch.setattr(coordination, "shared", True)
    monkeypatch.setattr(coordination, "transaction", lambda: nullcontext(conn))
    for operation in (
        lambda: security.identity("key"),
        lambda: coordination.stream_valid(conn, "key", 5, tag, "lease", True),
        lambda: coordination.cancel_stream("key", 5, tag, "lease"),
    ):
        conn.scalar.side_effect = ["changed"] if reason == "password" else ["old", 1]
        assert not operation()
    assert all("SELECT" in str(call.args[0]) for call in conn.execute.call_args_list)


def test_remote_cancel_uses_generation_and_owner(monkeypatch):
    req = Obj(state=Obj(session_key="session"))
    user = Obj(id=12, password_hash="salted")
    current = streaming._lease_key("session", 7, "a" * 11)
    monkeypatch.setattr(coordination, "shared", True)

    def cancel(key, uid, tag, token):
        return (key, uid, tag, token) == ("session", 12, security.account_tag("salted"), current)

    monkeypatch.setattr(coordination, "cancel_stream", cancel)
    for sid, gen in [(8, "a"), (7, "b")]:
        with pytest.raises(HTTPException) as error:
            streaming.cancel_stream(req, sid, streaming.CancelStream(generation=gen * 11), user)
        assert error.value.status_code == 404
    assert streaming.cancel_stream(req, 7, streaming.CancelStream(generation="a" * 11), user)[
        "lease_released"
    ]


@pytest.mark.parametrize(
    "field", ["user_id", "language", "final_text", "transcript_id", "source", "event"]
)
def test_confirmation_is_bound_to_reviewed_content(field):
    msg = models.ApprovedMessage(
        id=4,
        user_id=1,
        session_id=8,
        transcript_id=3,
        source="user",
        language="en",
        final_text="Please stop",
    )
    event = Obj(language="en", binding=tts_service.binding(msg))
    db = Mock()
    db.query.return_value.join.return_value.populate_existing.return_value.filter.return_value.first.return_value = msg
    db.query.return_value.populate_existing.return_value.filter_by.return_value.first.side_effect = [
        event,
        None if field == "event" else event,
    ]
    assert speech.authorize(db, 1, 4) == (msg, event)
    if field != "event":
        setattr(msg, field, 99 if field.endswith("_id") else "changed")
    with pytest.raises(HTTPException) as error:
        speech.authorize(db, 1, 4)
    assert error.value.status_code == 409 and error.value.detail["code"] == "UNCONFIRMED"


def test_withdrawal_works_without_source_and_regrant_checks_bytes(monkeypatch):
    db, revoke = Mock(), Mock()
    clip = models.CalibrationClip(
        id=4,
        user_id=8,
        training_consent=True,
        consent_granted=True,
        reference_confirmed_at=True,
        checksum=hashlib.sha256(b"old").hexdigest(),
    )
    monkeypatch.setattr(calibration, "_owned", lambda *args: clip)
    audio = Mock(return_value=(None, b"changed"))
    monkeypatch.setattr(calibration, "_audio", audio)
    monkeypatch.setattr(adaptation, "revoke_user", revoke)
    assert not calibration.training_consent(4, Obj(granted=False), Obj(id=8), db)["training_consent"]
    audio.assert_not_called()
    revoke.assert_called_once_with(db, 8)
    with pytest.raises(HTTPException) as error:
        calibration.training_consent(4, Obj(granted=True), Obj(id=8), db)
    assert error.value.status_code == 409 and not clip.training_consent
    db.commit.assert_not_called()


def test_bundle_denies_missing_extra_and_changed_bytes(tmp_path):
    target = tmp_path / "config.json"
    expected = {target.name: hashlib.sha256(b"fixture").hexdigest()}
    assert not check_bundle(tmp_path, expected)
    target.write_bytes(b"wrong")
    assert not check_bundle(tmp_path, expected)
    target.write_bytes(b"fixture")
    assert check_bundle(tmp_path, expected)
    (tmp_path / "unexpected").touch()
    assert not check_bundle(tmp_path, expected)


def test_browser_login_rejects_missing_origin_and_replaces_cookie(local, monkeypatch):
    from app.api import auth
    from starlette.responses import Response

    user = Obj(id=11, password_hash="salted")
    request = Obj(headers={"x-sv-browser": "1"}, cookies={})
    with pytest.raises(HTTPException) as error:
        auth.issue(user, request, Response())
    assert error.value.status_code == 403 and not security._sessions
    prior = security.create_token(user.id, user.password_hash)
    request.cookies[auth.COOKIE] = prior
    request.headers["origin"] = "https://example.test"
    response = Response()
    monkeypatch.setattr(auth.settings, "APP_ENV", "production")
    issued = auth.issue(user, request, response)
    assert security.identity(security.marker(prior)) is None
    assert security.identity(issued["access_token"])[0] == user.id
    assert issued["access_token"] not in response.headers["set-cookie"]
    assert "Secure" in response.headers["set-cookie"]
    request.state = Obj(session_key=issued["access_token"])
    assert auth.logout(request, response, user)["revoked"]
    assert security.identity(issued["access_token"]) is None


def test_rollback_refuses_schema_mismatch_before_drain():
    from scripts.stage_checks import rollout
    import subprocess

    stage = Mock(env={"RELEASE": "stable"})
    stage.dc.side_effect = subprocess.CalledProcessError(1, "migration preflight")
    with pytest.raises(subprocess.CalledProcessError):
        rollout(stage, "candidate")
    assert stage.env["RELEASE"] == "stable"
    assert [call.args[0] for call in stage.dc.call_args_list] == ["run"]
    stage.deploy.assert_not_called()


def test_rollback_reports_failed_candidate_even_after_recovery():
    from scripts.stage_checks import rollout
    import httpx

    stage = Mock(env={"RELEASE": "stable"})
    tags = []

    def deploy():
        tags.append(stage.env["RELEASE"])
        if tags[-1] == "candidate":
            raise httpx.ConnectError("unhealthy")

    stage.deploy.side_effect = deploy
    with pytest.raises(httpx.ConnectError):
        rollout(stage, "candidate")
    assert tags == ["candidate", "stable"]


@pytest.mark.parametrize("change", ["age", "model", "project"])
def test_recovery_refuses_stale_or_foreign_snapshot_before_db(monkeypatch, change):
    import base64
    import json
    from scripts import stage_recovery as dr

    data = base64.b64encode(b"fixture").decode()
    stage = Mock(project="one", env={})
    stage.dc.side_effect = [None, None, b"dump", json.dumps(["clip", data])]
    key = dr.AESGCM.generate_key(bit_length=256)
    calls = Mock()
    monkeypatch.setattr(dr.subprocess, "check_output", calls)
    monkeypatch.setattr(dr, "time", Obj(time=lambda: 100, monotonic=lambda: 0))
    sealed = dr.snapshot(stage, key)
    if change == "age":
        dr.time.time = lambda: 1000
    elif change == "model":
        monkeypatch.setattr(dr, "BUNDLE", {})
    else:
        stage.project = "other"
    with pytest.raises((ValueError, dr.InvalidTag)):
        dr.restore(stage, key, sealed, 60)
    calls.assert_not_called()
