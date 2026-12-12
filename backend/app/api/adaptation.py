"""Phase 5B status and developer-only synthetic lifecycle endpoints."""
import threading

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models
from ..core.config import settings
from ..core.database import get_db
from ..core.deps import current_user
from ..services import adaptation

router = APIRouter(prefix="/api/v1/adaptation", tags=["adaptation"])


def _developer_only():
    if settings.APP_ENV == "production":
        adaptation._fail("TEST_TRAINER_DISABLED", 403)


@router.get("/eligibility")
def eligibility(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    clips = db.query(models.CalibrationClip).filter_by(user_id=user.id,
        training_consent=True, consent_granted=True).count()
    return {"saved_training_permission_count": clips, "real_training_available": False,
            "count_note": "Saved permission flags are not dataset eligibility; sources and consent are rechecked before preparation.",
            "reason": "Real acoustic training requires verified data, checkpoint, compute and evaluation prerequisites.",
            "test_trainer_available": settings.APP_ENV != "production"}


@router.post("/datasets", dependencies=[Depends(_developer_only)])
def prepare(body: adaptation.SplitSelection, user: models.User = Depends(current_user),
            db: Session = Depends(get_db)):
    dataset = adaptation.prepare_dataset(db, user.id, body)
    return {"id": dataset.id, "revision": dataset.revision, "status": dataset.status,
            "partition_counts": {name: len(ids) for name, ids in dataset.membership.items()},
            "execution_mode": "test_only"}


@router.post("/jobs", dependencies=[Depends(_developer_only)])
def create_job(body: adaptation.TrainingConfig, user: models.User = Depends(current_user),
               db: Session = Depends(get_db)):
    job = adaptation.create_job(db, user.id, body)
    return _job_view(job)


def _job_view(job):
    return {"id": job.id, "dataset_id": job.dataset_id, "status": job.status,
            "execution_mode": "test_only", "completed_control_steps": job.step,
            "total_control_steps": job.config["steps"], "attempt": job.attempt,
            "error_code": job.error_code, "artifact_id": job.artifact_id,
            "started_at": job.started_at, "completed_at": job.completed_at}


@router.get("/jobs")
def jobs(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(models.AdaptationJob).filter_by(user_id=user.id).order_by(
        models.AdaptationJob.id.desc()).limit(100).all()
    return {"jobs": [_job_view(row) for row in rows]}


@router.get("/jobs/{job_id}")
def job_detail(job_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(models.AdaptationJob).filter_by(id=job_id, user_id=user.id).first()
    if row is None:
        adaptation._fail("JOB_UNAVAILABLE", 404)
    return _job_view(row)


@router.post("/jobs/{job_id}/execute", dependencies=[Depends(_developer_only)])
def execute(job_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(models.AdaptationJob).filter_by(id=job_id, user_id=user.id).first()
    if row is None:
        adaptation._fail("JOB_UNAVAILABLE", 404)
    if row.status != "queued":
        adaptation._fail("JOB_NOT_QUEUED")
    if db.get_bind().dialect.name == "postgresql":
        from sqlalchemy import text
        db.execute(text("""UPDATE adaptation_jobs SET dispatch_at=coalesce(dispatch_at,clock_timestamp())
            WHERE id=:id AND user_id=:uid AND status='queued'"""), dict(id=job_id, uid=user.id))
        db.commit()
    else:
        threading.Thread(target=adaptation.run_job, args=(job_id,), daemon=True).start()
    return {"id": job_id, "status": "queued", "execution_requested": True,
            "execution_mode": "test_only"}


@router.post("/jobs/{job_id}/cancel")
def cancel(job_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    return _job_view(adaptation.cancel_job(db, user.id, job_id))


@router.get("/models")
def models_history(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(models.AdaptationModel).filter_by(user_id=user.id).order_by(
        models.AdaptationModel.version.desc()).limit(100).all()
    return {"models": [{"id": row.id, "version": row.version, "status": row.status,
        "format": row.format, "trainer": row.trainer, "dataset_revision": row.dataset_revision,
        "artifact_integrity": adaptation.verify_artifact(row),
        "real_inference_eligible": False} for row in rows], "active_model": None,
        "asr_fallback": "baseline"}


@router.delete("/models/{model_id}")
def delete_model(model_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(models.AdaptationModel).filter_by(id=model_id, user_id=user.id).first()
    if row is None:
        adaptation._fail("MODEL_UNAVAILABLE", 404)
    if row.status != "deleted":
        row.status = "deleted"
        row.deleted_at = adaptation._now()
        db.commit()
    adaptation.ARTIFACT_STORE.delete(user.id, row.storage_key)
    return {"deleted": model_id, "asr_fallback": "baseline"}


@router.post("/models/deactivate")
def deactivate(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    db.query(models.AdaptationModel).filter_by(user_id=user.id, status="active").update(
        {"status": "deactivated"}, synchronize_session=False)
    db.commit()
    return {"active_model": None, "asr_fallback": "baseline"}


@router.post("/models/{model_id}/rollback")
def rollback(model_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(models.AdaptationModel).filter_by(id=model_id, user_id=user.id).first()
    if row is None:
        adaptation._fail("MODEL_UNAVAILABLE", 404)
    adaptation._fail("REAL_ACTIVATION_UNAVAILABLE")


@router.post("/models/{model_id}/activate")
def activate(model_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(models.AdaptationModel).filter_by(id=model_id, user_id=user.id).first()
    if row is None:
        adaptation._fail("MODEL_UNAVAILABLE", 404)
    adaptation._fail("REAL_ACTIVATION_UNAVAILABLE")
