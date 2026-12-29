"""Phase 7A protocol and lifecycle checks using synthetic PCM and fake recognition."""
import base64
import asyncio
import json
import uuid
from contextlib import ExitStack

import pytest
from fastapi.testclient import TestClient
from app.core import security
from starlette.websockets import WebSocketDisconnect

from app.api import streaming
from app.core.database import init_db
from app.core.config import settings
from app.main import app


def _user(client):
    email = f"stream-{uuid.uuid4().hex}@test.app"
    response = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _connect(client, sid, headers):
    ticket = client.post(f"/api/v1/audio/sessions/{sid}/stream-ticket", headers=headers)
    assert ticket.status_code == 200
    protocol = ["sv-stream-v1", f"ticket.{ticket.json()['ticket']}"]
    return client.websocket_connect(f"/api/v1/audio/sessions/{sid}/stream",
                                    headers={"origin": "http://localhost:3000"}, subprotocols=protocol)


def _send(ws, ready, kind, **fields):
    ws.send_json({"v": 1, "type": kind, "session_id": ready["session_id"],
                  "generation": ready["generation"], **fields})


def test_command_audio_is_bounded_local_and_returns_no_dictation(monkeypatch):
    init_db()
    client = TestClient(app)
    route = "/api/v1/speech/command"
    headers = {**_user(client), "Content-Type": "application/octet-stream"}
    monkeypatch.setattr(settings, "LOCAL_ASR_MODEL", "test")
    provider = object()
    monkeypatch.setattr(streaming.asr_providers, "local_provider", lambda: provider)
    readings = iter(["Start the recording.", "Stop recording!", "Cancel recording",
                     "Start a new recording.", "Please don't cancel recording."])

    async def infer(model, wav, mime, language, keywords):
        assert model is provider and mime == "audio/wav" and language == "en" and not keywords
        assert wav.startswith(b"RIFF")
        return {"text": next(readings)}

    monkeypatch.setattr(streaming.asr_orchestration, "_execute", infer)
    assert client.post(route, content=b"x").status_code == 401
    assert client.post(route, content=b"x", headers=headers).status_code == 422
    assert client.post(route, content=bytes(192001), headers=headers).status_code == 413
    for expected in ("start", "stop", "cancel", "new", None):
        response = client.post(route, content=bytes(96000), headers=headers)
        assert response.status_code == 200
        assert response.json() == {"command": expected}
        assert response.headers["cache-control"] == "no-store"


def test_protocol_rejects_invalid_and_oversized_messages():
    with pytest.raises(ValueError, match="MALFORMED_MESSAGE"):
        streaming._message("{")
    with pytest.raises(ValueError, match="MESSAGE_TOO_LARGE"):
        streaming._message("x" * (streaming.MAX_MESSAGE + 1))
    with pytest.raises(ValueError, match="INVALID_PROTOCOL"):
        streaming._message(json.dumps({"v": 2, "type": "start"}))


def test_expired_or_wrong_session_ticket_is_rejected(monkeypatch):
    key = security.marker(security.create_token(1, "fixture"))
    valid = security.issue_ticket(key, 17)
    assert security.consume_ticket(valid, 18) is None
    expired = security.issue_ticket(key, 17)
    now = security.time.monotonic()
    monkeypatch.setattr(security.time, "monotonic", lambda: now + 61)
    assert security.consume_ticket(expired, 17) is None


def test_assembly_keeps_provenance_and_prevents_overlap_duplicates():
    assembly = streaming.TranscriptAssembly()
    result = {"text": "hello world", "provider": "fake", "model_version": "1",
              "timestamps": [{"word": "hello", "start": 0, "end": 0.5},
                             {"word": "world", "start": 1, "end": 1.5}]}
    first, _ = assembly.add(result, 0, 3, 1)
    second, _ = assembly.add(result, 0, 3, 2)
    assert [s["text"] for s in first] == ["hello", "world"]
    assert second == []
    assert all(s["confirmed"] is False and s["provider"] == "fake" for s in first)


def test_auth_origin_sequence_cancel_and_no_audio_retention():
    init_db()
    client = TestClient(app)
    owner = _user(client)
    other = _user(client)
    sid = client.post("/api/v1/audio/sessions", json={"title": "stream"}, headers=owner).json()["id"]
    assert client.post(f"/api/v1/audio/sessions/{sid}/stream-ticket", headers=other).status_code == 404
    ticket = client.post(f"/api/v1/audio/sessions/{sid}/stream-ticket", headers=owner).json()["ticket"]
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/api/v1/audio/sessions/{sid}/stream",
                                      headers={"origin": "http://evil.invalid"},
                                      subprotocols=["sv-stream-v1", f"ticket.{ticket}"]) as ws:
            ws.receive_json()
    with _connect(client, sid, owner) as ws:
        ready = ws.receive_json()
        assert ready["type"] == "session_ready"
        _send(ws, ready, "start", format="pcm_s16le", sample_rate=16000,
              language="en", pause_tolerance_s=8)
        assert ws.receive_json()["state"] == "RECORDING"
        data = base64.b64encode(b"\0\0" * 4000).decode()
        _send(ws, ready, "audio_chunk", seq=1, data=data)
        assert ws.receive_json()["type"] == "chunk_ack"
        _send(ws, ready, "audio_chunk", seq=1, data=data)
        assert ws.receive_json()["duplicate"] is True
        _send(ws, ready, "pause")
        assert ws.receive_json()["state"] == "PAUSED"
        _send(ws, ready, "resume")
        assert ws.receive_json()["state"] == "RECORDING"
        _send(ws, ready, "cancel")
        assert ws.receive_json()["type"] == "cancelled"
    detail = client.get(f"/api/v1/sessions/{sid}", headers=owner).json()
    assert detail["stored_audio"] == [] and detail["items"] == []


def test_invalid_sequence_is_terminal():
    init_db()
    client = TestClient(app)
    owner = _user(client)
    sid = client.post("/api/v1/audio/sessions", json={"title": "stream"}, headers=owner).json()["id"]
    with _connect(client, sid, owner) as ws:
        ready = ws.receive_json()
        _send(ws, ready, "start", format="pcm_s16le", sample_rate=16000, language="en")
        ws.receive_json()
        _send(ws, ready, "audio_chunk", seq=2, data=base64.b64encode(b"\0\0").decode())
        error = ws.receive_json()
        assert error["type"] == "terminal_error" and error["code"] == "SEQUENCE_GAP"


def test_connection_cap_ticket_replay_and_cleanup():
    init_db()
    client = TestClient(app)
    pairs = []
    for _ in range(streaming.MAX_CONNECTIONS + 1):
        owner = _user(client)
        sid = client.post("/api/v1/audio/sessions", json={"title": "capacity"}, headers=owner).json()["id"]
        pairs.append((owner, sid))
    with ExitStack() as stack:
        for owner, sid in pairs[:streaming.MAX_CONNECTIONS]:
            ws = stack.enter_context(_connect(client, sid, owner))
            assert ws.receive_json()["type"] == "session_ready"
        assert len(streaming._active) == streaming.MAX_CONNECTIONS
        owner, sid = pairs[-1]
        with pytest.raises(WebSocketDisconnect):
            with _connect(client, sid, owner) as ws:
                ws.receive_json()
    assert len(streaming._active) == 0

    owner, sid = pairs[0]
    ticket = client.post(f"/api/v1/audio/sessions/{sid}/stream-ticket", headers=owner).json()["ticket"]
    protocols = ["sv-stream-v1", f"ticket.{ticket}"]
    with client.websocket_connect(f"/api/v1/audio/sessions/{sid}/stream",
                                  headers={"origin": "http://localhost:3000"},
                                  subprotocols=protocols) as ws:
        assert ws.receive_json()["type"] == "session_ready"
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/api/v1/audio/sessions/{sid}/stream",
                                      headers={"origin": "http://localhost:3000"},
                                      subprotocols=protocols) as ws:
            ws.receive_json()


def test_finalization_persists_only_final_text_and_no_audio(monkeypatch):
    init_db()
    client = TestClient(app)
    owner = _user(client)
    sid = client.post("/api/v1/audio/sessions", json={"title": "final"}, headers=owner).json()["id"]

    async def fake_recognize(data, mime, quality, language, keywords, allow_external, user, db):
        assert mime == "audio/wav" and not allow_external
        return {"transcript": {"text_original": "final words", "language": "en",
                "provider": "fake-asr", "model_version": "fake-1", "confidence": None,
                "timestamps": None, "evidence": {"providers": [{"name": "fake-asr"}]}},
                "response": {"text_original": "final words", "language": "en",
                             "provider": "fake-asr", "model_version": "fake-1", "uncertainty": []}}

    monkeypatch.setattr(streaming, "_recognize", fake_recognize)
    with _connect(client, sid, owner) as ws:
        ready = ws.receive_json()
        _send(ws, ready, "start", format="pcm_s16le", sample_rate=16000, language="en")
        ws.receive_json()
        _send(ws, ready, "audio_chunk", seq=1, data=base64.b64encode(b"\0\0" * 16000).decode())
        assert ws.receive_json()["type"] == "chunk_ack"
        _send(ws, ready, "finalize")
        assert ws.receive_json()["state"] == "FINALIZING"
        final = ws.receive_json()
        assert final["type"] == "final_transcript" and final["text"] == "final words"
        assert final["audio_retained"] is False
    detail = client.get(f"/api/v1/sessions/{sid}", headers=owner).json()
    assert detail["stored_audio"] == []
    assert detail["items"][0]["original"] == "final words"


def test_finalization_waits_for_active_provisional_work(monkeypatch):
    init_db()
    client = TestClient(app)
    owner = _user(client)
    sid = client.post("/api/v1/audio/sessions", json={"title": "pending window"}, headers=owner).json()["id"]
    completed = {"partial": False}

    async def slow_window(*args, **kwargs):
        await asyncio.sleep(0.15)
        completed["partial"] = True
        return {"text": "working", "timestamps": [], "provider": "fake", "model_version": "1"}

    async def fake_recognize(data, mime, quality, language, keywords, allow_external, user, db):
        assert completed["partial"] is True
        return {"transcript": {"text_original": "final words", "language": "en",
                "provider": "fake", "model_version": "1", "confidence": None,
                "timestamps": None, "evidence": {"providers": [{"name": "fake"}]}},
                "response": {"text_original": "final words", "language": "en",
                             "provider": "fake", "model_version": "1", "uncertainty": []}}

    monkeypatch.setattr(streaming.settings, "LOCAL_ASR_MODEL", "configured")
    monkeypatch.setattr(streaming.asr_providers, "local_provider", lambda: object())
    monkeypatch.setattr(streaming.asr_orchestration, "_execute", slow_window)
    monkeypatch.setattr(streaming, "_recognize", fake_recognize)
    with _connect(client, sid, owner) as ws:
        ready = ws.receive_json()
        _send(ws, ready, "start", format="pcm_s16le", sample_rate=16000, language="en")
        ws.receive_json()
        chunk = base64.b64encode(b"\0\0" * 16000).decode()
        for seq in (1, 2):
            _send(ws, ready, "audio_chunk", seq=seq, data=chunk)
            assert ws.receive_json()["type"] == "chunk_ack"
        _send(ws, ready, "finalize")
        assert ws.receive_json()["state"] == "FINALIZING"
        assert ws.receive_json()["type"] == "final_transcript"
    assert completed["partial"] is True


@pytest.mark.parametrize("event,code", [
    ({"type": "audio_chunk", "seq": 1, "data": "not-base64"}, "INVALID_AUDIO"),
    ({"type": "audio_chunk", "seq": 1, "data": base64.b64encode(b"\0" * 32002).decode()}, "INVALID_AUDIO"),
    ({"type": "audio_chunk", "seq": 1, "data": base64.b64encode(b"\0\0").decode(),
      "generation": "old"}, "STALE_SESSION"),
])
def test_invalid_audio_and_stale_generation_are_terminal(event, code):
    init_db()
    client = TestClient(app)
    owner = _user(client)
    sid = client.post("/api/v1/audio/sessions", json={"title": "invalid"}, headers=owner).json()["id"]
    with _connect(client, sid, owner) as ws:
        ready = ws.receive_json()
        _send(ws, ready, "start", format="pcm_s16le", sample_rate=16000, language="en")
        ws.receive_json()
        _send(ws, ready, event["type"], **{key: value for key, value in event.items() if key != "type"})
        error = ws.receive_json()
        assert error["type"] == "terminal_error" and error["code"] == code
