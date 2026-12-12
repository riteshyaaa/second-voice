"""Optional calibration storage; no trainer, model registry or activation.

References are explicitly entered/confirmed by the owner. Training permission
records a revocable purpose, never evidence that training prerequisites are met.
"""
from datetime import datetime, timezone
import hashlib

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.database import get_db
from ..core.deps import current_user
from ..services import audio_service

router = APIRouter(prefix="/api/v1/calibration", tags=["calibration"])


def _owned(db, user_id, clip_id):
    clip = db.query(models.CalibrationClip).filter_by(id=clip_id, user_id=user_id).first()
    if clip is None:
        raise HTTPException(404, "Calibration sample not found")
    return clip


def _audio(db, user_id, audio_id):
    audio = db.query(models.AudioAsset).join(models.CommSession).filter(
        models.AudioAsset.id == audio_id, models.CommSession.user_id == user_id).first()
    if audio is None:
        raise HTTPException(404, "Recording not found")
    if not audio.consent_stored or not audio.file_path:
        raise HTTPException(410, "Recording storage consent is absent or withdrawn")
    prefs = db.get(models.UserPreference, user_id)
    data = audio_service.load_audio(audio.file_path, prefs.audio_retention_days if prefs else 30, audio.created_at)
    return audio, data


def _view(clip):
    return {"id": clip.id, "audio_id": clip.audio_id, "prompt_text": clip.prompt_text,
            "reference_text": clip.reference_text, "language": clip.language,
            "reference_confirmed_at": clip.reference_confirmed_at,
            "storage_consent": clip.consent_granted, "training_consent": clip.training_consent,
            "consent_updated_at": clip.consent_updated_at, "checksum": clip.checksum,
            "status": clip.status, "created_at": clip.created_at,
            "acoustic_training": "not_performed", "research_consent": False}


@router.get("")
def list_clips(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    # Enforce the existing source retention policy before exposing saved progress.
    audio_service.purge_expired_audio(db, user_id=user.id)
    rows = db.query(models.CalibrationClip).filter_by(user_id=user.id).order_by(
        models.CalibrationClip.id.desc()).limit(100).all()
    return {"samples": [_view(c) for c in rows], "limit": 100,
            "note": "Optional saved references only. No acoustic model has been trained; no minimum count guarantees adaptation."}


@router.post("")
def create_clip(body: schemas.CalibrationIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    if not body.storage_consent or not body.reference_confirmed:
        raise HTTPException(403, "Storage consent and explicit reference confirmation are required")
    audio, data = _audio(db, user.id, body.audio_id)
    if audio.duration_s <= 0 or audio.duration_s > 60:
        raise HTTPException(422, "Use a recording between 0 and 60 seconds")
    if db.query(models.CalibrationClip).filter_by(user_id=user.id).count() >= 100:
        raise HTTPException(409, "Review or remove saved samples before adding more (limit 100)")
    checksum = hashlib.sha256(data).hexdigest()
    if db.query(models.CalibrationClip).filter(
        models.CalibrationClip.user_id == user.id,
        models.CalibrationClip.checksum == checksum).first():
        raise HTTPException(409, "This recording is already saved for calibration")
    now = datetime.now(timezone.utc)
    clip = models.CalibrationClip(user_id=user.id, audio_id=audio.id,
        prompt_text=body.prompt_text, reference_text=body.reference_text, language=body.language,
        checksum=checksum, consent_granted=True, reference_confirmed_at=now,
        training_consent=body.training_consent, consent_updated_at=now, status="recorded")
    db.add(clip)
    db.commit()
    return _view(clip)


@router.patch("/{clip_id}/training-consent")
def training_consent(clip_id: int, body: schemas.TrainingConsentIn,
                     user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    clip = _owned(db, user.id, clip_id)
    if body.granted:
        _, data = _audio(db, user.id, clip.audio_id)
        if not clip.reference_confirmed_at or not clip.consent_granted:
            raise HTTPException(403, "A confirmed reference and retained recording are required")
        if hashlib.sha256(data).hexdigest() != clip.checksum:
            raise HTTPException(409, "Recording integrity changed; review a new reference")
    clip.training_consent = body.granted
    clip.consent_updated_at = datetime.now(timezone.utc)
    if body.granted:
        db.commit()
    else:
        from ..services.adaptation import revoke_user
        revoke_user(db, user.id)
    return _view(clip)


@router.delete("/{clip_id}")
def delete_clip(clip_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    clip = _owned(db, user.id, clip_id)
    # Reuse source/derivative deletion, ownership validation and retry semantics.
    # Removing calibration also removes its retained recording; transcripts stay.
    audio = db.get(models.AudioAsset, clip.audio_id) if clip.audio_id else None
    if audio and audio.consent_stored:
        from .sessions import revoke_audio_storage
        revoke_audio_storage(audio.session_id, audio.id, user, db)
    db.delete(clip)
    db.commit()
    from ..services.adaptation import revoke_user
    revoke_user(db, user.id)
    return {"deleted": clip_id}
