"""Confirmed speech and fixed previews. No durable audio."""
from ..core import telemetry
import asyncio
import base64
import io
import time
from collections import deque
from contextlib import contextmanager
from threading import Lock

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.database import get_db
from ..core.config import settings
from ..core.deps import current_user
from ..services import hindi_speech, tts_service

router = APIRouter(prefix="/api/v1/speech", tags=["speech"])
_active: set[int] = set()
_recent: deque[tuple[float, int]] = deque()
_lock = Lock()
TIMEOUT = 15


@contextmanager
def admission(uid):
    from ..core import coordination
    if coordination.shared:
        coordination.rate("speech-rate", str(uid), 60, 600)
        token = coordination.reserve("speech", uid, None, 120, 4, 1)
        try:
            yield
        finally:
            coordination.release("speech", token)
        return
    with _lock:
        now = time.monotonic()
        while _recent and _recent[0][0] < now - 60:
            _recent.popleft()
        if uid in _active or len(_active) >= 4 or len(_recent) >= 600 or sum(u == uid for _, u in _recent) >= 60:
            raise HTTPException(429, "Speech busy. Wait before retrying.")
        _active.add(uid)
        _recent.append((now, uid))
    try:
        yield
    finally:
        with _lock:
            _active.discard(uid)


@router.get("/voices")
def voices(language: str = "en", user: models.User = Depends(current_user)):
    return {"language": language, "voices": tts_service.voices_for(language),
            "local_hindi": hindi_speech.available(language),
            "registry": tts_service.capabilities()}


def authorize(db, uid, mid):
    msg = db.query(models.ApprovedMessage).join(models.User).populate_existing().filter(
        models.ApprovedMessage.id == mid, models.User.id == uid).first()
    if msg is None:
        raise HTTPException(404, "Approved message not found")
    event = db.query(models.ConfirmationEvent).populate_existing().filter_by(approved_message_id=mid).first()
    if (not event or event.language != msg.language or event.binding != tts_service.binding(msg)
            or (msg.suggestion_id and not db.query(models.Suggestion).filter_by(
                id=msg.suggestion_id, transcript_id=msg.transcript_id, status=msg.source).first())):
        telemetry.observe("speech", "unconfirmed", event=True)
        raise HTTPException(409, {"code": "UNCONFIRMED", "message": "Review and confirm the message again."})
    return msg, event


@telemetry.timed("speech")
async def render(body, text, language):
    if not text.strip() or len(text) > 1000 or language not in tts_service.PREVIEW_LINES:
        raise HTTPException(422, "Choose English, Hindi or Hinglish and confirm 1–1000 characters.")
    device = body.provider == "device" or settings.TTS_PROVIDER == "webspeech-fallback"
    if body.expected_provider and body.expected_provider != settings.TTS_PROVIDER:
        raise HTTPException(409, "Speech provider changed. Review permissions and retry.")
    if not device and not body.allow_external_processing:
        raise HTTPException(403, {"code": "EXTERNAL_PROCESSING_CONSENT_REQUIRED",
                                  "message": "Cloud speech requires permission for this request."})
    if (not device and not tts_service.check_voice(language, body.voice)[0]) or (device and body.voice):
        raise HTTPException(409, {"code": "VOICE_UNSUPPORTED", "message": "Voice unavailable. Try device speech."})
    if device:
        if "<" in text or ">" in text:
            raise HTTPException(422, "Device speech cannot safely read markup. Show the written message.")
        if body.provider == "device" and not body.prefer_browser and hindi_speech.available(language):
            if "[[" in text or "]]" in text or "\x00" in text:
                raise HTTPException(422, "Remove speech markup and confirm again.")
            try:
                data = await asyncio.wait_for(
                    asyncio.to_thread(hindi_speech.synthesize, text, body.speed), TIMEOUT)
                tts_service.validate_audio(data)
            except BlockingIOError:
                raise HTTPException(429, "Local voice busy. Try again shortly.") from None
            except OverflowError:
                raise HTTPException(422, "Speech exceeds 90 seconds. Shorten the message and confirm again.") from None
            except TimeoutError:
                raise HTTPException(504, "Local speech timed out. Try a shorter message.") from None
            except Exception:
                raise HTTPException(503, "Local Hindi voice unavailable. Try a browser voice or show the message.") from None
            return dict(provider="local-piper", voice="Priyamvada", fallback=False,
                        audio_url="data:audio/wav;base64," + base64.b64encode(data).decode("ascii"))
        telemetry.observe("speech", "fallback")
        return dict(provider="browser-speechSynthesis", voice="", fallback=True, audio_url="")
    try:
        with io.BytesIO() as output:
            info = await asyncio.wait_for(tts_service.synthesize(text, language, body.voice, body.speed, output), TIMEOUT)
            data = output.getvalue()
            tts_service.validate_audio(data)
            return dict(info, audio_url="data:audio/wav;base64," + base64.b64encode(data).decode("ascii"))
    except (TimeoutError, httpx.TimeoutException):
        raise HTTPException(504, "Speech timed out. Try device speech or show the message.") from None
    except (RuntimeError, ValueError, httpx.HTTPError):
        raise HTTPException(502, {"code": "TTS_ERROR", "message": "Speech unavailable. Try device speech or show the message."}) from None


def result(info, text, language, **extra):
    return JSONResponse(dict(info, confirmed_text=text, confirmed_language=language, **extra),
                        headers={"Cache-Control": "no-store"})


async def speak(db, uid, body):
    mid = body.approved_message_id
    msg, event = authorize(db, uid, mid)
    text, language, identity = msg.final_text, msg.language, (event.id, event.binding)
    db.rollback()
    info = await render(body, text, language)
    _, event = authorize(db, uid, mid)
    if identity != (event.id, event.binding):
        raise HTTPException(409, "Confirmation changed.")
    row = models.TTSRequest(approved_message_id=mid, provider=info["provider"], voice=info["voice"],
                            language=language, status="authorized" if info["fallback"] else "ready",
                            audio_path="", fallback=info["fallback"])
    db.add(row)
    event.tts_status = row.status
    db.flush()
    request_id = row.id
    db.commit()
    return result(info, text, language, tts_request_id=request_id)


@router.post("/synthesize")
async def synthesize(body: schemas.SynthesizeIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    with admission(user.id):
        return await speak(db, user.id, body)


async def direct(db, uid, text, language, source):
    if not text.strip() or len(text) > 1000 or language not in tts_service.PREVIEW_LINES:
        raise HTTPException(422, "Unsupported speech language or length.")
    with admission(uid):
        msg = models.ApprovedMessage(user_id=uid, final_text=text, language=language, source=source)
        db.add(msg)
        db.flush()
        mid = msg.id
        db.add(models.ConfirmationEvent(approved_message_id=mid, language=language, binding=tts_service.binding(msg)))
        db.commit()
        return await speak(db, uid, schemas.SynthesizeIn(approved_message_id=mid, provider="device"))


@router.post("/authored")
async def authored(body: schemas.AuthoredIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    return await direct(db, user.id, body.final_text, body.language, "authored")


@router.post("/preview")
async def preview(body: schemas.PreviewIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    uid = user.id
    db.rollback()
    with admission(uid):
        text = tts_service.PREVIEW_LINES[body.language]
        info = await render(body, text, body.language)
        db.info["fence"](db)  # Previews have no commit to trigger the session check.
        return result(info, text, body.language, preview=True)


@router.get("/audio/{tts_id}")
def audio(tts_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.query(models.TTSRequest).join(models.ApprovedMessage).filter(
            models.TTSRequest.id == tts_id, models.ApprovedMessage.user_id == user.id).first():
        raise HTTPException(404, "Audio not found")
    raise HTTPException(410, "Confirm again to generate new speech.")


# Public examples are fixed records. No text or provider choice is accepted.
EXAMPLES = {
    'hero': ('hinglish', 'मुझे पानी चाहिए. I would like some water, please.'),
    'hinglish': ('hi', 'मुझे पानी चाहिए, कृपया थोड़ा जल्दी दीजिए।'),
    'hindi': ('hi', 'कृपया मुझे एक कप गर्म चाय दीजिए।'),
    'english': ('en', 'Please contact the attending physician immediately.'),
    'Aen': ('en', 'I need a glass of water, please right away.'),
    'Ahi': ('hi', 'मुझे कृपया तुरंत एक गिलास पानी चाहिए।'),
    'Ben': ('en', 'I have finished my sync report and pushed the latest updates to repository.'),
    'Bhi': ('hi', 'मैंने अपनी सिंक रिपोर्ट पूरी कर ली है और कोड पुश कर दिया है।'),
    'Cen': ('en', 'Is it time for my afternoon medication after lunch?'),
    'Chi': ('hi', 'क्या दोपहर के भोजन के बाद की दवा लेने का समय हो गया है?'),
}


@router.get("/examples/{key}")
def example(key: str):
    if key not in EXAMPLES:
        raise HTTPException(404, "Unknown example")
    language, text = EXAMPLES[key]
    return result(dict(fallback=True, audio_url=""), text, language, preview=True)
