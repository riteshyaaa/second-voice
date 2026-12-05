"""Phase 0 hostile-upload checks; no provider or private recording is used."""
import asyncio
import io
import wave
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.core.database import init_db
from app.middleware.upload_limits import UploadLimitsMiddleware
from app.services.audio_service import MAX_BYTES


def _wav(seconds=1):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(b"\0\0" * 16000 * seconds)
    return buffer.getvalue()


async def _asgi_request(chunks, headers=(), downstream=None):
    async def normal_app(_scope, _receive, send):
        await send({"type": "http.response.start", "status": 204, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    middleware = UploadLimitsMiddleware(downstream or normal_app)
    messages = list(chunks)
    sent = []

    async def receive():
        return messages.pop(0) if messages else {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": "/api/v1/audio/sessions/1/audio",
             "headers": list(headers), "query_string": b""}
    await middleware(scope, receive, send)
    return sent[0]["status"] if sent else None


def test_stream_size_enforced_without_or_with_misleading_length():
    payload = b"x" * (MAX_BYTES + 1)
    chunks = [{"type": "http.request", "body": payload, "more_body": False}]
    assert asyncio.run(_asgi_request(chunks)) == 413
    assert asyncio.run(_asgi_request(chunks, [(b"content-length", b"1")])) == 413
    assert asyncio.run(_asgi_request(chunks, [(b"content-length", str(MAX_BYTES + 1).encode())])) == 413


def test_interrupted_upload_never_reaches_handler():
    called = []

    async def downstream(*_args):
        called.append(True)

    chunks = [{"type": "http.request", "body": b"part", "more_body": True},
              {"type": "http.disconnect"}]
    assert asyncio.run(_asgi_request(chunks, downstream=downstream)) is None
    assert called == []


def test_concurrent_uploads_are_bounded():
    async def run():
        release = asyncio.Event()
        entered = asyncio.Event()
        active = 0

        async def slow_app(_scope, _receive, send):
            nonlocal active
            active += 1
            if active == 4:
                entered.set()
            await release.wait()
            await send({"type": "http.response.start", "status": 204, "headers": []})
            await send({"type": "http.response.body", "body": b""})

        middleware = UploadLimitsMiddleware(slow_app)

        async def request():
            sent = []

            async def receive():
                return {"type": "http.request", "body": b"x", "more_body": False}

            async def send(message):
                sent.append(message)

            scope = {"type": "http", "method": "POST", "path": "/api/v1/audio/sessions/1/audio",
                     "headers": [], "query_string": b""}
            await middleware(scope, receive, send)
            return sent[0]["status"]

        tasks = [asyncio.create_task(request()) for _ in range(4)]
        await asyncio.wait_for(entered.wait(), timeout=2)
        rejected = await request()
        release.set()
        completed = await asyncio.gather(*tasks)
        return rejected, completed

    rejected, completed = asyncio.run(run())
    assert rejected == 429
    assert completed == [204] * 4


def test_processing_deadline_returns_accessible_error():
    async def run():
        async def slow_app(_scope, _receive, _send):
            await asyncio.sleep(0.1)

        async def receive():
            return {"type": "http.request", "body": b"x", "more_body": False}

        sent = []

        async def send(message):
            sent.append(message)

        middleware = UploadLimitsMiddleware(slow_app)
        middleware.PROCESS_DEADLINE_S = 0.01
        scope = {"type": "http", "method": "POST", "path": "/api/v1/audio/sessions/1/audio",
                 "headers": [], "query_string": b""}
        await middleware(scope, receive, send)
        return sent

    sent = asyncio.run(run())
    assert sent[0]["status"] == 504
    assert b"AUDIO_PROCESSING_TIMEOUT" in sent[1]["body"]


def test_multipart_field_and_file_count_and_invalid_audio(tmp_path, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    init_db()
    client = TestClient(app)
    auth = client.post("/api/v1/auth/register", json={"email": f"upload-limits-{uuid4().hex}@test.app", "password": "password123"})
    assert auth.status_code == 200
    headers = {"Authorization": f"Bearer {auth.json()['access_token']}"}
    session = client.post("/api/v1/audio/sessions", json={"title": "test"}, headers=headers).json()["id"]
    url = f"/api/v1/transcription/file?session_id={session}"

    many_fields = [(f"f{i}", (None, "a")) for i in range(5)]
    many_fields.append(("file", ("test.wav", _wav(), "audio/wav")))
    assert client.post(url, files=many_fields, headers=headers).status_code == 400
    two_files = [("file", ("one.wav", _wav(), "audio/wav")),
                 ("file", ("two.wav", _wav(), "audio/wav"))]
    assert client.post(url, files=two_files, headers=headers).status_code == 400
    huge_field = [("context", (None, "a" * (64 * 1024 + 1))),
                  ("file", ("test.wav", _wav(), "audio/wav"))]
    assert client.post(url, files=huge_field, headers=headers).status_code == 413
    malformed = client.post(url, content=b"--no-closing-boundary", headers={**headers,
                            "Content-Type": "multipart/form-data; boundary=missing"})
    assert malformed.status_code in (400, 422)
    invalid = client.post(url, files={"file": ("bad.wav", b"invalid", "audio/wav")}, headers=headers)
    assert invalid.status_code == 415
    assert list(tmp_path.iterdir()) == []


def test_wav_duration_limit():
    from app.services.audio_service import normalize_to_wav16k

    try:
        normalize_to_wav16k(_wav(61), "audio/wav")
    except ValueError as exc:
        assert "processing limit" in str(exc)
    else:
        raise AssertionError("61-second audio was accepted")


def test_normalization_timeout_leaves_no_stored_audio(tmp_path, monkeypatch):
    import time
    from app.core.config import settings
    from app.services import audio_service

    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(audio_service, "NORMALIZE_TIMEOUT_S", 0.001)
    original = audio_service.normalize_to_wav16k

    def slow(data, mime):
        time.sleep(0.05)
        return original(data, mime)

    monkeypatch.setattr(audio_service, "normalize_to_wav16k", slow)
    init_db()
    client = TestClient(app)
    auth = client.post("/api/v1/auth/register", json={"email": f"audio-timeout-{uuid4().hex}@test.app",
                                                       "password": "password123"}).json()
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    session = client.post("/api/v1/audio/sessions", json={"title": "timeout"}, headers=headers).json()["id"]
    response = client.post(f"/api/v1/audio/sessions/{session}/audio", content=_wav(),
                           headers={**headers, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "AUDIO_PROCESSING_TIMEOUT"
    assert list(tmp_path.iterdir()) == []


def test_mime_signature_mismatch_is_rejected_without_storage(tmp_path, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    init_db()
    client = TestClient(app)
    auth = client.post("/api/v1/auth/register", json={"email": f"audio-mismatch-{uuid4().hex}@test.app",
                                                       "password": "password123"}).json()
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    session = client.post("/api/v1/audio/sessions", json={"title": "mismatch"}, headers=headers).json()["id"]
    response = client.post(f"/api/v1/audio/sessions/{session}/audio", content=_wav(),
                           headers={**headers, "Content-Type": "audio/mpeg", "X-Audio-Storage-Consent": "true"})
    assert response.status_code == 415
    assert list(tmp_path.iterdir()) == []
