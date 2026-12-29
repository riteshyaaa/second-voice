import asyncio
import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.research import communication_trials as trials, paired_asr as paired, phase3
from test_audio_utils import valid_wav


@pytest.fixture
def trial(tmp_path):
    data = valid_wav()
    digest = hashlib.sha256(data).hexdigest()
    now = datetime.now(timezone.utc)
    row = dict(audio_sha256=digest, sample_id="x", speaker_id="s", dataset_id="synthetic_fixture",
               reference_transcript="synthetic", language="en", split="test", channels=1,
               sample_rate=16000, duration_s=0.1, audio_path="fixture.wav",
               license_ref=phase3.load_registry(trials.REGISTRY)["synthetic_fixture"]["license_ref"])
    (tmp_path / "fixture.wav").write_bytes(data)
    (tmp_path / "manifest.jsonl").write_text(json.dumps(row))
    grant = dict(audio_sha256=digest, speaker_id="s", approval_ref="engineering-test",
                 intended_words="synthetic intent", speaker_confirmed=True, store=True, evaluate=True,
                 meta_audio=False, revoked=False, granted_at=(now - timedelta(days=1)).isoformat(),
                 expires_at=(now + timedelta(days=1)).isoformat())
    (tmp_path / "permissions").mkdir()
    path = tmp_path / "permissions" / (digest + ".json")
    path.write_text(json.dumps(grant))
    return tmp_path, path, grant


def test_manifest_and_registry_cannot_be_overridden_by_participant(trial):
    root, path, grant = trial
    rows = trials.held_out(root, cloud=False)
    assert trials.permission(root, rows[0], cloud=False).intended_words != rows[0]["reference_transcript"]
    path.write_text(json.dumps(dict(grant, meta_audio=True)))
    with pytest.raises(phase3.DatasetError):
        trials.held_out(root, cloud=True)
    (root / "fixture.wav").write_bytes(b"changed")
    with pytest.raises(phase3.DatasetError):
        trials.read_original(root, rows[0])


@pytest.mark.parametrize("changes", [
    {"speaker_id": "other"}, {"revoked": True}, {"evaluate": False}, {"store": False},
    {"speaker_confirmed": False}, {"expires_at": "2020-01-01T00:00:00Z"},
    {"granted_at": "2099-01-01T00:00:00Z"}, {"audio_sha256": "a" * 64}
])
def test_consent_fails_before_decode(trial, changes, monkeypatch):
    root, path, grant = trial
    monkeypatch.setattr(phase3, "probe_audio", lambda *_: pytest.fail("must not decode"))
    path.write_text(json.dumps({**grant, **changes}))
    with pytest.raises(phase3.DatasetError):
        trials.held_out(root, cloud=False)


def test_failures_empty_meaning_and_time_have_separate_denominators():
    failure = {"status": "failed"}
    blank = {"status": "empty", "text": ""}
    short = {"status": "ok", "text": "नहीं"}
    other = {"status": "ok", "text": "हाँ"}
    result = paired.score_trial(short, other, "हाँ", "hi")
    assert result["selective"]["text"] == "नहीं"  # no oracle
    assert result["selective"]["review_other"] == "हाँ"
    result["meta"]["outcome"] = trials.Outcome(meaning="changed", mode="word",
        time_to_communicate_ms=1000, corrections=1, review_ms=250)
    second = paired.score_trial(failure, other, "हाँ", "hi")
    third = paired.score_trial(blank, other, "हाँ", "hi")
    assert second["selective"]["text"] == third["selective"]["text"] == "हाँ"
    summary = trials.summarize([result, second, third])
    assert summary["meta"]["meaning_error_rate"] == 1
    assert summary["meta"]["normalized_wer"]["errors"] == 2
    assert summary["meta"]["empty"] == summary["meta"]["failed"] == 1
    assert summary["paired"] == 2
    assert summary["whisper"]["meaning_error_rate"] is None
    assert summary["tasks"]["word"]["review_ms"] == 250
    assert summary["tasks"]["sentence"]["review_ms"] is None
    assert "हाँ" not in json.dumps(summary, ensure_ascii=False)


def test_no_rewrite_for_long_messages():
    primary = {"status": "ok", "text": "Please do not call"}
    assert paired.trigger(primary) is None
    assert paired.selective(primary, {"status": "ok", "text": "Call"})["text"] == primary["text"]


def test_comparison_rechecks_transfer_after_local_work(trial, monkeypatch):
    root, path, grant = trial
    calls = []

    async def fake(data, mime, hint, name):
        calls.append(name)
        if name == "local-whisper":
            path.write_text(json.dumps(dict(grant, revoked=True)))
        return {"status": "ok", "text": "synthetic"}

    monkeypatch.setattr(paired, "recognize", fake)
    with pytest.raises(phase3.DatasetError):
        asyncio.run(paired.compare(root))
    assert not calls
    registry = phase3.load_registry(trials.REGISTRY)
    registry["synthetic_fixture"]["permitted_uses"]["third_party"] = True
    monkeypatch.setattr(phase3, "load_registry", lambda _: registry)
    with pytest.raises(phase3.DatasetError):
        asyncio.run(paired.compare(root))
    assert not calls
    path.write_text(json.dumps(dict(grant, meta_audio=True)))
    with pytest.raises(phase3.DatasetError):
        asyncio.run(paired.compare(root))
    assert calls == ["local-whisper"]
