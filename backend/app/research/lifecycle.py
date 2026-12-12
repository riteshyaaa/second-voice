"""Operator-only Phase 15A registry views and recovery plans. No serving authority."""
from ..core import telemetry
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import models
from app.services import adaptation as jobs

SHA = r"^[a-f0-9]{64}$"
BUNDLE = {
    "model.bin": "3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb",
    "config.json": "364e66f09ce360358f61e549786419eedc8e6ab709186304dc77f84a3c4966c8",
    "tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
    "vocabulary.json": "aa4e6188766a36f6a7f3e44db3f74823c6fee0bf33a9559247e18fedb3bc8d55",
}
TARGET = "linux-amd64/python3.12.16/faster-whisper1.2.1/ctranslate2-4.9.2/cpu-int8"


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    identity: str = Field(pattern=r"^[a-zA-Z0-9._/-]{1,160}$")
    version: int = Field(gt=0)
    kind: Literal["verified_baseline", "experimental", "synthetic"]
    architecture: str = Field(min_length=1, max_length=128)
    provider: str = Field(min_length=1, max_length=128)
    runtime: str = Field(min_length=1, max_length=160)
    sha256: str = Field(pattern=SHA)
    provenance: str = Field(min_length=1, max_length=256)
    languages: tuple[Literal["en", "hi"], ...] = Field(max_length=2)
    limitations: str = Field(min_length=1, max_length=256)
    rights: str = Field(min_length=1, max_length=256)
    dataset: str | None = Field(default=None, pattern=SHA)
    training_config: str | None = Field(default=None, pattern=SHA)
    evidence: str | None = Field(default=None, max_length=160)
    approval: Literal["none"] = "none"

    @property
    def stage(self) -> str:
        return {"synthetic": "test_only", "experimental": "candidate",
                "verified_baseline": "baseline"}[self.kind]


BASELINE = Record(identity="whisper-small-hindi-ct2", version=1, kind="verified_baseline",
    architecture="Whisper small CT2", provider="local-whisper", runtime=TARGET,
    sha256=jobs._hash(BUNDLE), languages=("en", "hi"),
    provenance="bohraanuj23/whisper-small-hindi cached revision 0ca80ceeacb21aeb5e231a1c7a4f29bd08723fd5; conversion command unknown",
    limitations="Typical fixtures only. Training lineage incomplete. No calibrated accuracy.",
    rights="Local engineering only; upstream declaration in phase4-local-asr.md, distribution unreviewed",
    evidence="docs/v3/phase13-results.md")


def promotion_blockers(record: Record, *, consent_current: bool, evidence: str | None) -> tuple[str, ...]:
    # No trusted evaluator or approval issuer exists. Even 'trusted_real' input is untrusted.
    reasons = ["independent_verification_unavailable", "approval_missing", "production_disabled"]
    if record.kind != "experimental":
        reasons.append("not_real_candidate")
    if evidence == "synthetic_test" or record.kind == "synthetic":
        reasons.append("synthetic_evidence")
    if not consent_current:
        reasons.append("consent_missing")
    if record.runtime != TARGET:
        reasons.append("incompatible")
    if not record.dataset or not record.training_config:
        reasons.append("incomplete_lineage")
    telemetry.observe("promotion", "denied", event=True)
    if "incompatible" in reasons:
        telemetry.observe("promotion", "incompatible")
    return tuple(reasons)


def check_bundle(root: Path, expected: dict[str, str]) -> bool:
    """Read only regular files in an operator-controlled, quiescent read-only mount."""
    root = root.absolute()
    try:
        if root.resolve(strict=True) != Path(os.path.abspath(root)):
            return False
        seen = set()
        for path in root.iterdir():
            if (path.name not in expected or path.is_symlink() or not path.is_file()
                    or path.stat().st_size > 1024**3):
                return False
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected[path.name]:
                    return False
            seen.add(path.name)
        return seen == set(expected) and bool(seen)
    except (OSError, RuntimeError):
        return False


def rollback_plan(requested: Record, root: Path, target: str) -> dict:
    """Select only the code-pinned version. Never load or change an ASR provider."""
    if target != TARGET or jobs._hash(BUNDLE) != BASELINE.sha256 or not check_bundle(root, BUNDLE):
        telemetry.observe("integrity", "incompatible" if target != TARGET else "failed", event=True)
        return {"selected": None, "action": "manual_communication", "activated": False}
    return {"selected": BASELINE.model_dump(), "action": "retain" if requested == BASELINE else "fallback",
            "activated": False}


def _account(db: Session, owner: int) -> bool:
    if owner <= 0 or not db.query(models.User.id).filter_by(id=owner).first():
        return False
    return not jobs.shared or not db.scalar(text(
        "SELECT 1 FROM sv_coord WHERE scope='deleting' AND owner=:uid"), {"uid": owner})


def private_version(db: Session, owner: int, version: int) -> Record:
    """Internal inspection in a fresh maintenance session. Never return model bytes."""
    if not _account(db, owner):
        raise ValueError("account_unavailable")
    row = db.query(models.AdaptationModel).populate_existing().filter_by(
        user_id=owner, version=version, status="test_only").one_or_none()
    if not row or row.format != "synthetic_json":
        raise ValueError("version_unavailable")
    job = db.query(models.AdaptationJob).populate_existing().filter_by(
        user_id=owner, id=row.job_id, artifact_id=row.id, status="completed_test_only").one_or_none()
    if not job or jobs._hash(job.config) != job.config_checksum:
        raise ValueError("job_unavailable")
    cfg = jobs.TrainingConfig.model_validate(job.config)
    data = db.query(models.AdaptationDataset).populate_existing().filter_by(
        user_id=owner, id=job.dataset_id, revision=row.dataset_revision, status="ready").one_or_none()
    if (not data or cfg.dataset_id != data.id or cfg.dataset_revision != data.revision
            or (row.base_model, row.base_revision, row.trainer) != (cfg.base.identity, cfg.base.revision, cfg.trainer)):
        raise ValueError("lineage_mismatch")
    jobs.verify_dataset(db, data)
    raw = jobs.ARTIFACT_STORE.read(owner, row.storage_key, 65536)
    if len(raw) != row.size_bytes or hashlib.sha256(raw).hexdigest() != row.checksum:
        raise ValueError("checksum_mismatch")
    payload = json.loads(raw)
    if (not isinstance(payload, dict) or payload.get("classification") != "synthetic_test_only"
            or payload.get("config_checksum") != job.config_checksum or payload.get("neural_training") is not False):
        raise ValueError("invalid_control")
    return Record(identity=f"control-{row.id}", version=version, kind="synthetic",
        architecture=row.format, provider=row.trainer, runtime="phase5b/control-v1/cpu",
        sha256=row.checksum, provenance=f"job-{job.id}/attempt-{job.attempt}/{row.base_model}@{row.base_revision}",
        languages=(), limitations="No acoustic weights", rights="Private test only",
        dataset=data.revision, training_config=job.config_checksum,
        evidence=jobs._hash(row.evaluation) if row.evaluation else None)


@telemetry.timed("reconciliation")
def inventory(db: Session, owner: int) -> dict[str, int]:
    """Advisory counts only, including residual files after account deletion."""
    if owner <= 0:
        raise ValueError("invalid_owner")
    live = _account(db, owner)
    expected = {}
    limit = 512
    for cls in (models.AdaptationDataset, models.AdaptationModel):
        rows = db.query(cls).populate_existing().filter_by(user_id=owner).limit(limit + 1).all()
        if len(rows) > limit:
            raise ValueError("inventory_limit")
        for row in rows:
            key = row.storage_key if cls is models.AdaptationModel else f"dataset-{row.revision}.json"
            expected[key] = row
    counts = Counter()
    root = jobs.private_root() / f"u{owner}"
    if root.is_symlink() or root.resolve() != root:
        raise ValueError("unsafe_root")
    for index, path in enumerate(root.iterdir() if root.exists() else ()):
        if index >= limit:
            raise ValueError("inventory_limit")
        row = expected.pop(path.name, None)
        if path.is_symlink() or path.resolve() != path:
            state = "unsafe"
        elif not live:
            state = "account_residual"
        elif row is None:
            state = ("partial" if path.name.endswith(".partial") else
                     "work_review" if re.fullmatch(r"work-\d+(?:-\d+)?", path.name) else "orphan_review")
        elif row.status in ("revoked", "deleted"):
            state = "revoked_residual"
        else:
            try:
                if isinstance(row, models.AdaptationModel):
                    private_version(db, owner, row.version)
                else:
                    jobs.verify_dataset(db, row)
                state = "verified"
            except (ValueError, HTTPException, OSError, AttributeError):
                state = "invalid"
        counts[state] += 1
    counts["missing"] = sum(r.status not in ("revoked", "deleted") for r in expected.values())
    if any(n for key, n in counts.items() if key != "verified"):
        telemetry.observe("reconciliation", "review", event=True)
    return dict(counts)
