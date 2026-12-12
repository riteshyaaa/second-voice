from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.database import get_db
from ..core.deps import current_user, expensive_operation
from ..core.security import revoke_account, account_tag
from ..services import audio_service

router = APIRouter(prefix="/api/v1", tags=["settings-account"])

EDITABLE = {"preferred_language", "output_language", "script", "tts_voice", "tts_pitch", "tts_volume", "tts_provider", "tts_speed",
            "learning_enabled", "use_personalization", "cloud_personalization", "save_rejections", "use_history", "audio_retention_days",
            "font_scale", "reduced_motion", "high_contrast"}


@router.get("/preferences")
def get_prefs(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.query(models.UserPreference).filter(models.UserPreference.user_id == user.id).first()
    if p is None:
        p = models.UserPreference(user_id=user.id)
        db.add(p)
        db.commit()
        db.refresh(p)
    return {c: getattr(p, c) for c in EDITABLE}


@router.patch("/preferences")
def patch_prefs(body: schemas.PreferencesIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.query(models.UserPreference).filter(models.UserPreference.user_id == user.id).first()
    for field in EDITABLE:
        val = getattr(body, field, None)
        if val is not None:
            setattr(p, field, val)
    db.commit()
    return {"updated": True}


@router.post("/account/data")
def export_all(user: models.User = Depends(expensive_operation), db: Session = Depends(get_db)):
    from .memory import export_memory

    from .calibration import _view

    def owned(model, fields):
        return [{field: getattr(row, field) for field in fields}
                for row in db.query(model).filter_by(user_id=user.id)]

    transcripts = db.query(models.Transcript).join(models.AudioAsset).join(models.CommSession).filter(
        models.CommSession.user_id == user.id)
    return {
        **export_memory(user, db),
        "preferences": get_prefs(user, db),
        "sessions": owned(models.CommSession, ("id", "title", "language", "created_at")),
        "transcripts": [{"id": row.id, "audio_id": row.audio_id, "original": row.text_original,
                         "language": row.language, "provider": row.provider} for row in transcripts],
        "calibration": [_view(c) for c in db.query(models.CalibrationClip).filter_by(user_id=user.id)],
        "datasets": owned(models.AdaptationDataset, ("id", "revision", "status", "membership")),
        "jobs": owned(models.AdaptationJob, ("id", "dataset_id", "status", "step")),
        "models": owned(models.AdaptationModel, ("id", "version", "status", "format")),
    }


@router.delete("/account/data")
def delete_all(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Remove this account's active rows and private files; a failed file unlink is retryable."""
    from ..services.adaptation import revoke_user
    deleted_id, deleted_tag = user.id, account_tag(user.password_hash)
    from ..core import coordination
    if coordination.shared:
        coordination.begin_deletion(db, deleted_id, deleted_tag)
    revoke_user(db, user.id, delete=True)
    sessions = db.query(models.CommSession).filter(models.CommSession.user_id == user.id).all()
    session_ids = [s.id for s in sessions]
    assets = db.query(models.AudioAsset).filter(models.AudioAsset.session_id.in_(session_ids)).all()
    audio_ids = [a.id for a in assets]
    transcript_ids = [t.id for t in db.query(models.Transcript).filter(models.Transcript.audio_id.in_(audio_ids)).all()]
    suggestion_ids = [s.id for s in db.query(models.Suggestion).filter(models.Suggestion.transcript_id.in_(transcript_ids)).all()]
    approved = db.query(models.ApprovedMessage).filter(models.ApprovedMessage.user_id == user.id).all()
    approved_ids = [a.id for a in approved]
    tts_rows = db.query(models.TTSRequest).filter(models.TTSRequest.approved_message_id.in_(approved_ids)).all()
    paths = [p for a in assets for p in [a.file_path, *(d.file_path for d in a.derivatives)] if p]
    paths += [t.audio_path for t in tts_rows if t.audio_path]

    # A path shared with another account must never be unlinked by this account.
    other_paths = [a.file_path for a in db.query(models.AudioAsset).join(models.CommSession).filter(
        models.CommSession.user_id != user.id).all() if a.file_path]
    other_paths += [d.file_path for d in db.query(models.AudioDerivative).join(models.AudioAsset).join(
        models.CommSession).filter(models.CommSession.user_id != user.id).all() if d.file_path]
    other_paths += [t.audio_path for t in db.query(models.TTSRequest).join(models.ApprovedMessage).filter(
        models.ApprovedMessage.user_id != user.id).all() if t.audio_path]
    root = Path(audio_service.storage_dir()).resolve()
    protected = {Path(p).resolve(strict=False) for p in other_paths}
    safe_paths: set[Path] = set()
    for raw in paths:
        path = Path(raw).absolute()
        if path.is_symlink() or not path.resolve(strict=False).is_relative_to(root) or path.resolve(strict=False) in protected:
            raise HTTPException(status_code=409, detail={"code": "ACCOUNT_FILE_OWNERSHIP_CONFLICT",
                "message": "Account files need an ownership review before deletion."})
        safe_paths.add(path)
    try:
        for path in safe_paths:
            audio_service.revoke_audio(str(path))
        db.query(models.TTSRequest).filter(models.TTSRequest.approved_message_id.in_(approved_ids)).delete(synchronize_session=False)
        db.query(models.ConfirmationEvent).filter(models.ConfirmationEvent.approved_message_id.in_(approved_ids)).delete(synchronize_session=False)
        db.query(models.CalibrationClip).filter(models.CalibrationClip.user_id == user.id).delete(synchronize_session=False)
        db.query(models.RestorationJob).filter(models.RestorationJob.audio_id.in_(audio_ids)).delete(synchronize_session=False)
        db.query(models.Correction).filter(models.Correction.user_id == user.id).delete(synchronize_session=False)
        db.query(models.ApprovedMessage).filter(models.ApprovedMessage.user_id == user.id).delete(synchronize_session=False)
        db.query(models.Suggestion).filter(models.Suggestion.transcript_id.in_(transcript_ids)).delete(synchronize_session=False)
        db.query(models.Transcript).filter(models.Transcript.audio_id.in_(audio_ids)).delete(synchronize_session=False)
        db.query(models.AudioDerivative).filter(models.AudioDerivative.parent_asset_id.in_(audio_ids)).delete(synchronize_session=False)
        db.query(models.AudioAsset).filter(models.AudioAsset.id.in_(audio_ids)).delete(synchronize_session=False)
        db.query(models.CommSession).filter(models.CommSession.user_id == user.id).delete(synchronize_session=False)
        for model in (models.LearningEvent, models.VocabularyEntry, models.CommMemory,
                      models.CommCard, models.ProfileRevision, models.UserPreference):
            db.query(model).filter(model.user_id == user.id).delete(synchronize_session=False)
        db.query(models.User).filter(models.User.id == user.id).delete(synchronize_session=False)
        if coordination.shared:
            from sqlalchemy import event
            db.info["fence"](db)
            event.remove(db, "before_commit", db.info["fence"])
            coordination.finish_deletion(db, deleted_id)
        db.commit()
    except OSError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail={"code": "ACCOUNT_FILE_DELETE_FAILED",
            "message": "Could not remove all account files. Retry deletion."}) from exc
    except Exception:
        db.rollback()
        raise
    if not coordination.shared:
        revoke_account(deleted_id, deleted_tag)
    return {"deleted": True}
