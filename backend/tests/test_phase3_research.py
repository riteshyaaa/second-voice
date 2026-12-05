"""Synthetic, non-speech Phase 3 infrastructure tests; no model claims."""
import asyncio
import hashlib
import io
import json
import sys
import wave
from dataclasses import replace
from pathlib import Path

import pytest

from app.research.phase3 import (BenchmarkConfig, DatasetError, aggregate, assign_splits,
                                 compare_paired, derive_manifest, leakage_errors, load_registry, normalize_text,
                                 public_report, run_benchmark, score, validate_manifest)

REGISTRY = Path(__file__).resolve().parents[2] / "docs/v3/datasets.registry.json"


def wav_bytes(rate=16000, seconds=.2):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(rate * seconds))
    return out.getvalue()


def fixture(tmp_path, *, data=None, path="a.wav", sample_id="a", speaker="s1"):
    data = data if data is not None else wav_bytes()
    (tmp_path / path).write_bytes(data)
    row = {"sample_id": sample_id, "dataset_id": "synthetic_fixture", "speaker_id": speaker,
           "audio_path": path, "reference_transcript": "hello 2", "language": "en",
           "duration_s": .2, "sample_rate": 16000, "channels": 1,
           "license_ref": "project-generated synthetic PCM; no human voice",
           "audio_sha256": hashlib.sha256(data).hexdigest()}
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(json.dumps(row) + "\n", encoding="utf-8")
    return row, manifest


def test_registry_and_permission_gate(tmp_path):
    registry = load_registry(REGISTRY)
    assert len(registry) == 8
    assert registry["ua_speech"]["permitted_uses"]["evaluate"] is False
    bad = {"schema_version": 1, "datasets": [{**registry["ua_speech"], "permitted_uses":
           {"evaluate": True, "train": False, "third_party": False, "redistribute": False}}]}
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(bad))
    with pytest.raises(DatasetError):
        load_registry(path)


def test_manifest_valid_and_corrupt(tmp_path):
    row, manifest = fixture(tmp_path)
    reg = load_registry(REGISTRY)
    assert validate_manifest(manifest, tmp_path, reg, processing=True)["sample_count"] == 1
    (tmp_path / "a.wav").write_bytes(b"RIFFbad")
    check = validate_manifest(manifest, tmp_path, reg)
    assert not check["valid"] and check["error_count"] == 1
    assert "checksum" in check["errors"][0]["message"]


def test_manifest_rejects_matching_checksum_corrupt_audio_and_unsupported(tmp_path):
    row, manifest = fixture(tmp_path, data=b"RIFFbad")
    check = validate_manifest(manifest, tmp_path, load_registry(REGISTRY))
    assert not check["valid"] and "audio" in check["errors"][0]["message"].lower()
    row["audio_path"] = "a.exe"
    (tmp_path / "a.exe").write_bytes(wav_bytes())
    row["audio_sha256"] = hashlib.sha256((tmp_path / "a.exe").read_bytes()).hexdigest()
    manifest.write_text(json.dumps(row) + "\n")
    check = validate_manifest(manifest, tmp_path, load_registry(REGISTRY))
    assert not check["valid"] and "extension" in check["errors"][0]["message"]


def test_manifest_path_traversal_and_missing(tmp_path):
    row, manifest = fixture(tmp_path)
    for unsafe in ("../outside.wav", "missing.wav"):
        row["audio_path"] = unsafe
        manifest.write_text(json.dumps(row) + "\n")
        assert not validate_manifest(manifest, tmp_path, load_registry(REGISTRY))["valid"]


def test_manifest_duplicate_and_metadata(tmp_path):
    row, manifest = fixture(tmp_path)
    manifest.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n")
    check = validate_manifest(manifest, tmp_path, load_registry(REGISTRY))
    assert check["error_count"] == 1 and "duplicate" in check["errors"][0]["message"]
    row["reference_transcript"] = ""
    manifest.write_text(json.dumps(row) + "\n")
    assert not validate_manifest(manifest, tmp_path, load_registry(REGISTRY))["valid"]


def test_manifest_limit_and_duration_mismatch(tmp_path):
    row, manifest = fixture(tmp_path)
    row["duration_s"] = 4.0
    manifest.write_text(json.dumps(row) + "\n")
    assert "duration" in validate_manifest(manifest, tmp_path, load_registry(REGISTRY))["errors"][0]["message"]
    row["duration_s"] = .2
    manifest.write_text(json.dumps(row) + "\n" + json.dumps({**row, "sample_id": "b"}) + "\n")
    with pytest.raises(DatasetError, match="sample limit"):
        validate_manifest(manifest, tmp_path, load_registry(REGISTRY), max_samples=1)


def test_splits_reproducible_and_leakage():
    rows = [{"sample_id": f"s{i}", "speaker_id": f"p{i}", "audio_sha256": f"hash{i}"} for i in range(8)]
    a = assign_splits(rows, protocol="generalization", seed=12)
    assert a == assign_splits(rows, protocol="generalization", seed=12)
    assert {r["split"] for r in a} == {"train", "validation", "test"}
    leaked = a + [{**a[0], "sample_id": "other", "split": "test"}]
    assert any("speaker overlap" in e for e in leakage_errors(leaked, protocol="generalization"))
    assert any("cross-split" in e for e in leakage_errors(leaked, protocol="generalization"))


def test_personalization_session_isolation_and_small_data():
    rows = [{"sample_id": f"s{i}", "speaker_id": "p", "session_id": f"visit{i // 2}",
             "audio_sha256": f"hash{i}"} for i in range(4)]
    split = assign_splits(rows, protocol="personalization", seed=7)
    assert {r["split"] for r in split} == {"calibration", "evaluation"}
    assert not leakage_errors(split, protocol="personalization")
    one = assign_splits(rows[:1], protocol="personalization", seed=7)
    assert one[0]["split"] == "evaluation"  # no invented calibration set


def test_normalization_and_error_counts():
    assert normalize_text("  HéLLo, २! ", "hinglish") == "héllo २"
    assert normalize_text("नमस्ते, India 2!", "hinglish") == "नमस्ते india 2"
    result = score("one two three", "one four four three", "en")
    assert result["normalized_wer"]["substitutions"] == 1
    assert result["normalized_wer"]["insertions"] == 1
    assert result["normalized_wer"]["rate"] == pytest.approx(2 / 3)
    assert score("Take 2", "Take 3", "en")["normalized_wer"]["errors"] == 1
    assert score("", "hello", "en")["normalized_wer"]["rate"] is None
    assert score("", "", "en")["normalized_cer"]["rate"] == 0


def test_aggregate_failed_accounting_and_small_latency():
    good = {"status": "success", "hypothesis": "a", "duration_s": 1.0, "asr_latency_s": .5,
            "metrics": score("a", "a", "en")}
    summary = aggregate([good, {"status": "timeout"}, {"status": "failure"},
                         {"status": "skipped", "reason": "unsupported_language"}])
    assert summary["attempted"] == 4 and summary["successful"] == 1
    assert summary["timed_out"] == 1 and summary["failed"] == 1
    assert summary["unsupported_language"] == 1 and summary["success_rate"] == .25
    assert summary["asr_latency_s"]["p95"] is None


def test_derivative_preserves_original_and_provenance(tmp_path):
    row, _ = fixture(tmp_path)
    before = (tmp_path / "a.wav").read_bytes()
    derived = derive_manifest([row], tmp_path, tmp_path / "derived")
    assert (tmp_path / "a.wav").read_bytes() == before
    assert derived[0]["derivative"]["source_audio_sha256"] == row["audio_sha256"]
    assert derived[0]["derivative"]["method"] == "normalize_to_wav16k"
    assert derived[0]["derivative"]["quality"]["duration_s"] == pytest.approx(.2)
    with pytest.raises(DatasetError):
        derive_manifest([row], tmp_path, tmp_path)


def test_derivative_failure_cleans_partial_batch(tmp_path):
    row, _ = fixture(tmp_path)
    bad = {**row, "sample_id": "bad", "audio_path": "missing.wav"}
    with pytest.raises(FileNotFoundError):
        derive_manifest([row, bad], tmp_path, tmp_path / "derived")
    assert not list((tmp_path / "derived").iterdir())


class FakeProvider:
    name = "local-whisper"
    def supported_languages(self):
        return ["en"]
    async def transcribe(self, data, mime, language_hint, keywords):
        return {"provider": self.name, "model_version": "fake-test-only", "text": "hello 2", "fallback": False}


def test_benchmark_mock_accounting_and_public_redaction(tmp_path):
    row, _ = fixture(tmp_path)
    row["split"] = "test"
    reg = load_registry(REGISTRY)
    config = BenchmarkConfig(provider="local-whisper", model_id="fake-test-only", model_revision="none",
                             dataset_id="synthetic_fixture", dataset_version="phase3-fixture-1", split="test")
    run = asyncio.run(run_benchmark([row], tmp_path, FakeProvider(), config, reg))
    assert run["aggregate"]["successful"] == 1
    assert run["audio_processing"]["version"] == "none"
    assert run["aggregate"]["metrics"]["normalized_wer"]["rate"] == 0
    assert "private_rows" not in public_report(run) and "by_speaker" not in public_report(run)
    assert public_report(run)["config"]["model_id"] == "fake-test-only"
    assert public_report(run)["aggregate"]["suppressed"]
    with pytest.raises(DatasetError):
        asyncio.run(run_benchmark([row], tmp_path, FakeProvider(),
                    replace(config, dataset_id="ua_speech", dataset_version=reg["ua_speech"]["version"]), reg))


def test_provider_failure_and_timeout(tmp_path):
    row, _ = fixture(tmp_path)
    row["split"] = "test"
    reg = load_registry(REGISTRY)
    config = BenchmarkConfig(provider="local-whisper", model_id="fake-test-only", model_revision="none",
                             dataset_id="synthetic_fixture", dataset_version="phase3-fixture-1", split="test", timeout_s=1)
    class Bad(FakeProvider):
        async def transcribe(self, *args):
            raise RuntimeError("provider failed")
    class Slow(FakeProvider):
        async def transcribe(self, *args):
            await asyncio.sleep(1.1)
    class Fallback(FakeProvider):
        async def transcribe(self, *args):
            return {"provider": "dev-fallback", "text": "", "fallback": True}
    assert asyncio.run(run_benchmark([row], tmp_path, Bad(), config, reg))["aggregate"]["failed"] == 1
    assert asyncio.run(run_benchmark([row], tmp_path, Slow(), config, reg))["aggregate"]["timed_out"] == 1
    assert asyncio.run(run_benchmark([row], tmp_path, Fallback(), config, reg))["aggregate"]["failed"] == 1


def test_paired_comparison_rejects_mismatched_sample_sets(tmp_path):
    row, _ = fixture(tmp_path)
    row["split"] = "test"
    reg = load_registry(REGISTRY)
    config = BenchmarkConfig(provider="local-whisper", model_id="fake-test-only", model_revision="none",
                             dataset_id="synthetic_fixture", dataset_version="phase3-fixture-1", split="test")
    a = asyncio.run(run_benchmark([row], tmp_path, FakeProvider(), config, reg))
    b = asyncio.run(run_benchmark([row], tmp_path, FakeProvider(), replace(config, representation="normalized"), reg))
    paired = compare_paired(a, b)
    assert paired["attempted_pairs"] == paired["scored_pairs"] == 1
    assert paired["samples_with_additional_deletions"] == 0
    b["private_rows"][0]["source_audio_sha256"] = "other"
    with pytest.raises(DatasetError):
        compare_paired(a, b)
    b["private_rows"][0]["source_audio_sha256"] = a["private_rows"][0]["source_audio_sha256"]
    b["private_rows"][0]["sample_id"] = "different"
    with pytest.raises(DatasetError):
        compare_paired(a, b)


def test_personalization_repeated_utterance_is_leakage():
    rows = [{"sample_id": "one", "speaker_id": "p", "session_id": "s1", "utterance_id": "prompt1",
             "audio_sha256": "hash1", "split": "calibration"},
            {"sample_id": "two", "speaker_id": "p", "session_id": "s2", "utterance_id": "prompt1",
             "audio_sha256": "hash2", "split": "evaluation"}]
    assert any("utterance overlap" in e for e in leakage_errors(rows, protocol="personalization"))


def test_private_cli_validate_split_derive(tmp_path, monkeypatch):
    from scripts.phase3_dataset import main

    _, manifest = fixture(tmp_path)
    common = ["--registry", str(REGISTRY), "--manifest", str(manifest),
              "--data-root", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", ["phase3_dataset", "validate", *common])
    assert main() == 0
    split = tmp_path / "split.jsonl"
    monkeypatch.setattr(sys, "argv", ["phase3_dataset", "split", *common,
                                     "--output", str(split), "--seed", "42"])
    assert main() == 0 and split.is_file()
    output = tmp_path / "derived.jsonl"
    monkeypatch.setattr(sys, "argv", ["phase3_dataset", "derive", "--registry", str(REGISTRY),
                                     "--manifest", str(split), "--data-root", str(tmp_path),
                                     "--derivative-root", str(tmp_path / "derived"), "--output", str(output)])
    assert main() == 0 and output.is_file()
    assert json.loads(output.read_text())["derivative"]["source_audio_sha256"]
