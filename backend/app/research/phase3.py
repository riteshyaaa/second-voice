"""Phase 3 dataset validation, split isolation and reproducible ASR scoring.

Manifests and per-sample reports are private artifacts. This module never
downloads data, writes source audio, or invokes a provider by itself.
"""
from __future__ import annotations

import asyncio
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import random
import re
import statistics
import sys
import time
import tracemalloc
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.services.audio_service import MAX_BYTES, NORMALIZE_VERSION, normalize_to_wav16k, probe_audio

STATUSES = {"ACCESSIBLE AND PERMITTED", "APPLICATION REQUIRED", "RESTRICTED",
            "LICENSE UNCLEAR", "ACCESS UNAVAILABLE"}
SPLITS = {"train", "validation", "test", "calibration", "evaluation"}
FORMATS = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".flac": "audio/flac"}
FIELDS = {"sample_id", "dataset_id", "speaker_id", "audio_path", "reference_transcript",
          "language", "duration_s", "sample_rate", "channels", "session_id",
          "speech_characteristics", "split", "provenance", "license_ref", "audio_sha256",
          "source_sample_id", "utterance_id", "derivative"}
REQUIRED = {"sample_id", "dataset_id", "speaker_id", "audio_path", "reference_transcript",
            "language", "duration_s", "sample_rate", "channels", "license_ref", "audio_sha256"}
NORMALIZATION_VERSION = "phase3-nfc-casefold-punctuation-1"


class DatasetError(ValueError):
    pass


def load_registry(path: Path) -> dict[str, dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or raw.get("schema_version") != 1 or not isinstance(raw.get("datasets"), list):
        raise DatasetError("registry schema_version 1 and datasets list required")
    out = {}
    for item in raw["datasets"]:
        if not isinstance(item, dict):
            raise DatasetError("dataset entry must be an object")
        needed = {"id", "version", "source_url", "license_ref", "access_status", "permitted_uses",
                  "languages", "speech_type", "manifest_location", "data_checksum", "dataset_size",
                  "acquisition_date", "preprocessing_version", "known_restrictions"}
        if needed - item.keys() or set(item) - needed:
            raise DatasetError(f"invalid registry fields for {item.get('id', '?')}")
        ident = item["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", ident) or ident in out:
            raise DatasetError("invalid or duplicate dataset id")
        url_ok = str(item["source_url"]).startswith("https://") or (ident == "synthetic_fixture" and item["source_url"] == "local://synthetic-fixture")
        if item["access_status"] not in STATUSES or not url_ok:
            raise DatasetError(f"invalid access status or URL: {ident}")
        uses = item["permitted_uses"]
        if not isinstance(uses, dict) or set(uses) != {"evaluate", "train", "third_party", "redistribute"} or any(type(v) is not bool for v in uses.values()):
            raise DatasetError(f"invalid permissions: {ident}")
        if item["access_status"] != "ACCESSIBLE AND PERMITTED" and any(uses.values()):
            raise DatasetError(f"unapproved dataset cannot be enabled: {ident}")
        if not isinstance(item["languages"], list) or not item["languages"] or not isinstance(item["known_restrictions"], list):
            raise DatasetError(f"languages/restrictions required: {ident}")
        if any(not isinstance(x, str) or not x.strip() for x in item["languages"] + item["known_restrictions"]):
            raise DatasetError(f"invalid language/restriction entry: {ident}")
        if not item["version"] or not item["license_ref"] or not item["speech_type"]:
            raise DatasetError(f"version/license/speech type required: {ident}")
        if item["manifest_location"] is not None and (not isinstance(item["manifest_location"], str) or not item["manifest_location"].strip()):
            raise DatasetError(f"invalid manifest location: {ident}")
        if item["data_checksum"] is not None and not re.fullmatch(r"[0-9a-f]{64}", str(item["data_checksum"])):
            raise DatasetError(f"invalid checksum: {ident}")
        if item["dataset_size"] is not None and (type(item["dataset_size"]) is not int or item["dataset_size"] < 0):
            raise DatasetError(f"invalid dataset size: {ident}")
        if item["acquisition_date"] is not None:
            try:
                datetime.strptime(item["acquisition_date"], "%Y-%m-%d")
            except (TypeError, ValueError) as exc:
                raise DatasetError(f"invalid acquisition date: {ident}") from exc
        if item["preprocessing_version"] is not None and (not isinstance(item["preprocessing_version"], str) or not item["preprocessing_version"]):
            raise DatasetError(f"invalid preprocessing version: {ident}")
        out[ident] = item
    return out


def _safe_path(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute() or "\\" in relative:
        raise DatasetError("audio_path must be a relative POSIX path")
    parts = Path(relative).parts
    if any(p in {".", ".."} for p in parts) or ":" in relative:
        raise DatasetError("audio_path escapes data root")
    root = root.resolve(strict=True)
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise DatasetError("audio_path escapes root or is not a file")
    return path


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_bounded(path: Path) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise DatasetError("audio exceeds Phase 2 byte limit")
    return data


def validate_manifest(manifest: Path, data_root: Path, registry: dict[str, dict], *,
                      max_samples: int = 100, processing: bool = False) -> dict:
    """Validate a bounded private JSONL manifest; never copy source recordings.

    processing=True verifies that Phase 2 can decode/normalize each input,
    but does not save derivatives. Dry-run and validation share this path.
    """
    if not 1 <= max_samples <= 1000:
        raise DatasetError("max_samples out of range")
    if manifest.stat().st_size > 32 * 1024 * 1024:
        raise DatasetError("manifest exceeds 32 MiB limit")
    rows, errors, ids, hashes = [], [], set(), {}
    with manifest.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(iter(lambda: stream.readline(65537), ""), 1):
            if not line.strip():
                continue
            if len(line) > 65536:
                raise DatasetError(f"manifest line {line_no} exceeds 64 KiB")
            if len(rows) + len(errors) >= max_samples:
                raise DatasetError("sample limit exceeded")
            try:
                row = json.loads(line)
                if not isinstance(row, dict) or REQUIRED - row.keys() or set(row) - FIELDS:
                    raise DatasetError("invalid manifest fields")
                if not all(isinstance(row[k], str) and row[k].strip() for k in
                           ("sample_id", "dataset_id", "speaker_id", "audio_path", "reference_transcript", "language", "license_ref")):
                    raise DatasetError("empty identifier, transcript or language")
                if any(ord(c) < 32 and c not in "\t\n" for c in row["reference_transcript"]):
                    raise DatasetError("control character in transcript")
                if len(row["reference_transcript"]) > 2048 or any(len(row[k]) > 512 for k in
                   ("sample_id", "speaker_id", "audio_path", "language")):
                    raise DatasetError("manifest field exceeds length limit")
                if row["sample_id"] in ids:
                    raise DatasetError("duplicate sample id")
                ids.add(row["sample_id"])
                dataset = registry.get(row["dataset_id"])
                if not dataset or not dataset["permitted_uses"]["evaluate"]:
                    raise DatasetError("dataset evaluation permission unavailable")
                if row["license_ref"] != dataset["license_ref"] or row["language"] not in dataset["languages"]:
                    raise DatasetError("license or language disagrees with registry")
                if row.get("split") is not None and row["split"] not in SPLITS:
                    raise DatasetError("invalid split")
                if row.get("speech_characteristics") is not None and not isinstance(row["speech_characteristics"], list):
                    raise DatasetError("invalid speech characteristics")
                if row.get("provenance") is not None and not isinstance(row["provenance"], dict):
                    raise DatasetError("invalid provenance")
                if row.get("derivative") is not None and not isinstance(row["derivative"], dict):
                    raise DatasetError("invalid derivative provenance")
                for field in ("duration_s", "sample_rate", "channels"):
                    if isinstance(row[field], bool) or not isinstance(row[field], (int, float)) or not math.isfinite(row[field]) or row[field] <= 0:
                        raise DatasetError(f"invalid {field}")
                path = _safe_path(data_root, row["audio_path"])
                mime = FORMATS.get(path.suffix.lower())
                if not mime:
                    raise DatasetError("unsupported file extension")
                if path.stat().st_size > MAX_BYTES:
                    raise DatasetError("audio exceeds Phase 2 byte limit")
                data = _read_bounded(path)
                digest = _sha(data)
                if row["audio_sha256"] != digest:
                    raise DatasetError("audio checksum mismatch")
                if digest in hashes and hashes[digest] != row["sample_id"]:
                    raise DatasetError("duplicate recording checksum")
                hashes[digest] = row["sample_id"]
                info = probe_audio(data, mime)
                if abs(info["source_duration_s_estimate"] - row["duration_s"]) > max(0.05, row["duration_s"] * 0.02):
                    raise DatasetError("duration differs from audio")
                if info["source_sample_rate"] != row["sample_rate"] or info["source_channels"] != row["channels"]:
                    raise DatasetError("sample rate/channels differ from audio")
                if processing:
                    normalize_to_wav16k(data, mime)
                rows.append(row)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                errors.append({"line": line_no, "code": type(exc).__name__, "message": str(exc)[:160]})
    return {"valid": not errors, "sample_count": len(rows), "error_count": len(errors),
            "errors": errors, "samples": rows}


def derive_manifest(rows: list[dict], data_root: Path, derivative_root: Path) -> list[dict]:
    """Create private normalized derivatives atomically, retaining source paths.

    Call only after validation, with an output directory on authorized private
    storage. Existing originals are never modified or deleted.
    """
    if data_root.resolve() == derivative_root.resolve():
        raise DatasetError("derivatives require a distinct directory")
    derivative_root.mkdir(parents=True, exist_ok=True)
    result, created = [], []
    try:
        for row in rows:
            result.append(_derive_one(row, data_root, derivative_root, created))
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return result


def _derive_one(row: dict, data_root: Path, derivative_root: Path, created: list[Path]) -> dict:
        source = _safe_path(data_root, row["audio_path"])
        data = _read_bounded(source)
        if _sha(data) != row["audio_sha256"]:
            raise DatasetError("original audio changed")
        normalized = normalize_to_wav16k(data, FORMATS[source.suffix.lower()])
        from app.services.audio_intelligence import analyze_wav16k
        quality = analyze_wav16k(normalized)
        rel = f"{row['sample_id']}_{_sha(data)[:12]}.wav"
        if not re.fullmatch(r"[A-Za-z0-9_-]+_[0-9a-f]{12}\.wav", rel):
            raise DatasetError("unsafe sample identifier for derivative")
        destination = derivative_root / rel
        if destination.exists():
            if _sha(destination.read_bytes()) != _sha(normalized):
                raise DatasetError("derivative collision")
        else:
            temp = destination.with_suffix(".partial")
            try:
                with temp.open("xb") as handle:
                    handle.write(normalized)
                os.link(temp, destination)
                created.append(destination)
            except BaseException:
                temp.unlink(missing_ok=True)
                raise
            temp.unlink(missing_ok=True)
        return {**row, "derivative": {"audio_path": rel, "audio_sha256": _sha(normalized),
                      "source_audio_sha256": row["audio_sha256"],
                      "method": "normalize_to_wav16k", "version": "normalize_to_wav16k-1",
                      "parameters": {"sample_rate": 16000, "channels": 1, "gain": "unchanged", "denoise": False},
                      "source_duration_s": row["duration_s"], "derived_duration_s": quality["duration_s"],
                      "quality": quality, "intelligibility_improvement": "unmeasured",
                      "created_at": datetime.now(timezone.utc).isoformat(),
                      "warnings": ["Downmix/resampling may alter detail; original remains authoritative."]}}


def leakage_errors(rows: list[dict], *, protocol: str) -> list[str]:
    errors, ids, checksums, sources = [], set(), {}, {}
    speakers: dict[str, set] = defaultdict(set)
    sessions: dict[tuple[str, str], set] = defaultdict(set)
    utterances: dict[tuple[str, str], set] = defaultdict(set)
    for row in rows:
        ident, split = row["sample_id"], row.get("split")
        if ident in ids:
            errors.append(f"duplicate sample id: {ident}")
        ids.add(ident)
        if split not in SPLITS:
            errors.append(f"missing/invalid split: {ident}")
            continue
        for key, seen in ((row.get("audio_sha256"), checksums), (row.get("source_sample_id"), sources)):
            if key and key in seen and seen[key] != split:
                errors.append(f"cross-split duplicate source/recording: {ident}")
            if key:
                seen[key] = split
        speakers[row["speaker_id"]].add(split)
        if row.get("session_id"):
            sessions[(row["speaker_id"], row["session_id"])].add(split)
        if row.get("utterance_id"):
            utterances[(row["speaker_id"], row["utterance_id"])].add(split)
    if protocol == "generalization":
        for speaker, parts in speakers.items():
            if len(parts) > 1:
                errors.append(f"speaker overlap: {speaker}")
    elif protocol == "personalization":
        for (speaker, session), parts in sessions.items():
            if "calibration" in parts and "evaluation" in parts:
                errors.append(f"calibration/evaluation session overlap: {speaker}/{session}")
        for (speaker, utterance), parts in utterances.items():
            if "calibration" in parts and "evaluation" in parts:
                errors.append(f"calibration/evaluation utterance overlap: {speaker}/{utterance}")
        for speaker, parts in speakers.items():
            if not parts <= {"calibration", "evaluation"}:
                errors.append(f"invalid personalization split: {speaker}")
    else:
        raise DatasetError("unknown split protocol")
    return errors


def assign_splits(rows: list[dict], *, protocol: str, seed: int, preserve_official: bool = True) -> list[dict]:
    """Deterministic grouped splitting; small groups stay visibly incomplete."""
    if preserve_official and any(row.get("split") for row in rows):
        if not all(row.get("split") for row in rows):
            raise DatasetError("partial official splits")
        result = [dict(r) for r in rows]
    else:
        result = [dict(r) for r in rows]
        rng = random.Random(seed)
        if protocol == "generalization":
            groups = sorted({r["speaker_id"] for r in result})
            rng.shuffle(groups)
            n = len(groups)
            train_n = max(1, int(n * 0.7))
            valid_n = max(1, int(n * 0.15)) if n >= 3 else 0
            mapping = {speaker: ("train" if i < train_n else "validation" if i < train_n + valid_n else "test") for i, speaker in enumerate(groups)}
            for row in result:
                row["split"] = mapping[row["speaker_id"]]
        elif protocol == "personalization":
            by_speaker = defaultdict(list)
            for row in result:
                by_speaker[row["speaker_id"]].append(row)
            for speaker in sorted(by_speaker):
                samples = by_speaker[speaker]
                sessions = sorted({r.get("session_id") or r["sample_id"] for r in samples})
                rng.shuffle(sessions)
                calibration = set(sessions[:max(0, len(sessions) // 2)])
                for row in samples:
                    row["split"] = "calibration" if (row.get("session_id") or row["sample_id"]) in calibration else "evaluation"
        else:
            raise DatasetError("unknown split protocol")
    problems = leakage_errors(result, protocol=protocol)
    if problems:
        raise DatasetError("; ".join(problems[:5]))
    return result


def normalize_text(text: str, language: str) -> str:
    if language not in {"en", "hi", "hinglish", "en_us", "hi_in"}:
        raise DatasetError("unsupported normalization language")
    text = unicodedata.normalize("NFC", text).casefold()
    # Preserve letters, marks, numbers, apostrophes within words; remove other punctuation.
    chars = []
    for c in text:
        cat = unicodedata.category(c)
        chars.append(c if cat[0] in "LMN" or c == "'" else " ")
    return " ".join("".join(chars).split())


def _counts(ref: list[str], hyp: list[str]) -> dict[str, int]:
    # DP tie preference is substitution, deletion, insertion; totals are reproducible.
    prev = [(0, 0, j) for j in range(len(hyp) + 1)]
    cur = []
    for i in range(1, len(ref) + 1):
        cur = [(0, i, 0)]
        for j in range(1, len(hyp) + 1):
            if ref[i - 1] == hyp[j - 1]:
                cur.append(prev[j - 1])
            else:
                a, b, c = prev[j - 1], prev[j], cur[j - 1]
                options = [(a[0] + 1, a[1], a[2]), (b[0], b[1] + 1, b[2]), (c[0], c[1], c[2] + 1)]
                cur.append(min(options, key=sum))
        prev = cur
    s, d, i = prev[-1]
    return {"substitutions": s, "deletions": d, "insertions": i, "errors": s + d + i}


def score(reference: str, hypothesis: str, language: str) -> dict:
    if len(reference) > 2048 or len(hypothesis) > 2048:
        raise DatasetError("transcript exceeds scoring limit")
    strict_r, strict_h = reference.split(), hypothesis.split()
    norm_r, norm_h = normalize_text(reference, language).split(), normalize_text(hypothesis, language).split()
    def one(r: list[str], h: list[str], char: bool = False) -> dict:
        counts = _counts(r, h)
        return {**counts, "reference_units": len(r), "rate": counts["errors"] / len(r) if r else (0.0 if not h else None)}
    return {"strict_wer": one(strict_r, strict_h), "normalized_wer": one(norm_r, norm_h),
            "strict_cer": one(list(reference), list(hypothesis)),
            "normalized_cer": one(list(" ".join(norm_r)), list(" ".join(norm_h))),
            "strict_exact": reference == hypothesis, "normalized_exact": norm_r == norm_h,
            "normalization_version": NORMALIZATION_VERSION}


def _percentile(values: list[float], p: float) -> float | None:
    if len(values) < 20:
        return None
    values = sorted(values)
    index = (len(values) - 1) * p
    lo = math.floor(index)
    return values[lo] + (values[min(lo + 1, len(values) - 1)] - values[lo]) * (index - lo)


def aggregate(rows: list[dict], *, group_by: str | None = None) -> dict:
    """Micro-averaged error counts with explicit attempted/failed denominators."""
    if group_by:
        return {str(key): aggregate(group) for key, group in sorted(_group(rows, group_by).items(), key=lambda x: str(x[0]))}
    success = [r for r in rows if r.get("status") == "success"]
    timed = [r for r in rows if r.get("status") == "timeout"]
    failures = [r for r in rows if r.get("status") == "failure"]
    skipped = [r for r in rows if r.get("status") == "skipped"]
    measures = {}
    for key in ("strict_wer", "normalized_wer", "strict_cer", "normalized_cer"):
        count = sum(r["metrics"][key]["errors"] for r in success)
        denom = sum(r["metrics"][key]["reference_units"] for r in success)
        measures[key] = {"errors": count, "reference_units": denom,
                         "rate": count / denom if denom else None, "scored_samples": len(success)}
    lat = [r["asr_latency_s"] for r in success if isinstance(r.get("asr_latency_s"), (int, float))]
    rtf = [r["asr_latency_s"] / r["duration_s"] for r in success if r.get("duration_s", 0) > 0 and r.get("asr_latency_s") is not None]
    attempted = len(rows)
    abstained = sum(bool(r.get("abstained")) for r in success)
    empty = sum(not r.get("hypothesis", "").strip() for r in success)
    unsupported = sum(r.get("reason") == "unsupported_language" for r in skipped)
    return {"attempted": len(rows), "successful": len(success), "failed": len(failures),
            "timed_out": len(timed), "skipped": len(skipped),
            "abstained": abstained, "empty_transcript": empty,
            "unsupported_language": unsupported,
            "success_rate": len(success) / attempted if attempted else None,
            "failure_rate": len(failures) / attempted if attempted else None,
            "timeout_rate": len(timed) / attempted if attempted else None,
            "abstention_rate": abstained / len(success) if success else None,
            "empty_transcript_rate": empty / len(success) if success else None,
            "unsupported_language_rate": unsupported / attempted if attempted else None,
            "metrics": measures, "exact_match": {"count": sum(r["metrics"]["strict_exact"] for r in success),
                                                  "denominator": len(success)},
            "asr_latency_s": {"n": len(lat), "p50": _percentile(lat, .50), "p95": _percentile(lat, .95),
                              "p99": _percentile(lat, .99), "mean": statistics.mean(lat) if lat else None},
            "mean_real_time_factor": statistics.mean(rtf) if rtf else None}


def _group(rows: list[dict], key: str) -> dict[str, list[dict]]:
    result = defaultdict(list)
    for row in rows:
        result[row.get(key, "unknown")].append(row)
    return result


@dataclass(frozen=True)
class BenchmarkConfig:
    provider: str
    model_id: str
    model_revision: str
    dataset_id: str
    dataset_version: str
    split: str
    representation: str = "original"
    language_hint: str = "manifest"
    decoding_parameters: str = "{}"
    seed: int = 42
    max_samples: int = 20
    timeout_s: float = 60.0
    device: str = "cpu"
    batch_size: int = 1
    workers: int = 1

    def validate(self) -> None:
        if not all((self.provider, self.model_id, self.model_revision, self.dataset_id, self.dataset_version, self.split)):
            raise DatasetError("complete model/dataset identity required")
        if self.representation not in {"original", "normalized"} or self.batch_size != 1 or self.workers != 1 or self.split not in SPLITS:
            raise DatasetError("Phase 3 runner supports sequential batch_size/workers 1 only")
        if not 1 <= self.max_samples <= 1000 or not 1 <= self.timeout_s <= 300 or self.device not in {"cpu", "cuda", "auto"}:
            raise DatasetError("unsafe benchmark resource configuration")
        json.loads(self.decoding_parameters)


async def run_benchmark(rows: list[dict], data_root: Path, provider: Any,
                        config: BenchmarkConfig, registry: dict[str, dict], *,
                        allow_third_party: bool = False) -> dict:
    """Run only after caller verifies dataset terms and model availability.

    No public per-sample output: the returned rows include transcripts and must
    be written only to authorized private storage. Reject dev fallback output.
    """
    config.validate()
    dataset = registry.get(config.dataset_id)
    if not dataset or dataset["access_status"] != "ACCESSIBLE AND PERMITTED" or not dataset["permitted_uses"]["evaluate"]:
        raise DatasetError("dataset evaluation permission unavailable")
    if "pin exact revision" in dataset["version"].lower():
        raise DatasetError("dataset revision must be pinned before a new benchmark")
    if dataset["version"] != config.dataset_version:
        raise DatasetError("dataset version mismatch")
    if config.provider != getattr(provider, "name", None):
        raise DatasetError("provider identity mismatch")
    if config.provider != "local-whisper" and (not allow_third_party or not dataset["permitted_uses"]["third_party"]):
        raise DatasetError("third-party transmission not explicitly authorized")
    selected = [r for r in rows if r["dataset_id"] == config.dataset_id and r.get("split") == config.split]
    selected = sorted(selected, key=lambda r: r["sample_id"])
    random.Random(config.seed).shuffle(selected)
    selected = selected[:config.max_samples]
    results = []
    run_start = time.perf_counter()
    cpu_start = os.times()
    tracing_before = tracemalloc.is_tracing()
    if not tracing_before:
        tracemalloc.start()
    for row in selected:
        base = {"sample_id": row["sample_id"], "dataset_id": row["dataset_id"],
                "speaker_id": row["speaker_id"], "language": row["language"],
                "duration_s": row["duration_s"], "representation": config.representation,
                "source_audio_sha256": row["audio_sha256"],
                "speech_characteristics": row.get("speech_characteristics", [])}
        if row["language"] not in provider.supported_languages() and "auto" not in provider.supported_languages():
            results.append({**base, "status": "skipped", "reason": "unsupported_language"})
            continue
        try:
            path = _safe_path(data_root, row["audio_path"])
            data = _read_bounded(path)
            if _sha(data) != row["audio_sha256"]:
                raise DatasetError("source changed since validation")
            mime = FORMATS[path.suffix.lower()]
            started = time.perf_counter()
            if config.representation == "normalized":
                data = await asyncio.wait_for(asyncio.to_thread(normalize_to_wav16k, data, mime), timeout=20)
                mime = "audio/wav"
            processing_s = time.perf_counter() - started
            started_asr = time.perf_counter()
            out = await asyncio.wait_for(provider.transcribe(data, mime, row["language"], []), timeout=config.timeout_s)
            asr_s = time.perf_counter() - started_asr
            if out.get("fallback") or out.get("provider") in {"dev-fallback", "mock"}:
                raise DatasetError("provider returned fallback, not inference")
            hyp = out.get("text")
            if not isinstance(hyp, str):
                raise DatasetError("provider returned no text field")
            results.append({**base, "status": "success", "hypothesis": hyp,
                            "reference_transcript": row["reference_transcript"],
                            "metrics": score(row["reference_transcript"], hyp, row["language"]),
                            "processing_latency_s": processing_s, "asr_latency_s": asr_s,
                            "end_to_end_latency_s": processing_s + asr_s,
                            "provider_model": out.get("model_version"), "abstained": bool(out.get("abstained"))})
        except TimeoutError:
            results.append({**base, "status": "timeout", "reason": "timeout"})
        except Exception as exc:
            results.append({**base, "status": "failure", "reason": type(exc).__name__})
    elapsed = time.perf_counter() - run_start
    cpu_end = os.times()
    peak_python_bytes = tracemalloc.get_traced_memory()[1]
    if not tracing_before:
        tracemalloc.stop()
    summary = aggregate(results)
    summary["throughput_samples_per_s"] = len(results) / elapsed if elapsed else None
    summary["successful_throughput_samples_per_s"] = summary["successful"] / elapsed if elapsed else None
    summary["processing_latency_s"] = _latency_summary(results, "processing_latency_s")
    summary["end_to_end_latency_s"] = _latency_summary(results, "end_to_end_latency_s")
    packages = {}
    for name in ("miniaudio", "faster-whisper", "numpy"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    return {"config": config.__dict__, "executed_at": datetime.now(timezone.utc).isoformat(),
            "audio_processing": {"representation": config.representation,
                                 "method": "none" if config.representation == "original" else "normalize_to_wav16k",
                                 "version": "none" if config.representation == "original" else NORMALIZE_VERSION,
                                 "parameters": {} if config.representation == "original" else
                                 {"sample_rate": 16000, "channels": 1, "gain": "unchanged", "denoise": False}},
            "runtime": {"platform": platform.platform(), "python": sys.version.split()[0],
                        "cpu_count": os.cpu_count(), "process_cpu_s":
                        (cpu_end.user + cpu_end.system) - (cpu_start.user + cpu_start.system),
                        "gpu_usage": None, "peak_rss_bytes": None, "peak_python_allocated_bytes": peak_python_bytes,
                        "process_cpu_percent_of_one_core":
                        100 * ((cpu_end.user + cpu_end.system) - (cpu_start.user + cpu_start.system)) / elapsed if elapsed else None,
                        "application_temp_audio_bytes": 0,
                        "packages": packages,
                        "note": "GPU and peak native RSS unavailable without optional instrumentation"},
            "sample_count": len(results), "aggregate": summary,
            "by_language": aggregate(results, group_by="language"),
            "by_speaker": aggregate(results, group_by="speaker_id"),
            "by_speech_characteristic": _characteristic_groups(results),
            "private_rows": results}


def _latency_summary(rows: list[dict], key: str) -> dict:
    vals = [r[key] for r in rows if r.get("status") == "success" and key in r]
    return {"n": len(vals), "mean": statistics.mean(vals) if vals else None,
            "p50": _percentile(vals, .5), "p95": _percentile(vals, .95), "p99": _percentile(vals, .99)}


def _characteristic_groups(rows: list[dict]) -> dict:
    groups = defaultdict(list)
    for row in rows:
        for characteristic in row.get("speech_characteristics", []):
            if isinstance(characteristic, str):
                groups[characteristic].append(row)
    return {name: aggregate(group) for name, group in sorted(groups.items())}


def public_report(run: dict) -> dict:
    """Drop private rows and suppress potentially identifying tiny aggregates."""
    report = {k: v for k, v in run.items() if k not in {"private_rows", "by_speaker", "by_speech_characteristic"}}
    report["config"] = {**report["config"], "model_id": Path(report["config"]["model_id"]).name}
    report["by_language"] = {k: v for k, v in report["by_language"].items() if v["attempted"] >= 5}
    if report["aggregate"]["attempted"] < 5:
        report["aggregate"] = {"attempted": report["aggregate"]["attempted"],
                               "suppressed": "fewer than five attempted samples"}
    return report


def compare_paired(original: dict, normalized: dict) -> dict:
    """Compare identical private samples; never infer intelligibility from a proxy."""
    a, b = original["config"], normalized["config"]
    fixed = ("provider", "model_id", "model_revision", "dataset_id", "dataset_version", "split",
             "language_hint", "decoding_parameters", "seed", "max_samples", "timeout_s", "device")
    if any(a[k] != b[k] for k in fixed) or a["representation"] != "original" or b["representation"] != "normalized":
        raise DatasetError("paired runs differ beyond audio representation")
    left = {r["sample_id"]: r for r in original["private_rows"]}
    right = {r["sample_id"]: r for r in normalized["private_rows"]}
    if set(left) != set(right):
        raise DatasetError("paired runs used different sample sets")
    if any(left[k].get("source_audio_sha256") != right[k].get("source_audio_sha256") or
           left[k].get("reference_transcript") != right[k].get("reference_transcript")
           for k in left if left[k]["status"] == right[k]["status"] == "success"):
        raise DatasetError("paired runs used different source audio or reference")
    pairs = [(left[k], right[k]) for k in sorted(left)
             if left[k]["status"] == right[k]["status"] == "success"]
    def total(rows: list[dict], metric: str) -> dict:
        errors = sum(r["metrics"][metric]["errors"] for r in rows)
        words = sum(r["metrics"][metric]["reference_units"] for r in rows)
        return {"errors": errors, "reference_units": words, "rate": errors / words if words else None}
    return {"attempted_pairs": len(left), "scored_pairs": len(pairs),
            "excluded_failure_or_skip_pairs": len(left) - len(pairs),
            "original_wer": total([p[0] for p in pairs], "normalized_wer"),
            "processed_wer": total([p[1] for p in pairs], "normalized_wer"),
            "original_cer": total([p[0] for p in pairs], "normalized_cer"),
            "processed_cer": total([p[1] for p in pairs], "normalized_cer"),
            "samples_with_additional_deletions": sum(p[1]["metrics"]["normalized_wer"]["deletions"] >
                                                     p[0]["metrics"]["normalized_wer"]["deletions"] for p in pairs),
            "mean_processing_latency_delta_s": statistics.mean(
                p[1]["processing_latency_s"] - p[0]["processing_latency_s"] for p in pairs) if pairs else None}
