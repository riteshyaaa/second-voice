"""Offline only. The 5B fixture creates disposable accounts, WAVs and JSON controls."""
import hashlib
import json

import pytest
from pydantic import ValidationError

from app import asr_worker, models
from app.research import lifecycle as lc, phase15 as p
from app.services import adaptation as jobs
from lifecycle_fixtures import client, config, dataset, user


def test_validation_and_denial():
    assert lc.BUNDLE["model.bin"] == asr_worker.EXPECTED
    for change in (dict(sha256="bad"), dict(approval="approved"), dict(version=0), dict(kind="production")):
        with pytest.raises(ValidationError):
            lc.Record(**(lc.BASELINE.model_dump() | change))
    candidate = lc.Record(**(lc.BASELINE.model_dump() | dict(kind="experimental", runtime="wrong")))
    reasons = lc.promotion_blockers(candidate, consent_current=False, evidence="synthetic_test")
    assert {"incompatible", "consent_missing", "synthetic_evidence"} <= set(reasons)
    forged = lc.BASELINE.model_copy(update=dict(kind="experimental", dataset="a"*64, training_config="b"*64))
    assert "approval_missing" in lc.promotion_blockers(forged, consent_current=True, evidence="trusted_real")


def test_recovery_and_integrity(tmp_path, monkeypatch):
    root = tmp_path / "bundle"
    root.mkdir()
    path = root / "model.bin"
    path.write_bytes(b"fixture")
    expected = {"model.bin": hashlib.sha256(b"fixture").hexdigest()}
    monkeypatch.setattr(lc, "BUNDLE", expected)
    pinned = lc.BASELINE.model_copy(update={"sha256": jobs._hash(expected)})
    monkeypatch.setattr(lc, "BASELINE", pinned)
    other = pinned.model_copy(update=dict(version=2, kind="synthetic"))
    assert lc.rollback_plan(other, root / ".." / "bundle", lc.TARGET)["action"] == "fallback"
    assert lc.rollback_plan(pinned, root, "gpu")["selected"] is None
    path.write_bytes(b"changed")
    assert lc.rollback_plan(other, root, lc.TARGET) == dict(selected=None, action="manual_communication", activated=False)
    path.unlink()
    assert not lc.check_bundle(root, expected)


def test_symlink_bundle(tmp_path):
    root = tmp_path / "bundle"
    root.mkdir()
    path = root / "model.bin"
    expected = {"model.bin": hashlib.sha256(b"fixture").hexdigest()}
    target = tmp_path / "real"
    target.write_bytes(b"fixture")
    try:
        path.symlink_to(target)
    except OSError:
        pytest.skip("Windows symlink privilege unavailable")
    assert not lc.check_bundle(root, expected)


def test_replay_and_split():
    exp = p.fixture(7)
    a = p.track(exp)
    b = p.track(p.Experiment.model_validate_json(json.dumps(a["configuration"])))
    assert a["experiment_sha256"] == b["experiment_sha256"] != p.track(p.fixture(8))["experiment_sha256"]
    report = a["report"]
    assert report["mode"] == "synthetic_test" and not report["effectiveness_evidence"]
    assert not report["promotion_allowed"]
    assert report["results"]["validation"]["languages"]["hi"]["candidate"]["failed"] == 1
    result = report["results"]["test"]["overall"]
    assert result["candidate"]["abstained"] == 1
    assert {"strict_wer", "strict_cer", "meaning_changed"} <= set(result["alerts"])
    bad = a["configuration"]
    for pair in bad["pairs"]:
        pair["speaker_id"] = "same"
    with pytest.raises(ValidationError):
        p.Experiment.model_validate_json(json.dumps(bad))


def test_crash_residuals_and_no_overwrite(user):
    _, owner = user
    key = "test-model-" + "a"*64 + ".json"
    path = jobs._private_file(owner, key)
    partial = path.with_name(key + ".partial")
    partial.write_bytes(b"unfinished")
    with pytest.raises(FileExistsError):
        jobs._write_once(path, b"other")
    assert partial.read_bytes() == b"unfinished"
    path.write_bytes(b"orphan")
    with jobs.SessionLocal() as db:
        assert lc.inventory(db, owner) == {"partial": 1, "orphan_review": 1, "missing": 0}
        assert path.read_bytes() == b"orphan"
        jobs._private_file(owner + 10000, key).write_bytes(b"residual")
        assert lc.inventory(db, owner + 10000)["account_residual"] == 1


def test_private_lineage_and_revocation(user):
    headers, owner = user
    data, clips = dataset(headers)
    with jobs.SessionLocal() as db:
        ident = jobs.create_job(db, owner, jobs.TrainingConfig(**config(data))).id
    jobs.run_job(ident)
    with jobs.SessionLocal() as db:
        record = lc.private_version(db, owner, 1)
        assert record.stage == "test_only" and record.dataset == data["revision"]
        assert lc.inventory(db, owner)["verified"] == 2
        with pytest.raises(ValueError):
            lc.private_version(db, owner + 1, 1)
        row = db.query(models.AdaptationModel).filter_by(user_id=owner).one()
        path = jobs._private_file(owner, row.storage_key)
        path.write_bytes(b"corrupt")
        assert lc.inventory(db, owner)["invalid"] == 1
    assert client.patch(f"/api/v1/calibration/{clips[0]}/training-consent", headers=headers,
                        json={"granted": False}).status_code == 200
    with jobs.SessionLocal() as db:
        with pytest.raises(ValueError):
            lc.private_version(db, owner, 1)
        assert not path.exists()


def test_interrupted_publication(user, monkeypatch):
    headers, owner = user
    data, _ = dataset(headers)
    with jobs.SessionLocal() as db:
        ident = jobs.create_job(db, owner, jobs.TrainingConfig(**config(data))).id
    put = jobs.ARTIFACT_STORE.put

    def interrupted(*args):
        put(*args)
        raise OSError("simulated interruption after publish")

    monkeypatch.setattr(jobs.ARTIFACT_STORE, "put", interrupted)
    jobs.run_job(ident)
    with jobs.SessionLocal() as db:
        assert db.get(models.AdaptationJob, ident).status == "failed"
        assert lc.inventory(db, owner) == {"verified": 1, "orphan_review": 1, "missing": 0}
        with pytest.raises(ValueError):
            lc.private_version(db, owner, 1)


def test_inventory_interrupted_mid_scan_preserves_retry_evidence(user, monkeypatch):
    from pathlib import Path
    _, owner = user
    orphan = jobs._private_file(owner, "test-model-" + "a"*64 + ".json")
    partial = orphan.with_suffix(".json.partial")
    orphan.write_bytes(b"orphan")
    partial.write_bytes(b"partial")
    original = Path.iterdir

    def interrupt(folder):
        if folder != orphan.parent:
            yield from original(folder)
            return
        yield partial
        raise OSError("interrupted inventory")

    with jobs.SessionLocal() as db:
        with monkeypatch.context() as patch:
            patch.setattr(Path, "iterdir", interrupt)
            with pytest.raises(OSError, match="interrupted inventory"):
                lc.inventory(db, owner)
        assert lc.inventory(db, owner) == {"partial": 1, "orphan_review": 1, "missing": 0}
        assert partial.read_bytes() == b"partial" and orphan.read_bytes() == b"orphan"
