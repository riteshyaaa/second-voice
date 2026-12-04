"""Speech synthesis — CONFIRMED TEXT ONLY (server-side gate).

POST /speech/synthesize with an approved_message_id that has NO
confirmation_events row → 409 UNCONFIRMED. No frontend flag can bypass this.
"""
import base64
import os
import tempfile

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.database import get_db
from ..core.config import settings
from ..core.deps import current_user
from ..services import audio_service, tts_service

router = APIRouter(prefix="/api/v1/speech", tags=["speech"])


@router.get("/voices")
def voices(language: str = "en", user: models.User = Depends(current_user)):
    return {"language": language, "voices": tts_service.voices_for(language)}


@router.post("/synthesize")
async def synthesize(body: schemas.SynthesizeIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    msg = db.query(models.ApprovedMessage).filter(
        models.ApprovedMessage.id == body.approved_message_id,
        models.ApprovedMessage.user_id == user.id).first()
    if msg is None:
        raise HTTPException(status_code=404, detail="Approved message not found")
    conf = db.query(models.ConfirmationEvent).filter(
        models.ConfirmationEvent.approved_message_id == msg.id).first()
    if conf is None:
        # THE gate: unconfirmed text can never be spoken through this API.
        raise HTTPException(status_code=409, detail={
            "code": "UNCONFIRMED", "message": "This text was never confirmed. Confirm it first."})
    if settings.TTS_PROVIDER in {"google", "azure", "elevenlabs"} and not body.allow_external_processing:
        raise HTTPException(status_code=403, detail={"code": "EXTERNAL_PROCESSING_CONSENT_REQUIRED",
            "message": "Cloud speech synthesis requires separate permission for this request."})
    prefs = db.query(models.UserPreference).filter(models.UserPreference.user_id == user.id).first()
    voice = body.voice or (prefs.tts_voice if prefs else "")
    message_id, user_id, text, language = msg.id, user.id, msg.final_text, msg.language
    ok, supported = tts_service.check_voice(language, voice)
    if not ok:
        raise HTTPException(status_code=409, detail={
            "code": "VOICE_UNSUPPORTED", "message": "Voice is unavailable for this language.",
            "supported_voices": supported})
    db.rollback()  # release read transaction before the provider call
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        path = tmp.name
    try:
        info = await tts_service.synthesize(text, language, voice, body.speed, path)
        if info.get("fallback", False):
            audio_url = ""
        else:
            if os.path.getsize(path) > audio_service.MAX_BYTES:
                raise RuntimeError("Synthesized audio exceeds the response limit")
            with open(path, "rb") as output:
                audio_url = "data:audio/wav;base64," + base64.b64encode(output.read()).decode("ascii")
    except (RuntimeError, ValueError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=502, detail={"code": "TTS_ERROR",
            "message": "Speech synthesis is unavailable. Try browser speech or the communication board.",
            "retryable": True}) from exc
    finally:
        audio_service.revoke_audio(path)
    # Confirmation and ownership may have changed while synthesis ran.
    confirmed = db.query(models.ConfirmationEvent).join(models.ApprovedMessage).filter(
        models.ConfirmationEvent.approved_message_id == message_id,
        models.ApprovedMessage.user_id == user_id).first()
    if confirmed is None:
        raise HTTPException(status_code=409, detail={"code": "UNCONFIRMED",
            "message": "Confirmation is no longer available."})
    tts = models.TTSRequest(approved_message_id=message_id, provider=info["provider"], voice=info["voice"],
                            language=language, status="ready", audio_path="", fallback=info.get("fallback", False))
    db.add(tts)
    confirmed.tts_status = "done"
    db.commit()
    db.refresh(tts)
    return {"tts_request_id": tts.id, "provider": tts.provider, "voice": tts.voice,
            "fallback": tts.fallback, "audio_url": audio_url,
            "confirmed_text": text, "confirmed_language": language,
            "note": info.get("note", "")}


@router.post("/preview")
async def preview(body: schemas.PreviewIn, user: models.User = Depends(current_user),
                  db: Session = Depends(get_db)):
    """Voice preview with fixed sample lines — no user text enters, so no
    confirmation is needed and none is bypassed. Voice must be listed for
    the language under the active provider."""
    _ = (user, db)
    language = body.language if body.language in tts_service.PREVIEW_LINES else "en"
    ok, supported = tts_service.check_voice(language, body.voice)
    if not ok:
        raise HTTPException(status_code=409, detail={
            "code": "VOICE_UNSUPPORTED", "message": f"Voice {body.voice} not available for {language}.",
            "supported_voices": supported})
    text = tts_service.PREVIEW_LINES[language]
    voice = body.voice or supported[0]
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        path = tmp.name
    try:
        info = await tts_service.synthesize(text, language, voice, body.speed, path)
        with open(path, "rb") as output:
            content = output.read(audio_service.MAX_BYTES + 1)
        if len(content) > audio_service.MAX_BYTES:
            raise RuntimeError("Voice preview exceeds the response limit")
    except (RuntimeError, ValueError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=502, detail={"code": "TTS_ERROR",
            "message": "Voice preview is unavailable. Try another voice or retry later.",
            "retryable": True}) from exc
    finally:
        audio_service.revoke_audio(path)
    return Response(content=content, media_type="audio/wav",
                    headers={"X-TTS-Provider": info["provider"], "X-TTS-Fallback": str(info.get("fallback", False))})


@router.get("/audio/{tts_id}")
def audio(tts_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    tts = (
        db.query(models.TTSRequest)
        .join(models.ApprovedMessage, models.TTSRequest.approved_message_id == models.ApprovedMessage.id)
        .filter(models.TTSRequest.id == tts_id, models.ApprovedMessage.user_id == user.id)
        .first()
    )
    if tts is None:
        raise HTTPException(status_code=404, detail="Audio not found")
    if not tts.audio_path:
        raise HTTPException(status_code=410, detail="Synthesized audio was request-only and is no longer stored.")
    return FileResponse(tts.audio_path, media_type="audio/wav", filename=f"secondvoice_{tts_id}.wav")
