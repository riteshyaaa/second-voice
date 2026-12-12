"""Phase 5B private dataset and test-only model lifecycle.

No module in this file loads model weights or connects to runtime ASR.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, text
from ..core.coordination import shared
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models
from ..core.config import settings
from ..core.database import SessionLocal
from ..research.phase3 import normalize_text
from . import audio_service

SCHEMA_VERSION = 1
MAX_SAMPLES = 100
MAX_MANIFEST_BYTES = 1024 * 1024
_launch_lock = threading.Lock()
_workers: dict[int, subprocess.Popen] = {}


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _hash(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _fail(code: str, status: int = 409) -> None:
    raise HTTPException(status_code=status, detail={"code": code, "message": code.replace("_", " ").capitalize() + "."})


def private_root() -> Path:
    """Private artifact root; refuse checkout paths and symlinked roots."""
    raw = Path(settings.STORAGE_DIR).absolute() / "adaptation"
    backend = Path(__file__).resolve().parents[2]
    # The Linux image installs app directly under /srv, without a repository parent.
    checkout = backend if backend.parent == Path(backend.anchor) else backend.parent
    if raw.resolve(strict=False).is_relative_to(checkout) or any(
            candidate.is_symlink() for candidate in (raw, *raw.parents)):
        _fail("PRIVATE_STORAGE_ROOT_UNSAFE", 503)
    raw.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not raw.is_dir():
        _fail("PRIVATE_STORAGE_ROOT_UNSAFE", 503)
    return raw.resolve(strict=True)


def _owner_dir(user_id: int) -> Path:
    root = private_root()
    target = root / f"u{user_id}"
    if target.is_symlink():
        _fail("PRIVATE_STORAGE_PATH_UNSAFE")
    target.mkdir(exist_ok=True, mode=0o700)
    if target.resolve() != target:
        _fail("PRIVATE_STORAGE_PATH_UNSAFE")
    return target


def _private_file(user_id: int, key: str) -> Path:
    if not re.fullmatch(r"(?:dataset|test-model)-[0-9a-f]{64}\.json", key):
        _fail("ARTIFACT_KEY_INVALID")
    path = _owner_dir(user_id) / key
    if path.is_symlink() or path.resolve(strict=False) != path:
        _fail("PRIVATE_STORAGE_PATH_UNSAFE")
    return path


def _write_once(path: Path, data: bytes) -> None:
    if path.exists() or path.is_symlink():
        _fail("ARTIFACT_ALREADY_EXISTS")
    temp = path.with_name(path.name + ".partial")
    created = False
    try:
        with temp.open("xb") as stream:
            created = True
            os.chmod(temp, 0o600)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # Atomic create without clobbering another publisher's committed bytes.
        os.link(temp, path)
    finally:
        if created:
            temp.unlink(missing_ok=True)


class ArtifactStore(Protocol):
    """Private storage boundary for a future object-store implementation."""
    def put(self, user_id: int, key: str, data: bytes) -> None: ...
    def read(self, user_id: int, key: str, max_bytes: int) -> bytes: ...
    def delete(self, user_id: int, key: str) -> None: ...


class LocalArtifactStore:
    def put(self, user_id: int, key: str, data: bytes) -> None:
        _write_once(_private_file(user_id, key), data)

    def read(self, user_id: int, key: str, max_bytes: int) -> bytes:
        path = _private_file(user_id, key)
        if not path.is_file() or path.stat().st_size > max_bytes:
            _fail("ARTIFACT_UNAVAILABLE")
        with path.open("rb") as stream:
            return stream.read(max_bytes + 1)

    def delete(self, user_id: int, key: str) -> None:
        _private_file(user_id, key).unlink(missing_ok=True)


ARTIFACT_STORE: ArtifactStore = LocalArtifactStore()


class SplitSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    train: list[int] = Field(min_length=1, max_length=MAX_SAMPLES)
    validation: list[int] = Field(min_length=1, max_length=MAX_SAMPLES)
    final_test: list[int] = Field(min_length=1, max_length=MAX_SAMPLES)


def _source_rows(db: Session, user_id: int, splits: dict[str, list[int]]) -> list[dict]:
    ids = [x for part in splits.values() for x in part]
    if len(ids) != len(set(ids)) or len(ids) > MAX_SAMPLES or any(x < 1 for x in ids):
        _fail("DUPLICATE_OR_INVALID_SAMPLE")
    clips = db.query(models.CalibrationClip).filter(models.CalibrationClip.id.in_(ids),
        models.CalibrationClip.user_id == user_id).all()
    if len(clips) != len(ids):
        _fail("SAMPLE_UNAVAILABLE", 404)
    lookup = {clip.id: clip for clip in clips}
    prefs = db.get(models.UserPreference, user_id)
    retention = prefs.audio_retention_days if prefs else 30
    rows = []
    hashes: set[str] = set()
    session_splits: dict[int, str] = {}
    utterance_splits: dict[str, str] = {}
    for split in ("train", "validation", "final_test"):
        for ident in sorted(splits[split]):
            clip = lookup[ident]
            if not (clip.training_consent and clip.consent_granted and clip.reference_confirmed_at
                    and clip.consent_updated_at and clip.reference_text.strip() and clip.checksum):
                _fail("TRAINING_CONSENT_OR_REFERENCE_MISSING")
            audio = db.query(models.AudioAsset).join(models.CommSession).filter(
                models.AudioAsset.id == clip.audio_id,
                models.CommSession.user_id == user_id).first()
            if audio is None or not audio.consent_stored or not audio.file_path:
                _fail("RECORDING_REVOKED_OR_DELETED")
            # Reject a symlink or an escaped path before the existing retention reader.
            source = Path(audio.file_path).absolute()
            root = Path(audio_service.storage_dir()).resolve()
            if source.is_symlink() or not source.resolve(strict=False).is_relative_to(root):
                _fail("RECORDING_PATH_UNSAFE")
            try:
                source_size = source.stat().st_size
            except OSError:
                _fail("RECORDING_UNAVAILABLE")
            if source_size > audio_service.MAX_BYTES:
                _fail("RECORDING_TOO_LARGE")
            try:
                data = audio_service.load_audio(str(source), retention, audio.created_at)
            except HTTPException:
                _fail("RECORDING_EXPIRED")
            digest = hashlib.sha256(data).hexdigest()
            if digest != clip.checksum:
                _fail("RECORDING_CHECKSUM_CHANGED")
            if digest in hashes:
                _fail("DUPLICATE_RECORDING")
            hashes.add(digest)
            utterance = normalize_text(clip.reference_text, clip.language)
            if not utterance:
                _fail("EMPTY_REFERENCE")
            if audio.session_id in session_splits and session_splits[audio.session_id] != split:
                _fail("SESSION_SPLIT_LEAKAGE")
            if utterance in utterance_splits and utterance_splits[utterance] != split:
                _fail("UTTERANCE_SPLIT_LEAKAGE")
            session_splits[audio.session_id] = split
            utterance_splits[utterance] = split
            speaker = hmac.new(settings.JWT_SECRET.encode(), f"adaptation-speaker:{user_id}".encode(), hashlib.sha256).hexdigest()[:24]
            rows.append({"sample_id": ident, "speaker_id": speaker,
                "session_id": audio.session_id, "utterance_id": hashlib.sha256(utterance.encode()).hexdigest(),
                "audio_id": audio.id, "audio_sha256": digest, "audio_provenance": "owner-retained-original",
                "reference_transcript": clip.reference_text, "reference_confirmed_at": clip.reference_confirmed_at.isoformat(),
                "training_consent_updated_at": clip.consent_updated_at.isoformat(), "language": clip.language,
                "split": split})
    return rows


def prepare_dataset(db: Session, user_id: int, selection: SplitSelection) -> models.AdaptationDataset:
    splits = selection.model_dump()
    rows = _source_rows(db, user_id, splits)
    manifest = {"schema_version": SCHEMA_VERSION, "policy": "phase5b-session-utterance-disjoint-1",
                "partitions": ["train", "validation", "final_test"], "samples": rows}
    encoded = _canonical(manifest)
    if len(encoded) > MAX_MANIFEST_BYTES:
        _fail("DATASET_MANIFEST_TOO_LARGE")
    revision = hashlib.sha256(encoded).hexdigest()
    prior = db.query(models.AdaptationDataset).filter_by(user_id=user_id, revision=revision, status="ready").first()
    if prior:
        verify_dataset(db, prior)
        return prior
    key = f"dataset-{revision}.json"
    ARTIFACT_STORE.put(user_id, key, encoded)
    row = models.AdaptationDataset(user_id=user_id, revision=revision, manifest_checksum=revision,
        membership=splits, status="ready")
    try:
        db.add(row)
        db.commit()
    except Exception:
        db.rollback()
        # Commit outcome may be unknown. Reconcile before any removal.
        raise
    db.refresh(row)
    return row


def verify_dataset(db: Session, dataset: models.AdaptationDataset) -> dict:
    if dataset.status != "ready":
        _fail("DATASET_REVOKED")
    current = _source_rows(db, dataset.user_id, dataset.membership)
    manifest = {"schema_version": SCHEMA_VERSION, "policy": "phase5b-session-utterance-disjoint-1",
                "partitions": ["train", "validation", "final_test"], "samples": current}
    if _hash(manifest) != dataset.revision or dataset.manifest_checksum != dataset.revision:
        _fail("DATASET_STALE")
    try:
        stored = ARTIFACT_STORE.read(dataset.user_id, f"dataset-{dataset.revision}.json", MAX_MANIFEST_BYTES)
    except HTTPException:
        _fail("DATASET_MANIFEST_TAMPERED")
    if hashlib.sha256(stored).hexdigest() != dataset.revision:
        _fail("DATASET_MANIFEST_TAMPERED")
    return manifest


class Checkpoint(BaseModel):
    model_config = ConfigDict(extra="forbid")
    identity: str = Field(min_length=1, max_length=160, pattern=r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")
    revision: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    artifact_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    format: Literal["native_safetensors", "ctranslate2", "quantized", "adapter", "merged", "unsupported"]
    license_status: Literal["verified", "unverified", "restricted"]
    trainer_compatible: bool = False
    runtime_compatible: bool = False


@dataclass(frozen=True)
class TrustedCheckpointRecord:
    """Server-owned metadata; never constructed from a client model path."""
    identity: str
    revision: str
    artifact_sha256: str
    format: str
    license_status: str
    trainer_compatible: bool
    runtime_compatible: bool
    path: Path
    required_memory_mb: int
    required_disk_mb: int


def validate_checkpoint_record(requested: Checkpoint, record: TrustedCheckpointRecord, *,
                               allowed_root: Path, trainer: str, memory_mb: int,
                               disk_mb: int, real_training: bool) -> dict:
    """Validate a trusted local record without deserializing any model bytes."""
    if trainer not in {"deterministic_test", "future_whisper_trainer"}:
        _fail("TRAINER_UNSUPPORTED")
    if (requested.identity != record.identity or requested.revision != record.revision or
            requested.artifact_sha256 != record.artifact_sha256 or
            requested.format != record.format or requested.license_status != record.license_status or
            requested.trainer_compatible != record.trainer_compatible or
            requested.runtime_compatible != record.runtime_compatible):
        _fail("CHECKPOINT_PROVENANCE_MISMATCH")
    root = allowed_root.resolve(strict=True)
    path = record.path.absolute()
    if path.is_symlink() or not path.resolve(strict=True).is_relative_to(root) or not path.is_file():
        _fail("CHECKPOINT_PATH_UNSAFE")
    if (record.required_memory_mb < 0 or record.required_disk_mb < 0 or
            memory_mb < record.required_memory_mb or disk_mb < record.required_disk_mb):
        _fail("CHECKPOINT_RESOURCES_INSUFFICIENT")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != record.artifact_sha256:
        _fail("CHECKPOINT_INTEGRITY_FAILED")
    compatibility = checkpoint_compatibility(requested, real_training=real_training)
    if real_training and trainer != "future_whisper_trainer":
        _fail("TRAINER_NOT_REAL")
    return {**compatibility, "identity": record.identity, "revision": record.revision,
            "artifact_sha256": record.artifact_sha256, "required_memory_mb": record.required_memory_mb,
            "required_disk_mb": record.required_disk_mb}


def checkpoint_compatibility(checkpoint: Checkpoint, *, real_training: bool) -> dict:
    trainable = checkpoint.format == "native_safetensors" and checkpoint.license_status == "verified" and checkpoint.trainer_compatible
    if real_training and not trainable:
        _fail("CHECKPOINT_NOT_TRAINABLE")
    return {"trainable": trainable, "runtime_compatible": checkpoint.runtime_compatible,
            "classification": checkpoint.format, "license_status": checkpoint.license_status}


class TrainingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1] = 1
    trainer: Literal["deterministic_test"] = "deterministic_test"
    execution_mode: Literal["test_only"] = "test_only"
    base: Checkpoint
    dataset_id: int = Field(gt=0)
    dataset_revision: str = Field(pattern=r"^[0-9a-f]{64}$")
    method: Literal["synthetic_control"] = "synthetic_control"
    seed: int = Field(ge=0, le=2**32 - 1)
    device: Literal["cpu"] = "cpu"
    batch_size: int = Field(default=1, ge=1, le=4)
    learning_rate: float = Field(default=0.0001, gt=0, le=0.01)
    steps: int = Field(default=3, ge=1, le=20)
    gradient_accumulation: int = Field(default=1, ge=1, le=8)
    adapter_rank: int = Field(default=4, ge=1, le=16)
    timeout_s: int = Field(default=30, ge=1, le=120)
    memory_mb: int = Field(default=128, ge=64, le=512)
    disk_mb: int = Field(default=16, ge=1, le=64)
    output_artifact_location: Literal["server_private"] = "server_private"
    evaluation: Literal["none"] = "none"

    @model_validator(mode="after")
    def validate_mode(self):
        if self.base.format == "unsupported":
            raise ValueError("unsupported checkpoint format")
        return self


class Trainer(Protocol):
    """Future trainers implement validation, estimates, execution and cleanup."""
    name: str
    def validate(self, config: TrainingConfig, manifest: dict) -> None: ...
    def estimate(self, config: TrainingConfig, manifest: dict) -> dict: ...
    def execute(self, job_id: int) -> None: ...


class DeterministicTestTrainer:
    name = "deterministic_test"

    def validate(self, config: TrainingConfig, manifest: dict) -> None:
        if not manifest["samples"]:
            _fail("DATASET_EMPTY")
        checkpoint_compatibility(config.base, real_training=False)

    def estimate(self, config: TrainingConfig, manifest: dict) -> dict:
        return {"mode": "test_only", "maximum_seconds": config.timeout_s,
                "maximum_memory_mb": config.memory_mb, "maximum_disk_mb": config.disk_mb,
                "sample_count": len(manifest["samples"]), "neural_training": False}

    def execute(self, job_id: int) -> None:
        run_job(job_id)


TEST_TRAINER = DeterministicTestTrainer()


def create_job(db: Session, user_id: int, config: TrainingConfig) -> models.AdaptationJob:
    if settings.APP_ENV == "production":
        _fail("TEST_TRAINER_DISABLED", 403)
    dataset = db.query(models.AdaptationDataset).filter_by(id=config.dataset_id, user_id=user_id).first()
    if dataset is None:
        _fail("DATASET_UNAVAILABLE", 404)
    if dataset.revision != config.dataset_revision:
        _fail("DATASET_REVISION_MISMATCH")
    manifest = verify_dataset(db, dataset)
    TEST_TRAINER.validate(config, manifest)
    snapshot = config.model_dump(mode="json")
    job = models.AdaptationJob(user_id=user_id, dataset_id=dataset.id, config=snapshot,
        config_checksum=_hash(snapshot), status="queued", step=0, attempt=0)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def cancel_job(db: Session, user_id: int, job_id: int) -> models.AdaptationJob:
    job = db.query(models.AdaptationJob).filter_by(id=job_id, user_id=user_id).with_for_update().first()
    if job is None:
        _fail("JOB_UNAVAILABLE", 404)
    if job.status in {"queued", "running"}:
        job.status = "cancelled"
        job.completed_at = _now()
        db.commit()
        process = _workers.get(job.id)
        if process is not None and process.poll() is None:
            process.terminate()
    return job


def renew(db: Session, job_id: int, attempt: int) -> bool:
    if not shared:
        return True
    return bool(db.scalar(text("""UPDATE adaptation_jobs SET lease_until=clock_timestamp()+interval '20 seconds'
        WHERE id=:id AND status='running' AND attempt=:attempt AND lease_until>clock_timestamp()
        RETURNING id"""), dict(id=job_id, attempt=attempt)))


def dispatch_once() -> None:
    if not shared or settings.APP_ENV == "production":
        return
    with SessionLocal() as db:
        lost = db.execute(text("""UPDATE adaptation_jobs SET
            status=CASE WHEN attempt>=3 OR lease_until IS NULL THEN 'interrupted' ELSE 'queued' END,
            dispatch_at=clock_timestamp()+(attempt*attempt+random())*interval '1 second',
            completed_at=CASE WHEN attempt>=3 OR lease_until IS NULL THEN clock_timestamp() END,
            error_code='LEASE_LOST', lease_until=NULL
            WHERE status='running' AND (lease_until IS NULL OR lease_until<=clock_timestamp())"""))
        db.commit()
        if lost.rowcount > 0:
            from ..core.telemetry import observe
            observe("job", "expired", event=True)
        job_id = db.scalar(text("""SELECT id FROM adaptation_jobs WHERE status='queued'
            AND dispatch_at<=clock_timestamp() ORDER BY dispatch_at,id LIMIT 1"""))
    if job_id:
        run_job(job_id)


def _terminal(db: Session, job_id: int, from_status: str, to_status: str, code: str | None = None) -> bool:
    if shared and from_status == "running" and not renew(db, job_id, db.info["attempt"]):
        db.rollback()
        return False
    terminal = db.query(models.AdaptationJob).filter_by(id=job_id, status=from_status)
    if shared and from_status == "queued":
        terminal = terminal.filter_by(attempt=db.info["queued_attempt"])
    changed = terminal.update(
        {"status": to_status, "error_code": code, "completed_at": _now()}, synchronize_session=False)
    db.commit()
    return bool(changed)


def run_job(job_id: int) -> None:
    """Local isolated test process; one job at a time per application process."""
    with _launch_lock, SessionLocal() as db:
        job = db.get(models.AdaptationJob, job_id)
        if job is None or job.status != "queued":
            return
        db.info["queued_attempt"] = job.attempt
        try:
            config = TrainingConfig.model_validate(job.config)
        except ValueError:
            _terminal(db, job_id, "queued", "failed", "CONFIG_INVALID")
            return
        dataset = db.query(models.AdaptationDataset).filter_by(id=job.dataset_id, user_id=job.user_id).first()
        if dataset is None or _hash(job.config) != job.config_checksum:
            _terminal(db, job_id, "queued", "failed", "CONFIG_OR_DATASET_INVALID")
            return
        try:
            manifest = verify_dataset(db, dataset)
            TEST_TRAINER.validate(config, manifest)
        except (HTTPException, ValueError, OSError):
            _terminal(db, job_id, "queued", "failed", "DATASET_OR_CONSENT_INVALID")
            return
        if db.query(models.AdaptationJob).filter_by(status="running").count():
            return  # queued for later explicit execution; never duplicate work
        try:
            attempt = job.attempt + 1
            db.info["attempt"] = attempt
            claim = db.query(models.AdaptationJob).filter_by(id=job_id, status="queued", attempt=job.attempt)
            if shared:
                claim = claim.filter(text("dispatch_at<=clock_timestamp()"))
            changed = claim.update(
                {"status": "running", "attempt": models.AdaptationJob.attempt + 1,
                 "step": 0, "error_code": None, "started_at": _now()}, synchronize_session=False)
            if shared and changed:
                db.execute(text("""UPDATE adaptation_jobs SET lease_until=clock_timestamp()+interval '20 seconds'
                    WHERE id=:id"""), dict(id=job_id))
            db.commit()
        except IntegrityError:
            db.rollback()
            return
        if not changed:
            return
        work = None
        process = None
        try:
            suffix = f"-{attempt}" if shared else ""
            work = _owner_dir(job.user_id) / f"work-{job.id}{suffix}"
            if work.is_symlink():
                _fail("WORK_PATH_UNSAFE")
            work.mkdir(exist_ok=True, mode=0o700)
            progress = work / "progress.json"
            output = work / "synthetic.json"
            if shutil.disk_usage(work).free < config.disk_mb * 1024 * 1024:
                _fail("INSUFFICIENT_STORAGE")
            command = [sys.executable, "-m", "app.services.adaptation_test_worker",
                str(work), str(config.steps), job.config_checksum]
            safe_environment = {name: os.environ[name] for name in ("SYSTEMROOT", "WINDIR", "PATH") if name in os.environ}
            safe_environment["PYTHONIOENCODING"] = "utf-8"
            process = subprocess.Popen(command, cwd=str(Path(__file__).resolve().parents[2]),
                env=safe_environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL)
            _workers[job.id] = process
            started = time.monotonic()
            heartbeat = started
            while process.poll() is None:
                if shared and time.monotonic() - heartbeat > 3:
                    if not renew(db, job_id, attempt):
                        return
                    db.commit()
                    heartbeat = time.monotonic()
                db.expire_all()
                current = db.get(models.AdaptationJob, job_id)
                if current is None or current.status != "running" or current.attempt != attempt:
                    process.terminate()
                    break
                db.refresh(dataset)
                if dataset.status != "ready":
                    process.terminate()
                    _terminal(db, job_id, "running", "revoked", "CONSENT_OR_DATASET_CHANGED")
                    break
                if time.monotonic() - started > config.timeout_s:
                    process.terminate()
                    _terminal(db, job_id, "running", "timed_out", "TEST_WORKER_TIMEOUT")
                    break
                if progress.is_file() and not progress.is_symlink():
                    try:
                        if progress.stat().st_size > 256:
                            _fail("PROGRESS_FILE_INVALID")
                        step = int(json.loads(progress.read_text())["step"])
                        if 0 <= step <= config.steps and step > current.step:
                            if not renew(db, job_id, attempt):
                                return
                            current.step = step
                            db.commit()
                    except (ValueError, KeyError, OSError):
                        pass
                db.rollback()
                time.sleep(0.1)
            process.wait(timeout=2)
            db.expire_all()
            current = db.get(models.AdaptationJob, job_id)
            if current is None or current.status != "running" or current.attempt != attempt:
                return
            if process.returncode != 0 or not output.is_file() or output.is_symlink():
                _terminal(db, job_id, "running", "failed", "TEST_WORKER_FAILED")
                return
            if shared:
                db.query(models.User.id).filter_by(id=job.user_id).with_for_update(read=True).one()
                if db.scalar(text("SELECT 1 FROM sv_coord WHERE scope='deleting' AND owner=:uid"),
                             dict(uid=job.user_id)):
                    return
            verify_dataset(db, dataset)
            if output.stat().st_size > 65536:
                _fail("TEST_ARTIFACT_TOO_LARGE")
            data = output.read_bytes()
            payload = json.loads(data)
            if len(data) > 65536 or payload.get("classification") != "synthetic_test_only" or payload.get("config_checksum") != job.config_checksum:
                _fail("TEST_ARTIFACT_INVALID")
            if not renew(db, job_id, attempt):
                return
            checksum = hashlib.sha256(data).hexdigest()
            key = f"test-model-{hashlib.sha256(f'{job.id}:{attempt}:{checksum}'.encode()).hexdigest()}.json"
            ARTIFACT_STORE.put(job.user_id, key, data)
            version = (db.query(func.max(models.AdaptationModel.version)).filter_by(user_id=job.user_id).scalar() or 0) + 1
            model = models.AdaptationModel(user_id=job.user_id, job_id=job.id,
                dataset_revision=dataset.revision, base_model=config.base.identity,
                base_revision=config.base.revision, trainer=config.trainer,
                format="synthetic_json", checksum=checksum, size_bytes=len(data), storage_key=key,
                status="test_only", version=version)
            db.add(model)
            db.flush()
            publish = db.query(models.AdaptationJob).filter_by(id=job.id, status="running", attempt=attempt)
            if shared:
                publish = publish.filter(text("lease_until>clock_timestamp()"))
            changed = publish.update(
                {"status": "completed_test_only", "step": config.steps, "artifact_id": model.id,
                 "completed_at": _now()}, synchronize_session=False)
            if not changed:
                from ..core.telemetry import observe
                observe("publication", "stale", event=True)
                db.rollback()
                _private_file(job.user_id, key).unlink(missing_ok=True)
                return
            db.commit()
        except Exception:
            db.rollback()
            # Preserve uncertain publication for owner-scoped reconciliation.
            _terminal(db, job_id, "running", "failed", "TEST_EXECUTION_FAILED")
        finally:
            if process is not None and process.poll() is None:
                process.kill()
                process.wait(timeout=2)
            _workers.pop(job_id, None)
            if work is not None and work.exists() and not work.is_symlink():
                shutil.rmtree(work)


def verify_artifact(model: models.AdaptationModel) -> bool:
    if model.status in {"deleted", "revoked"}:
        return False
    if model.format != "synthetic_json" or model.size_bytes > 65536:
        return False
    try:
        data = ARTIFACT_STORE.read(model.user_id, model.storage_key, 65536)
    except HTTPException:
        return False
    return len(data) == model.size_bytes and hashlib.sha256(data).hexdigest() == model.checksum


def revoke_user(db: Session, user_id: int, *, delete: bool = False) -> None:
    """Invalidate DB eligibility before unlink; idempotent cleanup is retryable."""
    db.query(models.AdaptationJob).filter(models.AdaptationJob.user_id == user_id,
        models.AdaptationJob.status.in_(["queued", "running"])).update(
        {"status": "revoked", "error_code": "CONSENT_REVOKED", "completed_at": _now()}, synchronize_session=False)
    db.query(models.AdaptationDataset).filter_by(user_id=user_id).update({"status": "revoked"}, synchronize_session=False)
    db.query(models.AdaptationModel).filter_by(user_id=user_id).update({"status": "revoked"}, synchronize_session=False)
    db.commit()
    _stop_user_processes(db, user_id)
    root = _owner_dir(user_id)
    for entry in root.iterdir():
        if entry.is_symlink():
            _fail("PRIVATE_STORAGE_PATH_UNSAFE")
        if entry.is_dir():
            if not re.fullmatch(r"work-[0-9]+(?:-[1-3])?", entry.name):
                _fail("PRIVATE_STORAGE_PATH_UNSAFE")
            shutil.rmtree(entry)
        else:
            if not re.fullmatch(r"(?:dataset|test-model)-[0-9a-f]{64}\.json(?:\.partial)?", entry.name):
                _fail("PRIVATE_STORAGE_PATH_UNSAFE")
            entry.unlink(missing_ok=True)
    if delete:
        db.query(models.AdaptationModel).filter_by(user_id=user_id).delete(synchronize_session=False)
        db.query(models.AdaptationJob).filter_by(user_id=user_id).delete(synchronize_session=False)
        db.query(models.AdaptationDataset).filter_by(user_id=user_id).delete(synchronize_session=False)
        db.commit()


def cleanup_revoked(db: Session, user_id: int) -> None:
    """Retry only files tied to revoked records; no authorized current file is touched."""
    _stop_user_processes(db, user_id)
    datasets = db.query(models.AdaptationDataset).filter_by(user_id=user_id, status="revoked").all()
    models_to_remove = db.query(models.AdaptationModel).filter_by(user_id=user_id, status="revoked").all()
    jobs = db.query(models.AdaptationJob).filter(models.AdaptationJob.user_id == user_id,
        models.AdaptationJob.status.in_(["revoked", "interrupted", "cancelled", "failed", "timed_out", "completed_test_only"])).all()
    for row in datasets:
        ARTIFACT_STORE.delete(user_id, f"dataset-{row.revision}.json")
    for row in models_to_remove:
        ARTIFACT_STORE.delete(user_id, row.storage_key)
    for job in jobs:
        for suffix in ("", "-1", "-2", "-3"):
            work = _owner_dir(user_id) / f"work-{job.id}{suffix}"
            if work.is_symlink():
                _fail("PRIVATE_STORAGE_PATH_UNSAFE")
            if work.is_dir():
                shutil.rmtree(work)


def _stop_user_processes(db: Session, user_id: int) -> None:
    for job_id, process in list(_workers.items()):
        job = db.get(models.AdaptationJob, job_id)
        if job and job.user_id == user_id and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)


def recover_interrupted(db: Session) -> int:
    """Startup invalidation; no claim of automatic job resumption."""
    count = db.query(models.AdaptationJob).filter_by(status="running").update(
        {"status": "interrupted", "error_code": "PROCESS_INTERRUPTED", "completed_at": _now()},
        synchronize_session=False)
    db.commit()
    users = {row[0] for row in db.query(models.AdaptationJob.user_id).filter(
        models.AdaptationJob.status.in_(["revoked", "interrupted", "cancelled", "failed", "timed_out", "completed_test_only"])).distinct()}
    for user_id in users:
        cleanup_revoked(db, user_id)
    return count
