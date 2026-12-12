from ..core import telemetry
from fastapi import Body, APIRouter, Depends, HTTPException, Request, Query
from typing import Annotated
import asyncio
from starlette.datastructures import UploadFile
from python_multipart.exceptions import MultipartParseError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.config import settings
from ..core.database import get_db
from ..core.deps import current_user, expensive_operation
from ..core.ratelimit import rate_limit
from ..services import personalization_service, audio_intelligence, audio_service, language_service, meta_asr_service, uncertainty_service
from ..services.asr_providers import ASRFailure

router = APIRouter(prefix="/api/v1", tags=["transcription"])


def _session_owned(db: Session, user_id: int, audio_id: int) -> models.AudioAsset:
    audio = (
        db.query(models.AudioAsset)
        .join(models.CommSession, models.AudioAsset.session_id == models.CommSession.id)
        .filter(models.AudioAsset.id == audio_id, models.CommSession.user_id == user_id)
        .first()
    )
    if audio is None:
        raise HTTPException(status_code=404, detail="Audio not found")
    return audio


@router.post("/transcription")
async def transcribe(body: schemas.TranscribeIn, request: Request, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    rate_limit(request)
    return await _do_transcribe(body, user, db)


async def _do_transcribe(body: schemas.TranscribeIn, user: models.User, db: Session):
    audio = _session_owned(db, user.id, body.audio_id)
    if not audio.consent_stored:
        raise HTTPException(status_code=410, detail="Audio is not retained with storage consent.")
    prefs = db.query(models.UserPreference).filter(models.UserPreference.user_id == user.id).first()
    data = audio_service.load_audio(audio.file_path, prefs.audio_retention_days if prefs else 30, audio.created_at)
    if audio.quality is None:  # backfill rows stored before Phase 1
        audio.quality = audio_intelligence.analyze_upload(data, audio.mime)
        db.commit()
    audio_id, quality, mime = audio.id, audio.quality, audio.mime
    result_data = await _recognize(data, mime, quality, body.language_hint,
                                   body.keywords, body.allow_external_processing, user, db)
    if not db.query(models.AudioAsset.id).filter_by(id=audio_id, consent_stored=True).with_for_update().first():
        telemetry.observe("publication", "revoked", event=True)
        raise HTTPException(410, "Recording consent changed. Result discarded.")
    t = models.Transcript(audio_id=audio_id, **result_data["transcript"])
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"transcript_id": t.id, **result_data["response"], "audio_quality": quality,
            "rerecord_suggested": (quality or {}).get("rerecord_suggested", False)}


@telemetry.timed("transcribe")
async def _recognize(data: bytes, mime: str, quality: dict | None, language_hint: str,
                     keywords: list[str], allow_external_processing: bool,
                     user: models.User, db: Session) -> dict:
    if (settings.PRIMARY_ASR_PROVIDER == "meta-asr" and settings.META_API_KEY
            and not allow_external_processing and not settings.LOCAL_FALLBACK_ENABLED):
        raise HTTPException(status_code=403, detail={"code": "EXTERNAL_PROCESSING_CONSENT_REQUIRED",
            "message": "Cloud speech recognition requires separate permission for this request."})
    vocab_terms = personalization_service.asr_vocabulary(db, user.id, language_hint, keywords, allow_external_processing)
    # Release the read transaction before a potentially slow external provider call.
    db.rollback()
    # Full orchestration, stored per transcript (Phase 3). With no secondary
    # configured this makes the same single primary call as before.
    try:
        multi = await meta_asr_service.transcribe_multi(
            data, mime, language_hint, vocab_terms, quality=quality,
            allow_external_processing=allow_external_processing)
    except ASRFailure as exc:
        status = 403 if exc.code == "EXTERNAL_PROCESSING_CONSENT_REQUIRED" else (422 if exc.code == "ASR_UNSUPPORTED_LANGUAGE" else 503)
        raise HTTPException(status_code=status, detail={"code": exc.code, "message": exc.message,
                                                       "retryable": exc.retryable}) from exc
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=502, detail={"code": "ASR_PROVIDER_UNAVAILABLE",
            "message": "Speech recognition is unavailable. Type your sentence or use the communication board."})
    result = multi["primary"]
    uncertainty = uncertainty_service.summarize(result, multi["comparison"], quality)
    text = (result.get("text") or "").strip()
    if result.get("fallback") and not text:
        # Labelled dev path: allow manual transcript so the workflow still works.
        raise HTTPException(status_code=409, detail={
            "code": "ASR_FALLBACK_NO_KEY",
            "message": "META_API_KEY is not configured, so live transcription is unavailable. Submit manual_transcript instead.",
            "provider": "dev-fallback",
        })
    if not text:
        raise HTTPException(status_code=409, detail={"code": "ASR_ABSTAINED",
            "message": "Speech recognition returned no words. Try again, type your sentence, or use the communication board.",
            "provider": result.get("provider")})
    reported_language = result.get("language") or "unknown"
    lang = language_hint if language_hint != "auto" else reported_language
    evidence = uncertainty_service.pack_evidence(multi, uncertainty)
    detected = language_service.detect_language(text)
    if language_hint != "auto" and result.get("language") not in (None, language_hint):
        uncertainty.append({"kind": "language_mismatch", "severity": "watch",
                            "message": "Model language detection differs from the selected language; review the text."})
    return {"transcript": {"text_original": text, "language": lang, "provider": result["provider"],
                           "model_version": result.get("model_version", ""), "confidence": result.get("confidence"),
                           "timestamps": result.get("timestamps"), "evidence": evidence},
            "response": {"text_original": text, "language": lang, "reported_language": reported_language,
                         "language_hint": language_hint, "provider": result["provider"],
                         "model_version": result.get("model_version", ""), "detection": detected,
                         "fallback": result.get("fallback", False), "uncertainty": uncertainty}}


@router.post("/transcription/compare")
async def transcribe_compare(body: schemas.CompareIn, request: Request, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Full multi-engine result: primary + conditional secondary + comparison.

    Default (no secondary configured): Meta-only with a "single" comparison.
    Never invents a second opinion — secondary appears only from a real engine.
    """
    rate_limit(request)
    if (settings.PRIMARY_ASR_PROVIDER == "meta-asr" and settings.META_API_KEY
            and not body.allow_external_processing and not settings.LOCAL_FALLBACK_ENABLED):
        raise HTTPException(status_code=403, detail={"code": "EXTERNAL_PROCESSING_CONSENT_REQUIRED",
            "message": "Cloud speech recognition requires separate permission for this request."})
    audio = _session_owned(db, user.id, body.audio_id)
    if not audio.consent_stored:
        raise HTTPException(status_code=410, detail="Audio is not retained with storage consent.")
    prefs = db.query(models.UserPreference).filter(models.UserPreference.user_id == user.id).first()
    data = audio_service.load_audio(audio.file_path, prefs.audio_retention_days if prefs else 30, audio.created_at)
    if audio.quality is None:
        audio.quality = audio_intelligence.analyze_upload(data, audio.mime)
        db.commit()
    vocab_terms = personalization_service.asr_vocabulary(db, user.id, body.language_hint, body.keywords, body.allow_external_processing)
    mime, quality = audio.mime, audio.quality
    db.rollback()
    try:
        out = await meta_asr_service.transcribe_multi(
            data, mime, body.language_hint, vocab_terms,
            quality=quality, force_secondary=body.force_secondary,
            allow_external_processing=body.allow_external_processing)
    except ASRFailure as exc:
        status = 403 if exc.code == "EXTERNAL_PROCESSING_CONSENT_REQUIRED" else (422 if exc.code == "ASR_UNSUPPORTED_LANGUAGE" else 503)
        raise HTTPException(status_code=status, detail={"code": exc.code, "message": exc.message,
                                                       "retryable": exc.retryable}) from exc
    if not db.query(models.AudioAsset.id).filter_by(id=body.audio_id, consent_stored=True).with_for_update().first():
        telemetry.observe("publication", "revoked", event=True)
        raise HTTPException(410, "Recording consent changed. Result discarded.")
    out["uncertainty"] = uncertainty_service.summarize(out["primary"], out["comparison"], quality)
    return out


@router.post("/transcription/manual")
def transcribe_manual(manual_transcript: str | None = None, audio_id: int | None = None, session_id: int | None = None, language: str = "en",
                      typed_text: str | None = Body(None, embed=True, max_length=5000), user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Honest manual path for dev-fallback / mic-less demos. Labelled provider."""
    if (audio_id is None) == (session_id is None):
        raise HTTPException(status_code=422, detail="Provide exactly one of audio_id or session_id")
    if manual_transcript is not None and typed_text is not None:
        raise HTTPException(422, "Provide one message")
    text = typed_text if typed_text is not None else " ".join((manual_transcript or "").split())
    if not text.strip():
        raise HTTPException(status_code=422, detail="manual_transcript is empty")
    if audio_id is not None:
        audio = _session_owned(db, user.id, audio_id)
    else:
        session = db.query(models.CommSession).filter(
            models.CommSession.id == session_id, models.CommSession.user_id == user.id).first()
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        audio = models.AudioAsset(session_id=session.id, file_path="", mime="text/plain", duration_s=0,
                                  quality={}, consent_stored=False)
        db.add(audio)
        db.flush()
    manual_primary = {"text": text, "language": language, "provider": "manual-entry", "model_version": "user-typed-1"}
    uncertainty = uncertainty_service.summarize(manual_primary, {"verdict": "single"}, audio.quality)
    evidence = uncertainty_service.pack_evidence(
        {"evidence_package": {"providers": [manual_primary], "model_confidence": None,
                              "reliability_note": "Typed by the user — no speech recognition involved."},
         "comparison": {"verdict": "single"}, "secondary": None}, uncertainty, manual=True)
    t = models.Transcript(audio_id=audio.id, text_original=text, language=language,
                          provider="manual-entry", model_version="user-typed-1", evidence=evidence)
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"transcript_id": t.id, "text_original": text, "language": language,
            "provider": "manual-entry", "detection": language_service.detect_language(text),
            "uncertainty": uncertainty}


@router.post("/transcription/file")
async def transcribe_file(request: Request, session_id: int, language_hint: str = "auto",
                          allow_external_processing: bool = False,
                          pause_tolerance_s: Annotated[float, Query(ge=0.2, le=10.0)] = 2.0,
                          user: models.User = Depends(expensive_operation), db: Session = Depends(get_db)):
    """Request-scoped audio processing; persist only the derived transcript, never recording bytes."""
    form = None
    try:
        s = db.query(models.CommSession).filter(
            models.CommSession.id == session_id, models.CommSession.user_id == user.id).first()
        if s is None:
            raise HTTPException(status_code=404, detail="Session not found")
        try:
            form = await request.form(max_files=1, max_fields=4)
        except MultipartParseError as exc:
            raise HTTPException(status_code=400, detail={"code": "MALFORMED_MULTIPART",
                "message": "The audio upload was malformed. Please try again."}) from exc
        if any(isinstance(value, str) and len(value.encode("utf-8")) > 64 * 1024
               for _, value in form.items()):
            raise HTTPException(status_code=413, detail={"code": "MULTIPART_FIELD_TOO_LARGE",
                "message": "An upload field exceeds the size limit."})
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise HTTPException(status_code=422, detail={"code": "AUDIO_FILE_REQUIRED",
                "message": "Upload one audio file in the file field."})
        data = await file.read(audio_service.MAX_BYTES + 1)
        audio_service.validate_audio(file.filename or "", file.content_type or "", len(data))
        mime = file.content_type or "audio/wav"
        try:
            source_info = audio_service.probe_audio(data, mime)
            normalized = await audio_service.normalize_async(data, mime)
            quality = audio_intelligence.analyze_recording(normalized, source_info["container"],
                                                           pause_tolerance_s=pause_tolerance_s)
            quality["source_characteristics"] = source_info
        except asyncio.TimeoutError as exc:
            raise HTTPException(status_code=504, detail={"code": "AUDIO_PROCESSING_TIMEOUT",
                "message": "Audio processing took too long. Please try again."}) from exc
        except ValueError as exc:
            if "processing limit" in str(exc) or "decoding exceeded" in str(exc):
                raise HTTPException(status_code=413, detail={"code": "AUDIO_DURATION_LIMIT",
                    "message": "Audio must be no longer than 60 seconds."}) from exc
            raise HTTPException(status_code=415, detail={"code": "INVALID_AUDIO",
                "message": "This audio file could not be decoded."}) from exc
        except Exception:
            raise HTTPException(status_code=415, detail={"code": "INVALID_AUDIO",
                "message": "This audio file could not be decoded."})
        result_data = await _recognize(data, mime, quality, language_hint, [],
                                       allow_external_processing, user, db)
        asset = models.AudioAsset(session_id=session_id, file_path="", mime=mime, duration_s=quality["duration_s"],
                                  quality=quality, consent_stored=False)
        db.add(asset)
        db.flush()
        transcript = models.Transcript(audio_id=asset.id, **result_data["transcript"])
        db.add(transcript)
        db.commit()
        db.refresh(transcript)
        return {"transcript_id": transcript.id, **result_data["response"], "audio_quality": quality,
                "rerecord_suggested": quality.get("rerecord_suggested", False), "audio_retained": False}
    except BaseException:
        db.rollback()
        raise
    finally:
        if form is not None:
            await form.close()
