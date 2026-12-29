"""Phase 7A request-only, bounded WebSocket speech transport (protocol v1)."""
import asyncio
import base64
import binascii
import io
import json
import re
import secrets
import time
from ..core import telemetry as t
from ..core.logging import new_trace
import wave

from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from ..core.security import consume_ticket, issue_ticket, identity
from sqlalchemy.orm import Session

from .. import models
from ..core import coordination as coord
from ..core.config import settings
from ..core.database import SessionLocal, get_db
from ..core.security import account_tag
from ..core.deps import current_user, expensive_operation
from ..core.ratelimit import rate_limit
from ..services import asr_orchestration, asr_providers, audio_intelligence, audio_service
from .transcription import _recognize, _routing
from typing import get_args
from ..schemas import RecognitionProvider

router = APIRouter(prefix="/api/v1", tags=["streaming"])
RATE = 16000
MAX_AUDIO = audio_service.MAX_DECODED_BYTES
MAX_CHUNK = 32000  # one second, mono signed 16-bit PCM
MAX_MESSAGE = 45000
MAX_CONNECTIONS = 4  # shared on PostgreSQL; deployment must also cap upstream WebSocket frames
IDLE_SECONDS = 30
_active: dict[int, "StreamSession"] = {}


def _wav(pcm: bytes) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(RATE)
        writer.writeframes(pcm)
    return out.getvalue()


@router.post("/speech/command")
async def recording_command(request: Request, response: Response,
                            user: models.User = Depends(expensive_operation)):
    """Short mono PCM utterance. Local model only, no history or original text returned."""
    rate_limit(request)
    if not settings.LOCAL_ASR_MODEL.strip():
        raise HTTPException(503, "Local recognition unavailable.")
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415, "Expected 16 kHz signed 16-bit mono PCM.")
    pcm = bytearray()
    async for chunk in request.stream():
        if len(pcm) + len(chunk) > RATE * 2 * 6:
            raise HTTPException(413, "Command audio exceeds six seconds.")
        pcm.extend(chunk)
    if len(pcm) < RATE // 2 or len(pcm) % 2:
        raise HTTPException(422, "Invalid command audio.")
    try:
        result = await asr_orchestration._execute(
            asr_providers.local_provider(), _wav(bytes(pcm)), "audio/wav", "en", [])
    except (ValueError, asr_providers.ASRFailure) as exc:
        raise HTTPException(503, "Local recognition unavailable.") from exc
    response.headers["Cache-Control"] = "no-store"
    words = " ".join(re.sub(r"[.,!?;:]", " ", result["text"].lower()).split())
    match = re.fullmatch(r"(?:please )?(start|stop|cancel) (?:(?:the|a|my) )?(new )?recording(?: please)?", words)
    command = None
    if match and not result.get("abstained"):
        if not match[2]:
            command = match[1]
        elif match[1] == "start":
            command = "new"
    return {"command": command}


@router.post("/audio/sessions/{session_id}/stream-ticket")
def stream_ticket(request: Request, session_id: int, user: models.User = Depends(current_user),
                  db: Session = Depends(get_db)):
    owned = db.query(models.CommSession.id).filter(
        models.CommSession.id == session_id, models.CommSession.user_id == user.id).first()
    if not owned:
        raise HTTPException(status_code=404, detail="Session not found")
    ticket = issue_ticket(request.state.session_key, session_id)
    t.link(ticket)
    t.observe("ticket", event=True)
    return {"ticket": ticket, "expires_in_s": 60, "protocol": 1}


class CancelStream(BaseModel):
    generation: str = Field(pattern=r"^[a-zA-Z0-9_-]{11}$")


def _lease_key(key: str, session_id: int, generation: str) -> str:
    return coord.digest(f"stream:{key}:{session_id}:{generation}")


@router.post("/audio/sessions/{session_id}/stream-cancel")
def cancel_stream(request: Request, session_id: int, body: CancelStream,
                  user: models.User = Depends(current_user)):
    """Fence future publications after a lost socket. Already committed rows remain."""
    key = request.state.session_key
    if not coord.shared:
        raise HTTPException(409, "Use the active socket to cancel.")
    token = _lease_key(key, session_id, body.generation)
    if not coord.cancel_stream(key, user.id, account_tag(user.password_hash), token):
        raise HTTPException(404, "Stream unavailable")
    return {"lease_released": True}


def _message(raw: str) -> dict:
    if len(raw.encode("utf-8")) > MAX_MESSAGE:
        raise ValueError("MESSAGE_TOO_LARGE")
    try:
        m = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ValueError("MALFORMED_MESSAGE") from exc
    if not isinstance(m, dict) or m.get("v") != 1 or not isinstance(m.get("type"), str):
        raise ValueError("INVALID_PROTOCOL")
    return m


class TranscriptAssembly:
    """Provenance-labelled working segments. Stability means unchanged by this assembler, not correctness."""
    def __init__(self):
        self.stable_until = 0.0
        self.segments: list[dict] = []

    def add(self, result: dict, start_s: float, end_s: float, revision: int) -> tuple[list[dict], str]:
        words = result.get("timestamps") or []
        cutoff = max(start_s, end_s - 1.0)
        new: list[dict] = []
        if isinstance(words, list):
            for word in words:
                if not isinstance(word, dict):
                    continue
                try:
                    begin = start_s + float(word["start"])
                    finish = start_s + float(word["end"])
                except (KeyError, TypeError, ValueError):
                    continue
                content = str(word.get("word", "")).strip()
                if not content or begin < self.stable_until - 0.05 or finish > cutoff or finish <= begin:
                    continue
                new.append({"segment_id": f"r{revision}w{len(new)}", "text": content,
                            "start_s": round(begin, 3), "end_s": round(finish, 3),
                            "provider": result.get("provider"), "model_version": result.get("model_version"),
                            "revision": revision, "stable": True, "confirmed": False})
        if new:
            self.segments.extend(new)
            self.stable_until = max(item["end_s"] for item in new)
        provisional = " ".join((result.get("text") or "").split())
        return new, provisional


class StreamSession:
    def __init__(self, ws: WebSocket, user_id: int, session_id: int, tag: str, key: str):
        self.key = key
        self.account = tag
        self.ws, self.user_id, self.session_id = ws, user_id, session_id
        self.id = secrets.token_urlsafe(12)
        self.generation = secrets.token_urlsafe(8)
        self.state = "CONNECTING"
        self.pcm = bytearray()
        self.sequence = 0
        self.event_sequence = 0
        self.revision = 0
        self.final_requested = asyncio.Event()
        self.partial_task: asyncio.Task | None = None
        self.final_task: asyncio.Task | None = None
        self.next_window = 64000  # first provisional after 2 seconds
        self.provisional = ""
        self.assembly = TranscriptAssembly()
        self.closed = False
        self.lease = ""
        self.ingesting = False
        self.first = True
        self.finalizing = self.capture_started = self.started = time.monotonic()
        self.language = "auto"
        self.allow_external = False
        self.asr_provider = None
        self.tiny_hindi = False
        self.enhance_audio = False
        self.pause_tolerance = 4.0

    def authorized(self, renew=False):
        if not coord.shared:
            return identity(self.key) == (self.user_id, self.account)
        with coord.transaction() as conn:
            return coord.stream_valid(conn, self.key, self.user_id, self.account, self.lease, renew)

    async def emit(self, kind: str, **fields):
        if self.closed:
            return
        if not self.authorized():
            self.closed = True
            await self.ws.close(code=1008)
            return
        self.event_sequence += 1
        await self.ws.send_json({"v": 1, "type": kind, "session_id": self.id,
                                 "generation": self.generation, "event_seq": self.event_sequence, **fields})
        now = time.monotonic()
        if kind == "provisional_transcript" and self.first:
            self.first = False
            t.observe("provisional", "ok", now-self.capture_started, event=True)
        elif kind == "final_transcript":
            t.observe("final", "ok", now-self.finalizing, event=True)
            t.observe("stream", "ok", now-self.capture_started)
        elif kind in {"terminal_error", "recoverable_error", "cancelled"}:
            t.observe("stream", "cancelled" if kind == "cancelled" else "failed", event=True)

    async def error(self, code: str, *, terminal: bool = False):
        await self.emit("terminal_error" if terminal else "recoverable_error", code=code,
                        message={"ASR_BUSY": "Recognition is busy. You can continue recording or use batch recording.",
                                 "ASR_MODEL_UNAVAILABLE": "Local live recognition is unavailable. Batch recording remains available.",
                                 "ASR_FALLBACK_NO_KEY": "No configured recognition provider is available. Type your words or use the board.",
                                 "INVALID_AUDIO": "Audio format or chunk is invalid.",
                                 "LIMIT": "Recording limit reached. Finish this message or use another route."}.get(
                                     code, "Streaming could not continue. Use batch recording, typing, or the board."))

    async def partial(self, end: int, revision: int):
        # Coalesce follow-up windows during burst uploads. A final always
        # decodes the full clip. Never delay the first provisional.
        if revision > 1:
            try:
                await asyncio.wait_for(self.final_requested.wait(), timeout=0.25)
                return
            except asyncio.TimeoutError:
                pass
            if self.closed or revision != self.revision:
                return
        # Snapshot a bounded window. Never repeatedly transcribe the entire growing clip.
        start = max(0, end - 8 * RATE * 2)
        window = bytes(self.pcm[start:end])
        try:
            from ..services.asr_socket import partial
            partial.set(True)  # scoped to this provisional task
            provider = (asr_providers.get_provider("local-tinyasr")
                        if self.tiny_hindi else asr_providers.local_provider())
            result = await asr_orchestration._execute(provider, _wav(window), "audio/wav", self.language, [])
        except ValueError:
            if not self.closed and revision == self.revision:
                await self.error("ASR_MODEL_UNAVAILABLE")
            return
        except asr_providers.ASRFailure as exc:
            if not self.closed and revision == self.revision:
                await self.error(exc.code)
            return
        except asyncio.CancelledError:
            raise
        except Exception:
            if not self.closed and revision == self.revision:
                await self.error("ASR_UNAVAILABLE")
            return
        if self.closed or self.state not in {"RECORDING", "PAUSED"} or revision != self.revision:
            t.observe("publication", "stale", event=True)
            return
        new_segments, text = self.assembly.add(result, start / (RATE * 2), end / (RATE * 2), revision)
        if not text:
            return
        # Window output is replaceable. No word is promoted to confirmed evidence.
        self.provisional = text
        await self.emit("provisional_transcript", revision=revision, text=text,
                        segment_id=f"w{start // (RATE * 2)}-{end // (RATE * 2)}",
                        start_s=start / (RATE * 2), end_s=end / (RATE * 2),
                        provider=result.get("provider"), model_version=result.get("model_version"),
                        stable=False, stable_segments=new_segments,
                        uncertainty="Unconfirmed recognition hypothesis")

    async def handle(self, m: dict):
        kind = m["type"]
        if m.get("session_id") != self.id or m.get("generation") != self.generation:
            raise ValueError("STALE_SESSION")
        if kind == "ping":
            await self.emit("pong")
            return
        if kind == "cancel":
            self.state = "CANCELLED"
            self.revision += 1
            self.pcm.clear()
            if self.partial_task:
                self.partial_task.cancel()
            if self.final_task:
                self.final_task.cancel()
            await self.emit("cancelled")
            self.closed = True
            await self.ws.close(code=1000)
            return
        if kind == "start":
            if self.state != "CONNECTING" or m.get("format") != "pcm_s16le" or m.get("sample_rate") != RATE:
                raise ValueError("INVALID_START")
            self.capture_started = time.monotonic()
            language = m.get("language", "auto")
            if language not in {"auto", "en", "hi", "hinglish"}:
                raise ValueError("UNSUPPORTED_LANGUAGE")
            tolerance = m.get("pause_tolerance_s", 4)
            if not isinstance(tolerance, (int, float)) or not 0.2 <= tolerance <= 10:
                raise ValueError("INVALID_PAUSE_TOLERANCE")
            if not isinstance(m.get("allow_external_processing", False), bool):
                raise ValueError("INVALID_PERMISSION")
            provider = m.get("asr_provider")
            if provider is not None and provider not in get_args(RecognitionProvider):
                raise ValueError("INVALID_PROVIDER")
            if provider == "local-tinyasr" and language != "hi":
                raise ValueError("UNSUPPORTED_LANGUAGE")
            self.tiny_hindi = language == "hi" and (provider == "local-tinyasr" or
                (provider != "local-whisper" and bool(settings.LOCAL_TINYASR_DIR.strip())))
            if provider and provider not in {"local-whisper", "local-tinyasr"} and not m.get("allow_external_processing"):
                raise ValueError("EXTERNAL_PROCESSING_CONSENT_REQUIRED")
            if not isinstance(m.get("enhance_audio", False), bool):
                raise ValueError("INVALID_PROCESSING")
            self.asr_provider = provider
            self.enhance_audio = m.get("enhance_audio", False)
            if coord.shared:
                try:
                    coord.reserve("recording", self.user_id, self.key, 12, MAX_CONNECTIONS, 1, self.lease)
                    self.ingesting = True
                except HTTPException:
                    raise ValueError("LIMIT") from None
            self.language, self.pause_tolerance = language, float(tolerance)
            self.allow_external = m.get("allow_external_processing", False)
            self.state = "RECORDING"
            await self.emit("processing_state", state=self.state, sample_rate=RATE,
                            incremental_provider="local-tinyasr" if self.tiny_hindi else ("local-whisper" if settings.LOCAL_ASR_MODEL else None),
                            max_chunk_bytes=MAX_CHUNK, max_audio_bytes=MAX_AUDIO)
            return
        if kind in {"pause", "resume"}:
            expected = "RECORDING" if kind == "pause" else "PAUSED"
            if self.state != expected:
                raise ValueError("INVALID_STATE")
            self.state = "PAUSED" if kind == "pause" else "RECORDING"
            await self.emit("processing_state", state=self.state)
            return
        if kind == "audio_chunk":
            if self.state != "RECORDING":
                raise ValueError("INVALID_STATE")
            seq = m.get("seq")
            if type(seq) is not int or seq < 1:
                raise ValueError("INVALID_SEQUENCE")
            if seq <= self.sequence:
                await self.emit("chunk_ack", seq=seq, duplicate=True, accepted_bytes=len(self.pcm))
                return
            if seq != self.sequence + 1:
                raise ValueError("SEQUENCE_GAP")
            encoded = m.get("data")
            if not isinstance(encoded, str) or len(encoded) > 43000:
                raise ValueError("INVALID_AUDIO")
            try:
                data = base64.b64decode(encoded, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise ValueError("INVALID_AUDIO") from exc
            if not data or len(data) > MAX_CHUNK or len(data) % 2:
                raise ValueError("INVALID_AUDIO")
            if len(self.pcm) + len(data) > MAX_AUDIO or time.monotonic() - self.started > 180:
                await self.error("LIMIT", terminal=True)
                self.closed = True
                await self.ws.close(code=1009)
                return
            if coord.shared:
                try:
                    coord.rate("chunk", self.account, 1500)
                except HTTPException:
                    raise ValueError("LIMIT") from None
            self.pcm.extend(data)
            self.sequence = seq
            await self.emit("chunk_ack", seq=seq, accepted_bytes=len(self.pcm))
            if (self.tiny_hindi or settings.LOCAL_ASR_MODEL) and len(self.pcm) >= self.next_window and (self.partial_task is None or self.partial_task.done()):
                self.revision += 1
                self.partial_task = asyncio.create_task(self.partial(len(self.pcm), self.revision))
                self.next_window = len(self.pcm) + 4 * RATE * 2
            return
        if kind == "finalize":
            if self.state not in {"RECORDING", "PAUSED"} or not self.pcm:
                raise ValueError("INVALID_STATE")
            self.finalizing = time.monotonic()
            if self.ingesting:
                coord.release("recording", self.lease)
                self.ingesting = False
            self.final_requested.set()
            self.state = "FINALIZING"
            self.revision += 1
            await self.emit("processing_state", state=self.state)
            self.final_task = asyncio.create_task(self.finish())
            return
        raise ValueError("UNKNOWN_EVENT")

    async def finish(self):
        revision = self.revision
        data = _wav(bytes(self.pcm))
        self.pcm.clear()
        try:
            if self.tiny_hindi and self.partial_task and not self.partial_task.done():
                self.partial_task.cancel()
                await asyncio.gather(self.partial_task, return_exceptions=True)
            # Let an already-running native window release the shared model lock.
            # Cancelling its asyncio wrapper does not interrupt CTranslate2.
            if self.partial_task and not self.partial_task.done():
                try:
                    await asyncio.wait_for(asyncio.shield(self.partial_task), timeout=25)
                except asyncio.TimeoutError:
                    await self.error("ASR_BUSY", terminal=True)
                    self.state = "FAILED"
                    return
            normalized = await audio_service.normalize_async(data, "audio/wav")
            quality = audio_intelligence.analyze_recording(normalized, "wav", pause_tolerance_s=self.pause_tolerance)
            with SessionLocal() as db:
                owned = db.query(models.CommSession.id).filter(
                    models.CommSession.id == self.session_id,
                    models.CommSession.user_id == self.user_id).first()
                user = db.get(models.User, self.user_id)
                if not owned or user is None or account_tag(user.password_hash) != self.account or identity(self.key) is None:
                    raise ValueError("SESSION_UNAVAILABLE")
                result = await _recognize(data, "audio/wav", quality, self.language, [],
                                          self.allow_external, user, db,
                                          **_routing(self.asr_provider, self.enhance_audio))
                if self.closed or revision != self.revision:
                    t.observe("publication", "stale", event=True)
                    return
                # Account/session revocation may have happened during provider work.
                still_owned = db.query(models.CommSession.id).filter(
                    models.CommSession.id == self.session_id,
                    models.CommSession.user_id == self.user_id).with_for_update().first()
                still_user = db.query(models.User.password_hash).filter(models.User.id == self.user_id).scalar()
                if not still_user or account_tag(still_user) != self.account or not still_owned or identity(self.key) is None:
                    raise ValueError("SESSION_UNAVAILABLE")
                if coord.shared and not coord.stream_valid(db, self.key, self.user_id, self.account, self.lease):
                    t.observe("publication", "stale", event=True)
                    raise ValueError("SESSION_UNAVAILABLE")
                asset = models.AudioAsset(session_id=self.session_id, file_path="", mime="audio/wav",
                                          duration_s=quality["duration_s"], quality=quality, consent_stored=False)
                db.add(asset)
                db.flush()
                transcript = models.Transcript(audio_id=asset.id, **result["transcript"])
                db.add(transcript)
                db.commit()
                db.refresh(transcript)
                await self.emit("final_transcript", transcript_id=transcript.id,
                                text=result["response"]["text_original"], language=result["response"]["language"],
                                reported_language=result["response"].get("reported_language", result["response"]["language"]),
                                provider=result["response"]["provider"],
                                processing=result["response"].get("processing"),
                                selected_candidate=result["response"].get("selected_candidate", "primary"),
                                model_version=result["response"]["model_version"],
                                uncertainty=result["response"]["uncertainty"],
                                revision=self.revision, audio_retained=False)
            self.state = "REVIEW_REQUIRED"
            await self.emit("processing_state", state=self.state)
        except asyncio.CancelledError:
            return
        except Exception as exc:
            code = exc.detail.get("code", "FINALIZATION_FAILED") if isinstance(exc, HTTPException) and isinstance(exc.detail, dict) else "FINALIZATION_FAILED"
            await self.error(code, terminal=True)
            self.state = "FAILED"
        finally:
            self.closed = True
            try:
                await self.ws.close(code=1000)
            except RuntimeError:
                pass


@router.websocket("/audio/sessions/{session_id}/stream")
async def stream(ws: WebSocket, session_id: int):
    t.trace.set(new_trace())
    t.correlation.set("")
    origin = ws.headers.get("origin")
    allowed = {value.strip() for value in settings.CORS_ORIGINS.split(",")}
    if origin not in allowed or (settings.APP_ENV == "production" and ws.url.scheme != "wss"):
        await ws.close(code=1008)
        return
    protocols = ws.scope.get("subprotocols") or []
    if len(protocols) != 2 or protocols[0] != "sv-stream-v1" or not protocols[1].startswith("ticket."):
        await ws.close(code=1008)
        return
    try:
        decoded = consume_ticket(protocols[1][7:], session_id)
    except HTTPException:
        await ws.close(code=1013)
        return
    if decoded is None:
        t.observe("auth", "unauthorized", event=True)
        await ws.close(code=1008)
        return
    t.link(protocols[1][7:])
    t.observe("coordination", event=True)
    user_id, tag, key = decoded
    with SessionLocal() as db:
        owned = db.query(models.CommSession.id).filter(
            models.CommSession.id == session_id, models.CommSession.user_id == user_id).first()
        user = db.get(models.User, user_id)
    if (not owned or user is None or account_tag(user.password_hash) != tag
            or len(_active) >= MAX_CONNECTIONS or user_id in _active):
        await ws.close(code=1008)
        return
    current = StreamSession(ws, user_id, session_id, tag, key)
    if coord.shared:
        try:
            current.lease = coord.reserve(
                "stream", user_id, key, 12, MAX_CONNECTIONS, 1,
                _lease_key(key, session_id, current.generation))
        except HTTPException:
            await ws.close(code=1013)
            return
    _active[user_id] = current
    try:
        await ws.accept(subprotocol="sv-stream-v1")
        t.observe("websocket", "opened", event=True)
        heartbeat = idle = time.monotonic()
        await current.emit("session_ready", state=current.state, format="pcm_s16le", sample_rate=RATE,
                           max_audio_bytes=MAX_AUDIO, max_chunk_bytes=MAX_CHUNK,
                           incremental_provider="local-whisper" if settings.LOCAL_ASR_MODEL else None)
        while not current.closed:
            try:
                if coord.shared and time.monotonic() - heartbeat >= 1:
                    if not current.authorized(renew=True):
                        break
                    heartbeat = time.monotonic()
                try:
                    frame = await asyncio.wait_for(ws.receive(), timeout=1 if coord.shared else IDLE_SECONDS)
                except asyncio.TimeoutError:
                    if coord.shared and time.monotonic() - idle < IDLE_SECONDS:
                        continue
                    raise
                idle = time.monotonic()
                if frame["type"] == "websocket.disconnect":
                    if current.state in {"RECORDING", "PAUSED", "FINALIZING"}:
                        t.observe("stream", "interrupted", event=True)
                    break
                raw = frame.get("text")
                if not isinstance(raw, str):
                    raise ValueError("INVALID_PROTOCOL")
                if not current.authorized():
                    break
                await current.handle(_message(raw))
            except asyncio.TimeoutError:
                await current.error("IDLE_TIMEOUT", terminal=True)
                break
            except ValueError as exc:
                await current.error(str(exc), terminal=True)
                break
    except (WebSocketDisconnect, RuntimeError, HTTPException):
        pass
    finally:
        t.observe("websocket", "closed", event=True)
        current.closed = True
        current.revision += 1
        current.pcm.clear()
        if current.partial_task:
            current.partial_task.cancel()
        if current.final_task:
            current.final_task.cancel()
        if _active.get(user_id) is current:
            _active.pop(user_id, None)
        if current.lease:
            try:
                coord.release("recording", current.lease)
                coord.release("stream", current.lease)
            except HTTPException:
                pass  # expires independently
        try:
            await ws.close(code=1000)
        except RuntimeError:
            pass
