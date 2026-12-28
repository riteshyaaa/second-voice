"""Optional fixed level adjustment for a normalized copy, without trimming pauses."""
import math

import numpy as np


def adjust_level(wav: bytes) -> tuple[bytes, dict]:
    """Accept only the canonical mono 16 kHz 16-bit PCM from normalize_to_wav16k."""
    samples = np.frombuffer(wav, dtype="<i2", offset=44).astype(np.float32)
    peak = float(np.max(np.abs(samples)))
    rms = math.sqrt(float(np.mean(samples * samples)))
    # Keep very low levels eligible for recognition without boosting the noise floor.
    if peak == 0 or rms < 32:
        return wav, {"applied": False, "gain_db": 0, "reason": "near_silence"}
    # Aim for -22 dBFS RMS, cap at +9 dB and leave 3 dB of peak headroom.
    gain = min(2600 / rms, 23170 / peak, 10 ** (9 / 20))
    if gain < 1.12:
        return wav, {"applied": False, "gain_db": 0, "reason": "no_headroom_or_already_loud"}
    adjusted = np.rint(samples * gain).astype("<i2")
    return wav[:44] + adjusted.tobytes(), {
        "applied": True, "gain_db": round(20 * math.log10(gain), 2), "reason": "low_level"}
