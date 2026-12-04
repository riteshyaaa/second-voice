"""Audio validation + private storage with retention metadata."""
import os
import time
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import wave

from fastapi import HTTPException

from ..core.config import settings

ALLOWED_MIME = {"audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp3", "audio/webm", "audio/ogg", "audio/mp4", "audio/aac"}
MAX_BYTES = 15 * 1024 * 1024
MAX_DURATION_S = 60
MAX_DECODE_S = 15


def storage_dir() -> str:
    d = settings.STORAGE_DIR
    os.makedirs(d, exist_ok=True)
    return d


def validate_audio(filename: str, mime: str, size: int) -> None:
    if size > MAX_BYTES:
        raise HTTPException(status_code=413, detail=f"Audio too large ({size} bytes). Max 15 MB.")
    mt = (mime or "").split(";")[0].strip().lower()
    if mt and mt not in ALLOWED_MIME and not mt.startswith("audio/"):
        raise HTTPException(status_code=415, detail=f"Unsupported audio type: {mime}")


def save_audio(user_id: int, session_id: int, data: bytes, mime: str) -> tuple[str, float]:
    validate_audio("", mime, len(data))
    ext = {"audio/wav": ".wav", "audio/x-wav": ".wav", "audio/mpeg": ".mp3", "audio/mp3": ".mp3", "audio/webm": ".webm", "audio/ogg": ".ogg"}.get(
        mime.split(";")[0].strip().lower(), ".bin"
    )
    path = os.path.join(storage_dir(), f"u{user_id}_s{session_id}_{uuid4().hex}{ext}")
    with open(path, "xb") as f:
        f.write(data)
    duration = _probe_duration(path, mime)
    return path, duration


def _probe_duration(path: str, mime: str) -> float:
    try:
        if path.endswith(".wav"):
            with wave.open(path, "rb") as w:
                return w.getnframes() / max(w.getframerate(), 1)
    except Exception:
        pass
    return 0.0


def load_audio(path: str, retention_days: int, created_at: datetime | None = None) -> bytes:
    if not os.path.exists(path):
        raise HTTPException(status_code=410, detail="Audio expired or deleted per retention policy.")
    if created_at is not None:
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > created_at + timedelta(days=retention_days):
            raise HTTPException(status_code=410, detail="Audio expired per retention policy.")
    age_days = (time.time() - os.path.getmtime(path)) / 86400
    if age_days > retention_days:
        raise HTTPException(status_code=410, detail="Audio expired per retention policy.")
    with open(path, "rb") as f:
        return f.read()


def delete_audio(path: str) -> None:
    revoke_audio(path)


def revoke_audio(path: str) -> None:
    """Remove a retained recording; propagate failures so revocation cannot look successful."""
    if path:
        try:
            os.unlink(path)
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


def purge_expired_audio(db, now: datetime | None = None) -> int:
    """Remove only consented recordings past their retention window.

    Historical false-consent files are deliberately excluded pending an
    owner-authorized remediation decision. The associated transcripts stay.
    """
    from .. import models

    now = now or datetime.now(timezone.utc)
    expired = 0
    assets = db.query(models.AudioAsset).join(models.CommSession).filter(
        models.AudioAsset.consent_stored.is_(True)).all()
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
        db.commit()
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

    existing = db.query(models.AudioDerivative).filter(
        models.AudioDerivative.parent_asset_id == asset.id,
        models.AudioDerivative.operation == "normalize_to_wav16k",
        models.AudioDerivative.model_version == NORMALIZE_VERSION).first()
    if existing is not None:
        return existing
    with open(asset.file_path, "rb") as f:
        original = f.read()
    before = len(original)
    wav = normalize_to_wav16k(original, asset.mime or "audio/wav")
    base, _ = os.path.splitext(asset.file_path)
    path = f"{base}_normalized_16k_{uuid4().hex}.wav"
    try:
        with open(path, "xb") as f:
            f.write(wav)
        qa = quality if quality is not None else audio_intelligence.analyze_wav16k(wav)
        import wave as _wave

        with _wave.open(path, "rb") as w:
            duration = w.getnframes() / max(w.getframerate(), 1)
        row = models.AudioDerivative(
            parent_asset_id=asset.id, kind="normalized", operation="normalize_to_wav16k",
            model_version=NORMALIZE_VERSION, config={"source_bytes": before, "output": "mono s16le 16kHz WAV"},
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
    mono = array.array("h", (int((a[i] + a[i + 1]) / 2) for i in range(0, len(a) - 1, 2)))
    return mono.tobytes()


def _float_to_s16(pcm: bytes, channels: int) -> bytes:
    """Convert float32 mono/stereo frames to int16 mono."""
    import array

    n = len(pcm) // (4 * channels)
    a = array.array("f", pcm[:n * 4 * channels])
    if channels == 1:
        vals = a
    else:
        vals = array.array("f", (sum(a[i * channels:(i + 1) * channels]) / channels for i in range(n)))
    out = array.array("h", (max(-32768, min(32767, int(round(v * 32767)))) for v in vals))
    return out.tobytes()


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


def normalize_to_wav16k(data: bytes, mime: str) -> bytes:
    """Decode any supported container → mono s16le WAV at 16 kHz.

    Meta's ASR endpoint (verified live) requires mono s16le at 16/24 kHz
    with audioEncoding WAV, so every upload is normalized to that shape
    before sending. Original file stays stored untouched for replay.
    """
    import io
    import wave
    import time as _time

    def decode_bounded() -> bytes:
        import miniaudio

        stream = miniaudio.stream_memory(data, output_format=miniaudio.SampleFormat.SIGNED16,
                                         nchannels=1, sample_rate=16000, frames_to_read=4096)
        chunks = []
        total = 0
        started = _time.monotonic()
        try:
            for chunk in stream:
                total += len(chunk)
                if total > MAX_DURATION_S * 16000:
                    raise ValueError("audio exceeds 60-second processing limit")
                if _time.monotonic() - started > MAX_DECODE_S:
                    raise ValueError("audio decoding exceeded 15-second limit")
                chunks.append(chunk.tobytes())
        finally:
            stream.close()
        return b"".join(chunks)

    mt = (mime or "").split(";")[0].strip().lower()
    if mt in ("audio/wav", "audio/x-wav", "audio/vnd.wave"):
        try:
            w = wave.open(io.BytesIO(data), "rb")
        except wave.Error:
            w = None
        if w is None:
            # Non-PCM WAV (e.g. IEEE float) falls through to the decoder below.
            pcm = decode_bounded()
            rate = 16000
        else:
            with w:
                n, rate, ch, sw = w.getnframes(), w.getframerate(), w.getnchannels(), w.getsampwidth()
                if rate <= 0 or n / rate > MAX_DURATION_S:
                    raise ValueError("audio exceeds 60-second processing limit")
                if ch == 1 and sw == 2 and rate in (16000, 24000):
                    return data  # already compliant; don't touch a sample
                raw = w.readframes(n)
                if sw == 4:
                    pcm = _float_to_s16(raw, ch)
                elif sw == 2:
                    pcm = _mono16(raw, ch)
                else:
                    raise ValueError(f"unsupported WAV sample width: {sw * 8}-bit")
    else:
        pcm = decode_bounded()
        rate = 16000
    pcm = resample_linear(pcm, rate, 16000)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(pcm)
    return buf.getvalue()
