"""Nonclinical quality and activity estimates on normalized PCM.

The original recording is never touched, filtered or blocked. Advice is
optional. The heuristics are tested on synthetic signals, not target speakers
or live ASR behavior; a provider failure is not an audio diagnosis.
"""
import array
import io
import math
import wave
from typing import Literal, NotRequired, TypedDict


class SpeechActivity(TypedDict):
    regions_s: list[list[float]]
    uncertain: bool
    source_duration_s: float
    audio_discarded: Literal[False]
    method: str
    parameters: NotRequired[dict[str, float]]


class AudioQuality(TypedDict, total=False):
    analyzed: bool
    quality: Literal["good", "usable", "poor", "unknown"]
    issues: list[str]
    advice: list[str]
    rerecord_suggested: bool
    duration_s: float
    sample_rate: int
    peak: int
    rms: int
    dc_offset: float
    snr_db: float | None
    silence_fraction: float
    clipping_fraction: float
    background_floor_rms_estimate: float
    speech_activity_fraction_estimate: float
    discontinuity_count_estimate: int
    measurement_basis: str
    activity_threshold_rms: float
    longest_silence_s: float
    longest_speech_s: float
    source_format: str
    representation: str
    speech_activity: SpeechActivity
    source_characteristics: dict
    source_comparison: dict

FRAME_MS = 20          # analysis frame length
SILENCE_RMS = 400      # upper cap on the relative activity floor
CLIP_LEVEL = 32000     # |sample| at/above this counts as clipped
MIN_DURATION_S = 0.3   # shorter than this is "too_short"
MOSTLY_SILENCE = 0.85  # silence fraction above this is "mostly_silence"
QUIET_RMS = 900        # overall RMS below this is "too_quiet" (~-29 dBFS)
CLIP_FRACTION = 0.01   # clipped-sample fraction above this is "clipping"

LIMITS = (
    "Heuristic v1, calibrated on synthesized fixtures only. SNR is a "
    "quiet-frame-floor estimate, not a true noise measurement; thresholds "
    "may label quiet atypical speech as 'too_quiet'. Verdicts advise, "
    "never block: transcription always proceeds."
)


def _read_mono16(wav: bytes) -> tuple[array.array, int]:
    with wave.open(io.BytesIO(wav), "rb") as w:
        n, rate, ch, sw = w.getnframes(), w.getframerate(), w.getnchannels(), w.getsampwidth()
        if sw != 2:
            raise ValueError(f"expected 16-bit PCM, got {sw * 8}-bit")
        if n == 0:
            raise ValueError("empty audio (no frames)")
        pcm = array.array("h", w.readframes(n))
    if ch > 1:  # downmix; analysis input is already mono in practice
        mono = array.array("h", (int((pcm[i] + pcm[i + 1]) / 2) for i in range(0, len(pcm) - 1, 2)))
        return mono, rate
    return pcm, rate


def _frame_rms(frames: list[array.array]) -> list[float]:
    out = []
    for fr in frames:
        if not fr:
            out.append(0.0)
            continue
        out.append(math.sqrt(sum(s * s for s in fr) / len(fr)))
    return out


def analyze_wav16k(wav: bytes) -> AudioQuality:
    """Assess one normalized WAV. Raises ValueError on undecodable input."""
    samples, rate = _read_mono16(wav)
    total = len(samples)
    duration_s = total / max(rate, 1)
    peak = max((abs(s) for s in samples), default=0)
    mean = sum(samples) / total
    rms = math.sqrt(sum(s * s for s in samples) / total)

    frame_len = max(int(rate * FRAME_MS / 1000), 1)
    frames = [samples[i:i + frame_len] for i in range(0, total, frame_len)]
    fr = _frame_rms(frames)
    # Relative floor protects quiet, variable-intensity speech from being
    # classified as silence solely because it is below a fixed loudness.
    activity_floor = min(SILENCE_RMS, max(20.0, max(fr, default=0.0) * 0.08))
    silent = [v < activity_floor for v in fr]
    silence_fraction = sum(silent) / max(len(silent), 1)

    # Longest silence / speech runs (a short pause must NOT read as done).
    longest_sil, longest_sp, cur_sil, cur_sp = 0.0, 0.0, 0.0, 0.0
    step = frame_len / max(rate, 1)
    for s in silent:
        if s:
            cur_sil += step
            cur_sp = 0.0
        else:
            cur_sp += step
            cur_sil = 0.0
        longest_sil = max(longest_sil, cur_sil)
        longest_sp = max(longest_sp, cur_sp)

    clipped = sum(1 for s in samples if abs(s) >= CLIP_LEVEL)
    clipping_fraction = clipped / total
    discontinuities = sum(1 for left, right in zip(samples, samples[1:])
                          if abs(right - left) > 24000 and abs(left) < CLIP_LEVEL and abs(right) < CLIP_LEVEL)

    # SNR estimate: loud-half mean vs quiet-decile mean (observable only).
    ordered = sorted(fr)
    floor = sum(ordered[:max(len(ordered) // 10, 1)]) / max(len(ordered) // 10, 1)
    loud = sum(ordered[len(ordered) // 2:]) / max(len(ordered) - len(ordered) // 2, 1)
    # A stationary or continuous signal has no identifiable noise-only frame.
    # Suppress the estimate rather than report 0 dB SNR as "background noise".
    snr_db = round(20 * math.log10(loud / floor), 1) if floor > 0 and loud / floor >= 2 else None

    issues: list[str] = []
    if duration_s < MIN_DURATION_S:
        issues.append("too_short")
    if silence_fraction > MOSTLY_SILENCE and rms < 20:
        issues.append("mostly_silence")
    elif rms < QUIET_RMS:
        issues.append("too_quiet")
    if clipping_fraction > CLIP_FRACTION:
        issues.append("clipping")
    # No acoustic source separation is available. The floor/SNR indicators
    # remain estimates and cannot establish that speech-like energy is noise.

    if "mostly_silence" in issues:
        quality = "poor"
    elif issues:
        quality = "usable"
    else:
        quality = "good"

    advice = {
        "mostly_silence": "Very little signal was measured. You can continue, or check the microphone if you wish.",
        "too_quiet": "The input level is low. You can continue with this recording; moving the microphone closer may help if comfortable.",
        "clipping": "Some samples reached the recording limit. You can continue, or adjust microphone distance if useful.",
        "too_short": "This is a short recording. You can continue if your message is complete.",
    }
    return {
        "analyzed": True,
        "quality": quality,
        "issues": issues,
        "advice": [advice[i] for i in issues],
        "rerecord_suggested": "mostly_silence" in issues or "clipping" in issues,
        "duration_s": round(duration_s, 2),
        "sample_rate": rate,
        "peak": peak,
        "rms": int(rms),
        "dc_offset": round(mean, 2),
        "background_floor_rms_estimate": round(floor, 2),
        "speech_activity_fraction_estimate": round(1 - silence_fraction, 3),
        "discontinuity_count_estimate": discontinuities,
        "measurement_basis": "decoded mono PCM; activity, noise floor, SNR and discontinuities are heuristic estimates",
        "activity_threshold_rms": round(activity_floor, 2),
        "snr_db": snr_db,
        "silence_fraction": round(silence_fraction, 3),
        "clipping_fraction": round(clipping_fraction, 4),
        "longest_silence_s": round(longest_sil, 2),
        "longest_speech_s": round(longest_sp, 2),
    }


def speech_regions(wav: bytes, *, pause_tolerance_s: float = 2.0,
                   padding_s: float = 0.3, min_activity_s: float = 0.04,
                   sensitivity: float = 0.08) -> SpeechActivity:
    """Conservative regions for downstream review; never cuts or ends audio."""
    if not (0.2 <= pause_tolerance_s <= 10 and 0 <= padding_s <= 2
            and 0.02 <= min_activity_s <= 1 and 0.01 <= sensitivity <= 0.5):
        raise ValueError("speech activity options out of bounds")
    samples, rate = _read_mono16(wav)
    width = max(1, int(rate * FRAME_MS / 1000))
    levels = _frame_rms([samples[i:i + width] for i in range(0, len(samples), width)])
    floor = min(SILENCE_RMS, max(20.0, max(levels, default=0) * sensitivity))
    active = [i for i, value in enumerate(levels) if value >= floor]
    duration = len(samples) / rate
    if not active:
        return {"regions_s": [], "uncertain": True, "source_duration_s": duration,
                "audio_discarded": False, "method": "relative_frame_rms_v1"}
    groups = []
    start = previous = active[0]
    bridge_frames = round(pause_tolerance_s * 1000 / FRAME_MS)
    for index in active[1:]:
        if index - previous > bridge_frames:
            groups.append((start, previous))
            start = index
        previous = index
    groups.append((start, previous))
    regions = [[round(max(0, a * FRAME_MS / 1000 - padding_s), 3),
                round(min(duration, (b + 1) * FRAME_MS / 1000 + padding_s), 3)]
               for a, b in groups if (b - a + 1) * FRAME_MS / 1000 >= min_activity_s]
    return {"regions_s": regions, "uncertain": not regions, "source_duration_s": duration,
            "audio_discarded": False, "method": "relative_frame_rms_v1",
            "parameters": {"pause_tolerance_s": pause_tolerance_s, "padding_s": padding_s,
                           "min_activity_s": min_activity_s, "sensitivity": sensitivity}}


def analyze_recording(wav: bytes, source_format: str, *, pause_tolerance_s: float = 2.0) -> AudioQuality:
    """Measured decoded quality plus explicitly estimated activity metadata."""
    quality = analyze_wav16k(wav)
    quality["source_format"] = source_format
    quality["representation"] = "normalized_mono_pcm16_16khz"
    quality["speech_activity"] = speech_regions(wav, pause_tolerance_s=pause_tolerance_s)
    return quality


def analyze_upload(data: bytes, mime: str) -> dict:
    """Assess raw upload bytes. NEVER raises — analysis must not block upload."""
    try:
        from .audio_service import normalize_to_wav16k

        return analyze_wav16k(normalize_to_wav16k(data, mime))
    except Exception as exc:  # corrupt/unsupported input: record, don't fail
        return {"analyzed": False, "quality": "unknown", "issues": [],
                "advice": [], "rerecord_suggested": False,
                "note": f"quality analysis skipped: {exc}"}
