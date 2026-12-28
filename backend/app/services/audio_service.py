"""Audio validation + private storage with retention metadata."""
from ..core import telemetry
import os
import hashlib
import time
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import wave
import struct
from typing import Literal, TypedDict

from fastapi import HTTPException

from ..core.config import settings

FORMAT_MIMES = {
    "wav": {"audio/wav", "audio/x-wav", "audio/vnd.wave"},
    "mp3": {"audio/mpeg", "audio/mp3"},
    "ogg": {"audio/ogg"},
    "flac": {"audio/flac", "audio/x-flac"},
}
ALLOWED_MIME = set().union(*FORMAT_MIMES.values())
MAX_BYTES = 15 * 1024 * 1024
MAX_DURATION_S = 60
MAX_DECODE_S = 15
NORMALIZE_TIMEOUT_S = 20
MAX_DECODED_BYTES = MAX_DURATION_S * 16000 * 2


class AudioSourceInfo(TypedDict):
    container: Literal["wav", "mp3", "ogg", "flac"]
    codec: str
    source_sample_rate: int
    source_channels: int
    source_duration_s_estimate: float
    container_warning: str | None


def audio_format(data: bytes, mime: str) -> str:
    """Check the container signature and claimed type before decoding."""
    mt = (mime or "").split(";")[0].strip().lower()
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        kind = "wav"
    elif data.startswith(b"OggS"):
        kind = "ogg"
    elif data.startswith(b"fLaC"):
        kind = "flac"
    elif data.startswith(b"ID3") or (len(data) >= 2 and data[0] == 0xff and data[1] & 0xe0 == 0xe0):
        kind = "mp3"
    else:
        raise ValueError("unsupported audio container")
    if mt and mt not in FORMAT_MIMES[kind]:
        raise ValueError("audio container does not match declared type")
    return kind


def _check_wav_container(data: bytes) -> bool:
    """Reject missing chunks; tolerate a four-byte RIFF undercount only.

    Some otherwise complete Lingua Libre WAVs understate RIFF size by four
    bytes. The returned flag requests an in-memory header repair for decoding.
    """
    if len(data) < 44 or struct.unpack_from("<I", data, 4)[0] + 8 > len(data):
        raise ValueError("truncated WAV container")
    end = struct.unpack_from("<I", data, 4)[0] + 8
    allowed_end = end + 4 if len(data) - end == 4 else end
    pos = 12
    found_format = found_audio = False
    repair_header = False
    while pos + 8 <= end:
        chunk_size = struct.unpack_from("<I", data, pos + 4)[0]
        next_pos = pos + 8 + chunk_size + (chunk_size & 1)
        if next_pos > allowed_end or pos + 8 + chunk_size > len(data):
            raise ValueError("truncated WAV chunk")
        repair_header |= next_pos > end
        found_format |= data[pos:pos + 4] == b"fmt "
        found_audio |= data[pos:pos + 4] == b"data" and chunk_size > 0
        pos = next_pos
    if not (found_format and found_audio):
        raise ValueError("WAV format or audio data missing")
    return repair_header


def probe_audio(data: bytes, mime: str) -> AudioSourceInfo:
    """Read container metadata without trusting extension or MIME as evidence."""
    import miniaudio

    kind = audio_format(data, mime)
    repair_header = _check_wav_container(data) if kind == "wav" else False
    readers = {"wav": miniaudio.wav_get_info, "mp3": miniaudio.mp3_get_info,
               "ogg": miniaudio.vorbis_get_info, "flac": miniaudio.flac_get_info}
    try:
        info = readers[kind](data)
    except Exception as exc:
        raise ValueError("unsupported or malformed audio codec") from exc
    if not (8000 <= info.sample_rate <= 96000 and info.nchannels in (1, 2)):
        raise ValueError("unsupported sample rate or channel count")
    if info.duration <= 0:
        raise ValueError("empty audio")
    if info.duration > MAX_DURATION_S:
        raise ValueError("audio exceeds 60-second processing limit")
    codec = "vorbis" if kind == "ogg" else f"wav_{info.sample_format.name.lower()}" if kind == "wav" else kind
    return {"container": kind, "codec": codec,
            "source_sample_rate": info.sample_rate, "source_channels": info.nchannels,
            "source_duration_s_estimate": round(info.duration, 3),
            "container_warning": "RIFF length understated by four bytes; repaired for decoding" if repair_header else None}


def storage_dir() -> str:
    d = settings.STORAGE_DIR
    from pathlib import Path
    root = Path(d).absolute()
    if any(entry.is_symlink() for entry in (root, *root.parents)):
        raise HTTPException(503, "Unsafe storage root")
    os.makedirs(d, mode=0o700, exist_ok=True)
    return d


def validate_audio(filename: str, mime: str, size: int) -> None:
    if size > MAX_BYTES:
        raise HTTPException(status_code=413, detail=f"Audio too large ({size} bytes). Max 15 MB.")
    mt = (mime or "").split(";")[0].strip().lower()
    if mt and mt not in ALLOWED_MIME:
        raise HTTPException(status_code=415, detail="Unsupported audio type.")


def _object_id(data: bytes) -> str:
    nonce = uuid4().hex
    return nonce + "_sv13_" + hashlib.sha256(nonce.encode()+data).hexdigest()


def _verify_object(path: str, data: bytes):
    # Older flat object names have no digest. Never invent one during a read.
    stem = os.path.splitext(os.path.basename(path))[0]
    if "_sv13_" in stem:
        prefix, checksum = stem.rsplit("_sv13_", 1)
        nonce = prefix.rsplit("_", 1)[-1]
        if hashlib.sha256(nonce.encode()+data).hexdigest() != checksum:
            raise HTTPException(409, "Recording integrity check failed.")


def save_audio(user_id: int, session_id: int, data: bytes, mime: str) -> tuple[str, float]:
    validate_audio("", mime, len(data))
    kind = audio_format(data, mime)
    ext = "." + kind
    path = os.path.join(storage_dir(), f"u{user_id}_s{session_id}_{_object_id(data)}{ext}")
    try:
        with open(path, "xb") as f:
            f.write(data)
        duration = _probe_duration(path, mime)
        return path, duration
    except BaseException:
        revoke_audio(path)
        raise


def _probe_duration(path: str, mime: str) -> float:
    try:
        if path.endswith(".wav"):
            with wave.open(path, "rb") as w:
                return w.getnframes() / max(w.getframerate(), 1)
    except Exception:
        pass
    return 0.0


def private_path(path: str) -> str:
    """Only regular, flat storage entries. The storage root is operator-owned."""
    from pathlib import Path
    candidate = Path(path).absolute()
    if (candidate.parent != Path(storage_dir()).absolute() or candidate.is_symlink()
            or (candidate.exists() and (not candidate.is_file() or candidate.stat().st_nlink != 1))):
        raise HTTPException(409, "Invalid private storage reference")
    return path


def assert_retained(path: str, retention_days: int, created_at: datetime | None = None) -> None:
    """Check availability without reading private audio during text review."""
    if not path or not os.path.exists(private_path(path)):
        raise HTTPException(status_code=410, detail="Audio expired or deleted per retention policy.")
    if created_at is not None:
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > created_at + timedelta(days=retention_days):
            raise HTTPException(status_code=410, detail="Audio expired per retention policy.")
    age_days = (time.time() - os.path.getmtime(path)) / 86400
    if age_days > retention_days:
        raise HTTPException(status_code=410, detail="Audio expired per retention policy.")


def load_audio(path: str, retention_days: int, created_at: datetime | None = None) -> bytes:
    assert_retained(path, retention_days, created_at)
    with open(path, "rb") as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Stored audio exceeds size limit")
    _verify_object(path, data)
    return data


def delete_audio(path: str) -> None:
    revoke_audio(path)


def revoke_audio(path: str) -> None:
    """Remove a retained recording; propagate failures so revocation cannot look successful."""
    if path:
        try:
            os.unlink(private_path(path))
        except FileNotFoundError:
            pass


def assert_storage_consent_integrity(db) -> None:
    """Refuse to serve a restored database with retained audio lacking consent.

    This checks references only and never opens or deletes a recording. A
    historical database backup may contain old paths even after active-storage
    remediation; startup must make such a restore visible to the operator.
    """
    from .. import models

    bad_asset = db.query(models.AudioAsset.id).filter(
        models.AudioAsset.consent_stored.is_(False),
        models.AudioAsset.file_path.is_not(None),
        models.AudioAsset.file_path != "",
    ).first()
    bad_derivative = db.query(models.AudioDerivative.id).join(models.AudioAsset).filter(
        models.AudioAsset.consent_stored.is_(False),
        models.AudioDerivative.file_path.is_not(None),
        models.AudioDerivative.file_path != "",
    ).first()
    if bad_asset or bad_derivative:
        raise RuntimeError(
            "Audio consent integrity check failed: non-consented storage references exist; "
            "quarantine the database and run the reviewed remediation procedure"
        )


def purge_expired_audio(db, now: datetime | None = None, user_id: int | None = None) -> int:
    """Remove only consented recordings past their retention window.

    Historical false-consent files are deliberately excluded pending an
    owner-authorized remediation decision. The associated transcripts stay.
    """
    from .. import models

    now = now or datetime.now(timezone.utc)
    expired = 0
    query = db.query(models.AudioAsset).join(models.CommSession).filter(
        models.AudioAsset.consent_stored.is_(True))
    if user_id is not None:
        query = query.filter(models.CommSession.user_id == user_id)
    assets = query.all()
    for asset in assets:
        created = asset.created_at
        if created is None:
            continue
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        prefs = db.query(models.UserPreference).filter(
            models.UserPreference.user_id == asset.session.user_id).first()
        days = prefs.audio_retention_days if prefs else settings.AUDIO_RETENTION_DAYS
        days = max(1, min(int(days), 365))
        if now <= created + timedelta(days=days):
            continue
        for derivative in asset.derivatives:
            revoke_audio(derivative.file_path)
            derivative.file_path = ""
            derivative.status = "expired"
        revoke_audio(asset.file_path)
        asset.file_path = ""
        asset.consent_stored = False
        revoke_calibration(db, asset.id)
        db.commit()
        from .adaptation import cleanup_revoked
        cleanup_revoked(db, asset.session.user_id)
        expired += 1
    return expired


NORMALIZE_VERSION = "normalize_to_wav16k-1"


def derive_normalized(db, asset, quality: dict | None = None):
    """CLARIS P1: build (or reuse) the normalized derivative of an original.

    Reads the ORIGINAL file, never modifies it; writes a sibling file and a
    lineage row (parent, operation, version). Idempotent per
    (parent, operation, version): reruns return the existing row.
    """
    from .. import models
    from . import audio_intelligence

    if not asset.consent_stored or not asset.file_path:
        raise ValueError("stored original with consent required")

    existing = db.query(models.AudioDerivative).filter(
        models.AudioDerivative.parent_asset_id == asset.id,
        models.AudioDerivative.operation == "normalize_to_wav16k",
        models.AudioDerivative.model_version == NORMALIZE_VERSION).first()
    if existing is not None and existing.status == "ready" and existing.file_path and os.path.isfile(existing.file_path):
        return existing
    with open(private_path(asset.file_path), "rb") as f:
        original = f.read(MAX_BYTES+1)
    if len(original) > MAX_BYTES:
        raise ValueError("Oversized recording")
    _verify_object(asset.file_path, original)
    before = len(original)
    wav = normalize_to_wav16k(original, asset.mime or "audio/wav")
    path = os.path.join(storage_dir(), f"a{asset.id}_normalized_16k_{_object_id(wav)}.wav")
    try:
        with open(path, "xb") as f:
            f.write(wav)
        qa = quality if quality is not None else audio_intelligence.analyze_wav16k(wav)
        qa["source_comparison"] = {
            "original_duration_s": asset.duration_s,
            "derived_duration_s": qa["duration_s"],
            "duration_delta_s": round(qa["duration_s"] - asset.duration_s, 3),
            "source_measurement_basis": "normalized view at original upload",
            "source_clipping_fraction": (asset.quality or {}).get("clipping_fraction"),
            "derived_clipping_fraction": qa.get("clipping_fraction"),
            "source_rms": (asset.quality or {}).get("rms"),
            "derived_rms": qa.get("rms"),
            "intelligibility_improvement": "unmeasured",
        }
        import wave as _wave

        with _wave.open(path, "rb") as w:
            duration = w.getnframes() / max(w.getframerate(), 1)
        row = models.AudioDerivative(
            parent_asset_id=asset.id, kind="normalized", operation="normalize_to_wav16k",
            model_version=NORMALIZE_VERSION, config={"source_bytes": before, "output": "mono s16le 16kHz WAV",
                "method": "channel_average_and_linear_resample", "warnings": ["Downmix and resampling can alter acoustic detail; original retained."]},
            file_path=path, mime="audio/wav", duration_s=duration, quality=qa, status="ready")
        db.add(row)
        db.commit()
        db.refresh(row)
        return row
    except BaseException:
        db.rollback()
        revoke_audio(path)
        raise


def _mono16(pcm: bytes, channels: int) -> bytes:
    if channels == 1:
        return pcm
    import array

    a = array.array("h", pcm)
    left_energy = sum(a[i] * a[i] for i in range(0, len(a), 2))
    right_energy = sum(a[i] * a[i] for i in range(1, len(a), 2))
    mixed_energy = sum(((a[i] + a[i + 1]) / 2) ** 2 for i in range(0, len(a) - 1, 2))
    # Out-of-phase stereo can cancel quiet speech. Keep the stronger channel
    # for the ASR representation when averaging destroys most energy.
    if mixed_energy < max(left_energy, right_energy) * 0.25:
        mono = array.array("h", a[0::2] if left_energy >= right_energy else a[1::2])
    else:
        mono = array.array("h", (int((a[i] + a[i + 1]) / 2) for i in range(0, len(a) - 1, 2)))
    return mono.tobytes()


def resample_linear(pcm: bytes, src_rate: int, dst_rate: int = 16000) -> bytes:
    """Dependency-free linear-interpolation resampler (int16 mono)."""
    import array

    if src_rate == dst_rate:
        return pcm
    a = array.array("h", pcm)
    n_in = len(a)
    n_out = int(round(n_in * dst_rate / src_rate))
    out = array.array("h", [0]) * n_out
    for i in range(n_out):
        pos = i * (n_in - 1) / max(n_out - 1, 1)
        j = int(pos)
        frac = pos - j
        s0, s1 = a[j], a[min(j + 1, n_in - 1)]
        out[i] = int(s0 + (s1 - s0) * frac)
    return out.tobytes()


@telemetry.timed("audio")
async def normalize_async(data: bytes, mime: str) -> bytes:
    """Run bounded normalization without blocking the API event loop."""
    import asyncio

    return await asyncio.wait_for(asyncio.to_thread(normalize_to_wav16k, data, mime),
                                  timeout=NORMALIZE_TIMEOUT_S)


def normalize_to_wav16k(data: bytes, mime: str) -> bytes:
    """Decode any supported container → mono s16le WAV at 16 kHz.

    Meta's ASR endpoint (verified live) requires mono s16le at 16/24 kHz
    with audioEncoding WAV, so every upload is normalized to that shape
    before sending. Original file stays stored untouched for replay.
    """
    import io
    import wave
    import time as _time

    if len(data) > MAX_BYTES:
        raise ValueError("audio exceeds byte processing limit")
    source_info = probe_audio(data, mime)
    kind = source_info["container"]
    decode_data = data
    if source_info["container_warning"]:
        repaired = bytearray(data)
        struct.pack_into("<I", repaired, 4, len(data) - 8)
        decode_data = bytes(repaired)

    def decode_bounded() -> bytes:
        import miniaudio

        stream = miniaudio.stream_memory(decode_data, output_format=miniaudio.SampleFormat.SIGNED16,
                                         nchannels=1, sample_rate=16000, frames_to_read=4096)
        chunks = []
        total = 0
        started = _time.monotonic()
        try:
            for chunk in stream:
                total += len(chunk)
                if total * 2 > MAX_DECODED_BYTES:
                    raise ValueError("audio exceeds 60-second processing limit")
                if _time.monotonic() - started > MAX_DECODE_S:
                    raise ValueError("audio decoding exceeded 15-second limit")
                chunks.append(chunk.tobytes())
        finally:
            stream.close()
        return b"".join(chunks)

    if kind == "wav":
        try:
            w = wave.open(io.BytesIO(decode_data), "rb")
        except wave.Error:
            w = None
        if w is None:
            # Non-PCM WAV (e.g. IEEE float) falls through to the decoder below.
            pcm = decode_bounded()
            rate = 16000
        else:
            with w:
                n, rate, ch, sw = w.getnframes(), w.getframerate(), w.getnchannels(), w.getsampwidth()
                if rate < 8000 or rate > 96000 or ch not in (1, 2) or n == 0:
                    raise ValueError("unsupported WAV recording characteristics")
                if n / rate > MAX_DURATION_S:
                    raise ValueError("audio exceeds 60-second processing limit")
                canonical_pcm = (ch == 1 and sw == 2 and rate == 16000
                                 and len(data) == 44 + n * 2 and not source_info["container_warning"]
                                 and data[12:16] == b"fmt " and data[36:40] == b"data"
                                 and struct.unpack_from("<I", data, 16)[0] == 16)
                if canonical_pcm:
                    return data  # already compliant; don't touch a sample
                raw = w.readframes(n)
                if len(raw) != n * ch * sw:
                    raise ValueError("truncated WAV audio data")
                if sw == 4:
                    pcm = decode_bounded()
                    rate = 16000
                elif sw == 2:
                    pcm = _mono16(raw, ch)
                else:
                    pcm = decode_bounded()
                    rate = 16000
    else:
        pcm = decode_bounded()
        rate = 16000
    if not pcm:
        raise ValueError("empty decoded audio")
    pcm = resample_linear(pcm, rate, 16000)
    if len(pcm) > MAX_DECODED_BYTES:
        raise ValueError("audio exceeds 60-second processing limit")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(pcm)
    return buf.getvalue()


def revoke_calibration(db, audio_id: int):
    """Storage withdrawal/expiry also removes reference text and training permission."""
    from .. import models
    user_ids = [row[0] for row in db.query(models.CalibrationClip.user_id).filter_by(audio_id=audio_id).distinct()]
    if user_ids:
        from .adaptation import _now
        db.query(models.AdaptationJob).filter(models.AdaptationJob.user_id.in_(user_ids),
            models.AdaptationJob.status.in_(["queued", "running"])).update(
            {"status": "revoked", "error_code": "SOURCE_RECORDING_REVOKED", "completed_at": _now()},
            synchronize_session=False)
        db.query(models.AdaptationDataset).filter(models.AdaptationDataset.user_id.in_(user_ids)).update(
            {"status": "revoked"}, synchronize_session=False)
        db.query(models.AdaptationModel).filter(models.AdaptationModel.user_id.in_(user_ids)).update(
            {"status": "revoked"}, synchronize_session=False)
    db.query(models.CalibrationClip).filter_by(audio_id=audio_id).update({
        "consent_granted": False, "training_consent": False, "status": "released",
        "reference_text": "", "prompt_text": "", "checksum": "",
        "reference_confirmed_at": None, "consent_updated_at": datetime.now(timezone.utc),
    }, synchronize_session="fetch")
