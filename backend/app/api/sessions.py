from fastapi import APIRouter, Depends, Header, HTTPException, Request, Query
from typing import Annotated
import asyncio
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.config import settings
from ..core.database import get_db
from ..core.deps import current_user, expensive_operation
from ..services import audio_intelligence

router = APIRouter(prefix="/api/v1", tags=["sessions"])


@router.post("/audio/sessions")
def create_session(body: schemas.SessionIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    s = models.CommSession(user_id=user.id, title=body.title, language=body.language)
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"id": s.id, "title": s.title, "language": s.language, "status": s.status, "created_at": s.created_at}


@router.get("/audio/sessions/{session_id}/audio/{audio_id}")
def download_audio(session_id: int, audio_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Phase 8: replay the original recording (ownership + retention checked).

    Full clip only — per-segment replay needs word timings no provider
    exposes. Expired audio 410s via load_audio; never the AI text.
    """
    from fastapi.responses import Response

    from ..services import audio_service

    s = db.query(models.CommSession).filter(models.CommSession.id == session_id, models.CommSession.user_id == user.id).first()
    if s is None:
        raise HTTPException(status_code=404, detail="Session not found")
    audio = db.query(models.AudioAsset).filter(models.AudioAsset.id == audio_id, models.AudioAsset.session_id == session_id).with_for_update().first()
    if audio is None:
        raise HTTPException(status_code=404, detail="Audio not found")
    if not audio.consent_stored:
        raise HTTPException(status_code=410, detail="Audio is not retained with storage consent.")
    prefs = db.query(models.UserPreference).filter(models.UserPreference.user_id == user.id).first()
    data = audio_service.load_audio(audio.file_path, prefs.audio_retention_days if prefs else settings.AUDIO_RETENTION_DAYS, audio.created_at)
    return Response(data, media_type=audio.mime or "audio/wav",
                    headers={"Content-Disposition": f'attachment; filename="secondvoice_orig_{audio_id}.wav"'})


@router.post("/audio/sessions/{session_id}/audio")
async def upload_audio(session_id: int, request: Request, user: models.User = Depends(expensive_operation), db: Session = Depends(get_db),
                       storage_consent: str | None = Header(default=None, alias="X-Audio-Storage-Consent"),
                       pause_tolerance_s: Annotated[float, Query(ge=0.2, le=10.0)] = 2.0,
                       expected_retention_days: Annotated[int | None, Query(ge=1, le=365)] = None):
    from ..services import audio_service

    s = db.query(models.CommSession).filter(models.CommSession.id == session_id, models.CommSession.user_id == user.id).first()
    if s is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if storage_consent != "true":
        raise HTTPException(status_code=403, detail={"code": "STORAGE_CONSENT_REQUIRED",
            "message": "Keeping a recording requires explicit storage consent. Use /transcription/file for request-only processing."})
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > audio_service.MAX_BYTES:
            raise HTTPException(status_code=413, detail="Audio too large. Max 15 MB.")
    mime = (request.headers.get("content-type") or "audio/wav").split(";")[0].strip()
    try:
        source_info = audio_service.probe_audio(bytes(body), mime)
        normalized = await audio_service.normalize_async(bytes(body), mime)
    except asyncio.TimeoutError as exc:
        raise HTTPException(status_code=504, detail={"code": "AUDIO_PROCESSING_TIMEOUT",
            "message": "Audio processing took too long. Please try again."}) from exc
    except ValueError as exc:
        if "processing limit" in str(exc) or "decoding exceeded" in str(exc):
            raise HTTPException(status_code=413, detail={"code": "AUDIO_DURATION_LIMIT",
                "message": "Audio must be no longer than 60 seconds."}) from exc
        raise HTTPException(status_code=415, detail={"code": "INVALID_AUDIO",
            "message": "This audio file could not be decoded."}) from exc
    except Exception as exc:
        raise HTTPException(status_code=415, detail={"code": "INVALID_AUDIO",
            "message": "This audio file could not be decoded."}) from exc
    if expected_retention_days is not None:
        days = db.query(models.UserPreference.audio_retention_days).filter_by(
            user_id=user.id).with_for_update().scalar()
        if days != expected_retention_days:
            raise HTTPException(409, {"code": "RETENTION_CHANGED",
                "message": "Storage settings changed. Review the current retention period before saving."})
    path, _ = audio_service.save_audio(user.id, session_id, bytes(body), mime)
    try:
        quality = audio_intelligence.analyze_recording(normalized, source_info["container"],
                                                       pause_tolerance_s=pause_tolerance_s)
        quality["source_characteristics"] = source_info
        duration = quality["duration_s"]
        asset = models.AudioAsset(session_id=session_id, file_path=path, mime=mime, duration_s=duration,
                                  quality=quality, consent_stored=True)
        db.add(asset)
        db.commit()
        db.refresh(asset)
    except BaseException:
        db.rollback()
        audio_service.revoke_audio(path)
        raise
    return {"audio_id": asset.id, "duration_s": duration, "mime": mime,
            "audio_quality": quality, "rerecord_suggested": quality.get("rerecord_suggested", False)}


@router.delete("/audio/sessions/{session_id}/audio/{audio_id}/storage")
def revoke_audio_storage(session_id: int, audio_id: int, user: models.User = Depends(current_user),
                         db: Session = Depends(get_db)):
    """Revoke storage consent without deleting the original transcript or approvals."""
    from ..services import audio_service

    audio = db.query(models.AudioAsset).join(models.CommSession).filter(
        models.AudioAsset.id == audio_id, models.AudioAsset.session_id == session_id,
        models.CommSession.user_id == user.id).with_for_update(of=models.AudioAsset).first()
    if audio is None:
        raise HTTPException(status_code=404, detail="Audio not found")
    if not audio.consent_stored:
        raise HTTPException(status_code=410, detail="Audio is not retained with storage consent.")
    try:
        for derivative in audio.derivatives:
            audio_service.revoke_audio(derivative.file_path)
            derivative.file_path = ""
            derivative.status = "revoked"
        audio_service.revoke_audio(audio.file_path)
        audio.file_path = ""
        audio.consent_stored = False
        audio_service.revoke_calibration(db, audio.id)
        db.commit()
        from ..services.adaptation import cleanup_revoked
        cleanup_revoked(db, user.id)
    except OSError:
        db.rollback()
        raise HTTPException(status_code=500, detail={"code": "STORAGE_REVOKE_FAILED",
            "message": "Could not remove all stored audio. Please retry."})
    return {"storage_revoked": True}


@router.post("/audio/sessions/{session_id}/audio/{audio_id}/normalize")
def normalize_audio(session_id: int, audio_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """CLARIS P1: build (idempotent) the normalized derivative of an original.

    The original is only read. Only `normalized` is produced in P1;
    enhanced/restored/generated arrive with the restoration pipeline.
    """
    from ..services import audio_service

    s = db.query(models.CommSession).filter(models.CommSession.id == session_id, models.CommSession.user_id == user.id).first()
    if s is None:
        raise HTTPException(status_code=404, detail="Session not found")
    audio = db.query(models.AudioAsset).filter(models.AudioAsset.id == audio_id, models.AudioAsset.session_id == session_id).with_for_update().first()
    if audio is None:
        raise HTTPException(status_code=404, detail="Audio not found")
    if not audio.consent_stored:
        raise HTTPException(status_code=410, detail="Audio is not retained with storage consent.")
    try:
        prefs = db.query(models.UserPreference).filter(models.UserPreference.user_id == user.id).first()
        audio_service.load_audio(audio.file_path, prefs.audio_retention_days if prefs else settings.AUDIO_RETENTION_DAYS, audio.created_at)
        d = audio_service.derive_normalized(db, audio)
    except FileNotFoundError:
        raise HTTPException(status_code=410, detail="Audio expired or deleted per retention policy.")
    except ValueError as exc:
        raise HTTPException(status_code=415, detail="Could not decode audio.") from exc
    return {"derivative_id": d.id, "kind": d.kind, "operation": d.operation, "model_version": d.model_version,
            "duration_s": d.duration_s, "quality": d.quality, "status": d.status,
            "source_audio_id": d.parent_asset_id, "processing_parameters": d.config, "created_at": d.created_at}


@router.get("/audio/sessions/{session_id}/audio/{audio_id}/derivatives/{derivative_id}")
def download_derivative(session_id: int, audio_id: int, derivative_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """CLARIS P1: replay a processing derivative (ownership + retention checked)."""
    from fastapi.responses import Response

    from ..services import audio_service

    s = db.query(models.CommSession).filter(models.CommSession.id == session_id, models.CommSession.user_id == user.id).first()
    if s is None:
        raise HTTPException(status_code=404, detail="Session not found")
    d = db.query(models.AudioDerivative).join(models.AudioAsset).filter(
        models.AudioDerivative.id == derivative_id, models.AudioDerivative.parent_asset_id == audio_id,
        models.AudioAsset.session_id == session_id).with_for_update().first()
    if d is None:
        raise HTTPException(status_code=404, detail="Derivative not found")
    if not d.parent.consent_stored:
        raise HTTPException(status_code=410, detail="Audio is not retained with storage consent.")
    prefs = db.query(models.UserPreference).filter(models.UserPreference.user_id == user.id).first()
    data = audio_service.load_audio(d.file_path, prefs.audio_retention_days if prefs else settings.AUDIO_RETENTION_DAYS, d.parent.created_at)
    return Response(data, media_type=d.mime or "audio/wav",
                    headers={"Content-Disposition": f'attachment; filename="secondvoice_{d.kind}_{derivative_id}.wav"'})


@router.get("/history/messages")
def confirmed_history(user: models.User = Depends(current_user), db: Session = Depends(get_db),
                      before: Annotated[int | None, Query(ge=1, le=9223372036854775807)] = None,
                      limit: Annotated[int, Query(ge=1, le=50)] = 20):
    """One bounded page of owner-confirmed text, including sessionless writing and cards."""
    from ..services import tts_service
    msg, event, proposal = models.ApprovedMessage, models.ConfirmationEvent, models.Suggestion
    query = (db.query(msg, event).join(event, event.approved_message_id == msg.id)
             .outerjoin(proposal, proposal.id == msg.suggestion_id)
             .filter(msg.user_id == user.id, event.language == msg.language, event.binding.isnot(None),
                     (msg.suggestion_id.is_(None) |
                      ((proposal.transcript_id == msg.transcript_id) & (proposal.status == msg.source)))))
    if before is not None:
        query = query.filter(msg.id < before)
    rows = query.order_by(msg.id.desc()).limit(limit + 1).all()
    # Cursor follows the scanned page even if a record failed its binding.
    items = [{"id": m.id, "text": m.final_text, "source": m.source, "language": m.language,
              "created_at": m.created_at, "session_id": m.session_id}
             for m, e in rows[:limit] if e.binding == tts_service.binding(m)]
    return {"items": items, "next_before": rows[limit - 1][0].id if len(rows) > limit else None}


@router.get("/sessions")
def list_sessions(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(models.CommSession).filter(models.CommSession.user_id == user.id).order_by(models.CommSession.id.desc()).limit(50).all()
    return [{"id": r.id, "title": r.title, "language": r.language, "status": r.status, "created_at": r.created_at} for r in rows]


@router.get("/sessions/{session_id}")
def session_detail(session_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.query(models.CommSession).filter(models.CommSession.id == session_id, models.CommSession.user_id == user.id).first()
    if s is None:
        raise HTTPException(status_code=404, detail="Session not found")
    from sqlalchemy.orm import selectinload
    audios = db.query(models.AudioAsset).filter_by(session_id=s.id).options(
        selectinload(models.AudioAsset.derivatives),
        selectinload(models.AudioAsset.transcripts).selectinload(models.Transcript.suggestions)).all()
    items = []
    for audio in audios:
        for t in audio.transcripts:
            items.append({
                "audio_id": audio.id, "transcript_id": t.id, "original": t.text_original,
                "language": t.language, "provider": t.provider, "audio_quality": audio.quality,
                "uncertainty": (t.evidence or {}).get("uncertainty", []),
                "evidence": t.evidence,  # Phase 10: full audit trail per transcript
                "suggestions": [{"id": x.id, "proposed": x.proposed_text, "status": x.status, "abstained": x.abstained,
                                 "evidence_for": x.evidence_for or [],
                                 "evidence_missing": x.evidence_missing or []} for x in t.suggestions],
                "derivatives": [{"id": d.id, "kind": d.kind, "operation": d.operation,
                                 "model_version": d.model_version, "status": d.status,
                                 "duration_s": d.duration_s} for d in audio.derivatives],
            })
    approved = db.query(models.ApprovedMessage).filter(models.ApprovedMessage.session_id == session_id).all()
    return {"id": s.id, "title": s.title, "language": s.language, "items": items,
            "stored_audio": [{"id": a.id, "created_at": a.created_at} for a in audios if a.consent_stored],
            "approved": [{"id": a.id, "text": a.final_text, "language": a.language} for a in approved]}
