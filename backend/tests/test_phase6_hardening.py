"""Deterministic transport and confirmation checks; no live provider calls."""
import asyncio

import httpx
import pytest

from app.services import meta_http, muse_spark_service
from app.services import reconstruction_service


def test_medication_and_emergency_terms_prompt_review_across_languages():
    cases = [
        ("Take aspirin 5 mg", "Take ibuprofen 5 mg"),
        ("मुझे दवाई चाहिए", "मुझे पानी चाहिए"),
        ("dawai abhi do", "paani abhi do"),
        ("Call the doctor", "Call the hospital"),
    ]
    for original, changed in cases:
        assert any("medical" in flag or "medication" in flag
                   for flag in reconstruction_service.violates_guards(original, changed))


def test_transport_stops_reading_at_response_cap(monkeypatch):
    seen = []

    class Body(httpx.AsyncByteStream):
        async def __aiter__(self):
            for chunk in (b"1234", b"5678", b"unread"):
                seen.append(chunk)
                yield chunk

    transport = httpx.MockTransport(lambda request: httpx.Response(200, stream=Body()))
    client_class = httpx.AsyncClient
    monkeypatch.setattr(meta_http.httpx, "AsyncClient",
                        lambda **kw: client_class(transport=transport, **kw))
    with pytest.raises(meta_http.MetaResponseTooLarge):
        asyncio.run(meta_http.meta_post("https://example.invalid/responses", label="spark",
                    model="test", headers={}, timeout_s=1, content={"json": {}},
                    max_response_bytes=6))
    assert seen == [b"1234", b"5678"]


def test_provider_output_rejects_unexpected_structure():
    for invalid in ({"output": "text"}, {"output": ["text"]},
                    {"output": [{"type": "message", "content": "text"}]},
                    {"output": [{"type": "message", "content": [{"type": "text", "text": 7}]}]}):
        with pytest.raises(ValueError):
            muse_spark_service._extract_text(invalid)


def test_transport_task_cancel_closes_stream(monkeypatch):
    entered = asyncio.Event()
    closed = asyncio.Event()

    class Body(httpx.AsyncByteStream):
        async def __aiter__(self):
            entered.set()
            await asyncio.Event().wait()
            yield b"unreachable"

        async def aclose(self):
            closed.set()

    transport = httpx.MockTransport(lambda request: httpx.Response(200, stream=Body()))
    client_class = httpx.AsyncClient
    monkeypatch.setattr(meta_http.httpx, "AsyncClient",
                        lambda **kw: client_class(transport=transport, **kw))

    async def run():
        task = asyncio.create_task(meta_http.meta_post("https://example.invalid/responses",
                    label="spark", model="test", headers={}, timeout_s=1,
                    content={"json": {}}, max_response_bytes=8))
        await asyncio.wait_for(entered.wait(), 1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert closed.is_set()

    asyncio.run(run())


def test_stale_and_duplicate_confirmation_are_rejected(monkeypatch):
    from fastapi.testclient import TestClient
    from app.core.database import init_db
    from app.main import app
    from test_audio_utils import valid_wav

    init_db()
    client = TestClient(app)
    auth = client.post("/api/v1/auth/register", json={
        "email": "phase6-hardening@test.app", "password": "password123"})
    if auth.status_code == 409:
        auth = client.post("/api/v1/auth/login", json={
            "email": "phase6-hardening@test.app", "password": "password123"})
    headers = {"Authorization": f"Bearer {auth.json()['access_token']}"}
    session = client.post("/api/v1/audio/sessions", json={"title": "hardening"}, headers=headers).json()
    audio = client.post(f"/api/v1/audio/sessions/{session['id']}/audio", content=valid_wav(),
                        headers={**headers, "Content-Type": "audio/wav",
                                 "X-Audio-Storage-Consent": "true"}).json()
    transcript = client.post("/api/v1/transcription/manual", params={
        "audio_id": audio["audio_id"], "manual_transcript": "Call Aarav tomorrow", "language": "en"},
        headers=headers).json()
    tid = transcript["transcript_id"]
    old = client.post("/api/v1/reconstruction", json={"transcript_id": tid}, headers=headers).json()
    new = client.post("/api/v1/reconstruction", json={"transcript_id": tid}, headers=headers).json()
    stale = client.post("/api/v1/confirmation", json={
        "suggestion_id": old["suggestion_id"], "final_text": old["proposed_text"]}, headers=headers)
    assert stale.status_code == 409
    assert stale.json()["detail"]["code"] == "STALE_SUGGESTION"
    exact = "Call Aarav tomorrow"
    accepted = client.post("/api/v1/confirmation", json={
        "suggestion_id": new["suggestion_id"], "final_text": exact,
        "source": "accepted"}, headers=headers)
    assert accepted.status_code == 200, accepted.text
    duplicate = client.post("/api/v1/confirmation", json={
        "suggestion_id": new["suggestion_id"], "final_text": "Call someone else"}, headers=headers)
    assert duplicate.status_code == 409
    spoken = client.post("/api/v1/speech/synthesize", json={
        "approved_message_id": accepted.json()["approved_message_id"]}, headers=headers)
    assert spoken.status_code == 200, spoken.text
    assert spoken.json()["confirmed_text"] == exact

    # A disconnected caller cancels the running provider coroutine and leaves
    # an ineligible request row, while the original source stays unchanged.
    from fastapi import HTTPException
    from app import models, schemas
    from app.api import reconstruction as route
    from app.core.database import SessionLocal

    with SessionLocal() as db:
        msg = db.get(models.ApprovedMessage, accepted.json()["approved_message_id"])
        assert msg.source == ("accepted" if exact == new["proposed_text"].strip() else "edited")

    cancelled = []

    async def waiting(*args, **kwargs):
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.append(True)

    class Disconnected:
        async def is_disconnected(self):
            await asyncio.sleep(0.01)
            return True

    monkeypatch.setattr(route.reconstruction_service, "suggest", waiting)
    with SessionLocal() as db:
        user = db.query(models.User).filter_by(email="phase6-hardening@test.app").one()
        with pytest.raises(HTTPException) as error:
            asyncio.run(route.reconstruct(schemas.ReconstructIn(transcript_id=tid),
                                          Disconnected(), user, db))
        assert error.value.status_code == 499
        assert cancelled
        latest = db.query(models.Suggestion).filter_by(transcript_id=tid).order_by(
            models.Suggestion.id.desc()).first()
        assert latest.status == "cancelled" and latest.proposed_text == ""
        assert db.get(models.Transcript, tid).text_original == exact

    async def concurrent():
        started = asyncio.Event()
        release = asyncio.Event()
        calls = 0

        async def delayed(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 1:
                started.set()
                await release.wait()
            from app.core.providers import ProviderStatus
            return (route.reconstruction_service.rules_only_suggestion(exact, {}),
                    ProviderStatus("dev-fallback", "rules-v1.2", False, "test"))

        class Connected:
            async def is_disconnected(self):
                await asyncio.sleep(0.05)
                return False

        monkeypatch.setattr(route.reconstruction_service, "suggest", delayed)
        with SessionLocal() as first_db, SessionLocal() as second_db:
            first_user = first_db.query(models.User).filter_by(email="phase6-hardening@test.app").one()
            second_user = second_db.query(models.User).filter_by(email="phase6-hardening@test.app").one()
            first = asyncio.create_task(route.reconstruct(
                schemas.ReconstructIn(transcript_id=tid), Connected(), first_user, first_db))
            await asyncio.wait_for(started.wait(), 2)
            second = await route.reconstruct(
                schemas.ReconstructIn(transcript_id=tid), Connected(), second_user, second_db)
            release.set()
            with pytest.raises(HTTPException) as stale_error:
                await first
            assert stale_error.value.status_code == 409
            assert stale_error.value.detail["code"] == "STALE_RECONSTRUCTION"
            return second["suggestion_id"]

    latest_id = asyncio.run(concurrent())
    with SessionLocal() as db:
        assert db.get(models.Suggestion, latest_id).status == "pending"
        assert db.query(models.Suggestion).filter_by(transcript_id=tid, status="superseded").count() == 1
