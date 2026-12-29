"""Offline, private Phase 3 trials. No application storage, recruitment or training."""
from __future__ import annotations

import hashlib
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, AwareDatetime

from . import phase3

ROOT = Path(__file__).resolve().parents[3]
REGISTRY = ROOT / "docs/v3/datasets.registry.json"
ARMS = ("meta", "whisper", "selective")


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Permission(Record):
    speaker_id: str = Field(min_length=1, max_length=100)
    audio_sha256: str = Field(pattern="^[0-9a-f]{64}$")
    approval_ref: str = Field(min_length=1, max_length=128)
    intended_words: str = Field(min_length=1, max_length=512)
    speaker_confirmed: bool
    store: bool
    evaluate: bool
    meta_audio: bool
    revoked: bool
    granted_at: AwareDatetime
    expires_at: AwareDatetime


class Outcome(Record):
    # Recorded separately from ASR. A missing or uncertain judgment isn't success.
    meaning: Literal["preserved", "changed", "uncertain"] | None = None
    mode: Literal["word", "sentence", "mixed", "none"] | None = None
    time_to_communicate_ms: int | None = Field(default=None, gt=0)
    corrections: int | None = Field(default=None, ge=0)
    review_ms: int | None = Field(default=None, ge=0)


def private(path: Path) -> Path:
    path = path.resolve(strict=True)
    if path.is_relative_to(ROOT):
        raise phase3.DatasetError("Keep private data outside the checkout")
    return path


def permission(root: Path, row: dict, *, cloud: bool) -> Permission:
    path = (root / "permissions" / (row["audio_sha256"] + ".json")).resolve(strict=True)
    if not path.is_relative_to(root) or path.stat().st_size > 16384:
        raise phase3.DatasetError("Invalid permission file")
    grant = Permission.model_validate_json(path.read_bytes())
    now = datetime.now(timezone.utc)
    if (grant.audio_sha256 != row["audio_sha256"] or grant.speaker_id != row["speaker_id"]
            or not grant.granted_at <= now < grant.expires_at or grant.revoked
            or not (grant.evaluate and grant.store and grant.speaker_confirmed)
            or (cloud and not grant.meta_audio)):
        raise phase3.DatasetError("No current permission for this trial")
    return grant


def held_out(root: Path, *, cloud: bool) -> list[dict]:
    root = private(root)
    registry = phase3.load_registry(REGISTRY)
    manifest = (root / "manifest.jsonl").resolve(strict=True)
    if not manifest.is_relative_to(root):
        raise phase3.DatasetError("Invalid manifest path")
    # Check scope and expiry before the decoder opens any audio, including non-test splits.
    if manifest.stat().st_size > 6_553_600:
        raise phase3.DatasetError("Manifest too large")
    snapshot = manifest.read_bytes()
    lines = snapshot.splitlines()
    if not 0 < len(lines) <= 100:
        raise phase3.DatasetError("Expected 1–100 samples")
    for line in lines:
        if len(line) > 65536:
            raise phase3.DatasetError("Line too large")
        row = json.loads(line)
        dataset = registry[row["dataset_id"]]
        uses = dataset["permitted_uses"]
        transfer = cloud and row.get("split") == "test"
        if (not uses["evaluate"] or (transfer and not uses["third_party"])
                or row["language"] not in {"en", "hi", "hinglish"}
                or not isinstance(row["audio_sha256"], str)
                or len(row["audio_sha256"]) != 64
                or any(c not in "0123456789abcdef" for c in row["audio_sha256"])):
            raise phase3.DatasetError("Ineligible sample or transfer")
        permission(root, row, cloud=transfer)
    report = phase3.validate_manifest(manifest, root, registry)
    rows = report["samples"]
    test = [r for r in rows if r["split"] == "test"]
    if (manifest.read_bytes() != snapshot or not report["valid"] or not test
            or phase3.leakage_errors(rows, protocol="generalization")):
        raise phase3.DatasetError("Invalid or overlapping evaluation split")
    return test


def read_original(root: Path, row: dict) -> bytes:
    data = phase3._read_bounded(phase3._safe_path(root, row["audio_path"]))
    if hashlib.sha256(data).hexdigest() != row["audio_sha256"]:
        raise phase3.DatasetError("Recording changed since validation")
    return data


def summarize(rows: list[dict]) -> dict:
    """Micro-average acoustic errors. Keep adjudication and timed tasks separate."""
    results = {}
    for arm in ARMS:
        attempts = [r[arm] for r in rows]
        successes = [r for r in attempts if r["status"] in {"ok", "empty"}]
        labels = [r["outcome"].meaning for r in successes]
        judged = sum(label in ("changed", "preserved") for label in labels)
        stats = dict(attempted=len(attempts), failed=len(attempts) - len(successes),
                     empty=sum(r["status"] == "empty" for r in successes),
                     changed=labels.count("changed"), judged=judged,
                     uncertain=labels.count("uncertain"), unjudged=labels.count(None),
                     meaning_error_rate=labels.count("changed") / judged if judged else None)
        for metric in ("normalized_wer", "normalized_cer"):
            units = sum(r["scores"][metric]["reference_units"] for r in successes)
            errors = sum(r["scores"][metric]["errors"] for r in successes)
            stats[metric] = dict(errors=errors, units=units, rate=errors / units if units else None)
        results[arm] = stats
    paired = [r for r in rows if all(r[a]["status"] in {"ok", "empty"} for a in ARMS)]
    results["paired"] = len(paired)
    results["paired_wer"] = {}
    for arm in ARMS:
        scores = [r[arm]["scores"]["normalized_wer"] for r in paired]
        units = sum(s["reference_units"] for s in scores)
        results["paired_wer"][arm] = sum(s["errors"] for s in scores) / units if units else None
    results["tasks"] = {}
    for mode in ("word", "sentence", "mixed", "none"):
        tasks = [r[a]["outcome"] for r in rows for a in ARMS if r[a]["outcome"].mode == mode]
        fields = ("time_to_communicate_ms", "corrections", "review_ms")
        complete = [t for t in tasks if all(getattr(t, f) is not None for f in fields)]
        results["tasks"][mode] = {"recorded": len(tasks), "complete": len(complete),
                                  **{f: statistics.median(getattr(t, f) for t in complete)
                                     if complete else None for f in fields}}
    return results
