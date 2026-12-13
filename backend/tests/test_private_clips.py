"""No real recordings, recognition, trainer or cloud calls."""
import hashlib
import json

import pytest

from scripts import private_clips
from scripts.phase13_runtime import fixture
from test_audio_utils import valid_wav


def test_private_probe_requires_explicit_root(monkeypatch):
    monkeypatch.delenv("SV_BENCH_ROOT", raising=False)
    with pytest.raises(ValueError, match="SV_BENCH_ROOT"):
        fixture("en")


def test_synthetic_archive_integrity(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    monkeypatch.setenv("SV_BENCH_ROOT", str(root))
    clips = root / "infrastructure/bench-clips"
    clips.mkdir(parents=True)
    rel = "infrastructure/bench-clips/synthetic.wav"
    raw = valid_wav()
    (root / rel).write_bytes(raw)
    manifest = json.dumps([{"language": "en", "file": rel}]).encode()
    (clips / "refs.jsonl").write_bytes(manifest)
    with pytest.raises(ValueError, match="manifest"):
        fixture("en")
    monkeypatch.setattr(private_clips, "MANIFEST", hashlib.sha256(manifest).hexdigest())
    monkeypatch.setattr(private_clips, "HASHES", {rel: hashlib.sha256(raw).hexdigest()})
    assert fixture("en") == raw
    with pytest.raises(ValueError, match="Invalid"):
        private_clips.verified_clip(root, "../other.wav")
    (root / rel).write_bytes(b"changed")
    with pytest.raises(ValueError, match="Unexpected"):
        fixture("en")
