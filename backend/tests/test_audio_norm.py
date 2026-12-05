"""Audio normalization regression tests (offline, no network).

Meta ASR requires mono s16le at 16/24 kHz with audioEncoding WAV (verified
live); uploads are normalized to that shape server-side.
"""
import io
import wave

import pytest

from app.services.audio_service import normalize_to_wav16k, resample_linear, probe_audio


def _wav_bytes(rate=44100, channels=2, secs=0.5, freq=440.0):
    import array
    import math

    n = int(rate * secs)
    frames = array.array("h")
    for i in range(n):
        s = int(10000 * math.sin(2 * 3.14159 * freq * i / rate))
        frames.extend([s] * channels)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames.tobytes())
    return buf.getvalue()


def _props(data: bytes):
    with wave.open(io.BytesIO(data), "rb") as w:
        return w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()


def test_compliant_wav_passes_through_untouched():
    raw = _wav_bytes(rate=16000, channels=1)
    assert normalize_to_wav16k(raw, "audio/wav") == raw


def test_non_audio_wav_chunk_is_not_forwarded_to_asr_representation():
    raw = bytearray(_wav_bytes(rate=16000, channels=1))
    extra = b"LIST\x04\x00\x00\x00TAG!"
    raw.extend(extra)
    import struct
    struct.pack_into("<I", raw, 4, len(raw) - 8)
    out = normalize_to_wav16k(bytes(raw), "audio/wav")
    assert len(out) == len(raw) - len(extra)
    assert b"TAG!" not in out


def test_four_byte_riff_undercount_is_repaired_for_decoding():
    import struct
    raw = bytearray(_wav_bytes(rate=48000, channels=1, secs=0.2))
    struct.pack_into("<I", raw, 4, len(raw) - 12)
    assert probe_audio(bytes(raw), "audio/wav")["container_warning"]
    out = normalize_to_wav16k(bytes(raw), "audio/wav")
    assert _props(out)[:3] == (1, 2, 16000)
    assert abs(_props(out)[3] - 3200) < 5


def test_441k_stereo_becomes_16k_mono():
    out = normalize_to_wav16k(_wav_bytes(rate=44100, channels=2), "audio/wav")
    ch, sw, rate, n = _props(out)
    assert (ch, sw, rate) == (1, 2, 16000)
    assert abs(n - 8000) < 5  # 0.5 s at 16 kHz


def test_garbage_raises():
    with pytest.raises(Exception):
        normalize_to_wav16k(b"not audio at all", "audio/wav")


def test_resample_identity_and_length():
    import array

    pcm = array.array("h", [0, 1000, -1000, 500]).tobytes()
    assert resample_linear(pcm, 16000, 16000) == pcm
    assert len(resample_linear(pcm, 8000, 16000)) == 2 * len(pcm)


def test_24k_is_actually_resampled_to_16k():
    out = normalize_to_wav16k(_wav_bytes(rate=24000, channels=1), "audio/wav")
    assert _props(out)[:3] == (1, 2, 16000)
    assert abs(_props(out)[3] - 8000) < 5


def test_signature_mismatch_and_truncated_pcm_rejected():
    good = _wav_bytes(rate=16000, channels=1)
    with pytest.raises(ValueError, match="match declared"):
        normalize_to_wav16k(good, "audio/mpeg")
    with pytest.raises(ValueError, match="truncated"):
        normalize_to_wav16k(good[:-100], "audio/wav")
    with pytest.raises(ValueError):
        normalize_to_wav16k(b"\x1aE\xdf\xa3" + b"0" * 40, "audio/webm")


def test_out_of_phase_stereo_preserves_signal():
    import array
    samples = array.array("h")
    for i in range(16000):
        value = 500 if i % 2 else -500
        samples.extend((value, -value))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(samples.tobytes())
    out = normalize_to_wav16k(buf.getvalue(), "audio/wav")
    with wave.open(io.BytesIO(out), "rb") as w:
        assert max(abs(x) for x in array.array("h", w.readframes(w.getnframes()))) == 500


def test_probe_reports_source_characteristics():
    info = probe_audio(_wav_bytes(rate=44100, channels=2), "audio/wav")
    assert info["source_sample_rate"] == 44100
    assert info["source_channels"] == 2
    with pytest.raises(ValueError, match="unsupported sample rate"):
        probe_audio(_wav_bytes(rate=192000, channels=1, secs=0.1), "audio/wav")
