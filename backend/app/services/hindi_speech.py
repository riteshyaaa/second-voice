"""Optional local-development Hindi voice. No downloads or audio files at runtime."""
import hashlib
import io
import threading
import time
import wave
from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path

from ..core.config import settings

MODEL = Path(__file__).resolve().parents[3] / "models/piper-hi/hi_IN-priyamvada-medium.onnx"
CONFIG = MODEL.with_suffix(".onnx.json")
_lock = threading.Lock()


def available(language: str) -> bool:
    return (language in ("hi", "hinglish") and settings.LOCAL_HINDI_TTS
            and settings.APP_ENV == "development" and MODEL.is_file() and CONFIG.is_file()
            and find_spec("piper_tts") is not None)


@lru_cache(maxsize=1)
def _voice():
    from piper_tts import PiperVoice
    for path, digest in (
        (MODEL, "aa63bcf2cd493b55a450f280e23cf77f03afc9af7015e6e5acd43b652f166c88"),
        (CONFIG, "5efc0ccf7529f3528996d46e0fac1f969f681d44a8e55bfa6236ff8841b5d52d"),
    ):
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError("Unexpected local voice artifact")
    return PiperVoice.load(MODEL, config_path=CONFIG)


def synthesize(text: str, speed: float) -> bytes:
    import miniaudio
    from piper_tts import SynthesisConfig
    if not _lock.acquire(blocking=False):
        raise BlockingIOError("Local voice busy")
    try:
        deadline = time.monotonic() + 14
        voice = _voice()
        config = SynthesisConfig(length_scale=voice.config.length_scale / speed)
        samples = bytearray()
        for chunk in voice.synthesize(text, syn_config=config):
            if time.monotonic() > deadline:
                raise TimeoutError
            if chunk.sample_rate != 22050 or chunk.sample_channels != 1 or chunk.sample_width != 2:
                raise ValueError("Unexpected voice output")
            samples.extend(chunk.audio_int16_bytes)
            if len(samples) > 90 * 22050 * 2:
                raise OverflowError("Local speech too long")
        if not samples:
            raise ValueError("No spoken words")
        fmt = miniaudio.SampleFormat.SIGNED16
        pcm = miniaudio.convert_frames(fmt, 1, 22050, bytes(samples), fmt, 1, 16000)
        output = io.BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            wav.writeframes(pcm)
        return output.getvalue()
    finally:
        _lock.release()
