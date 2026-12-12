"""Batch adapters. Device speech is rendered only by the browser."""
import base64
import hashlib
import json
import struct
from xml.sax.saxutils import escape

import httpx

from ..core.config import settings

MAX_AUDIO = 90 * 32000 + 44


def binding(msg) -> str:
    values = [msg.id, msg.user_id, msg.session_id, msg.suggestion_id, msg.transcript_id,
              msg.source, msg.language, msg.final_text]
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


VOICES = {
    "en": ["en-US-AriaNeural", "en-IN-NeerjaNeural"],
    "hi": ["hi-IN-SwaraNeural", "hi-IN-MadhurNeural"],
    "hinglish": ["hi-IN-SwaraNeural", "en-IN-NeerjaNeural"],
}

# Google Cloud TTS (API-key REST). Names are curated Standard/Wavenet/
# Neural2 candidates. Availability depends on the account and region.
GOOGLE_VOICES = {
    "en": ["en-IN-Wavenet-A", "en-IN-Wavenet-B", "en-IN-Standard-A", "en-US-Neural2-A"],
    "hi": ["hi-IN-Wavenet-A", "hi-IN-Wavenet-D", "hi-IN-Standard-A", "hi-IN-Standard-B"],
    "hinglish": ["hi-IN-Wavenet-A", "en-IN-Wavenet-A"],
}


# Fixed preview lines (no user text ever enters preview).
PREVIEW_LINES = {
    "en": "Hello. This is how I will sound.",
    "hi": "नमस्ते। मैं ऐसे सुनाई दूंगा।",
    "hinglish": "Namaste. This is how I will sound.",
}


def voices_for(language: str) -> list[str]:
    table = {"google": GOOGLE_VOICES, "azure": VOICES}.get(settings.TTS_PROVIDER, {})
    return table.get(language, [])


def capabilities():
    provider = settings.TTS_PROVIDER
    ready = bool((provider == "google" and settings.GOOGLE_TTS_API_KEY) or
                 (provider == "azure" and settings.AZURE_SPEECH_KEY and settings.AZURE_SPEECH_REGION.isalnum()))
    common = dict(streaming=False, pronunciation_hints=False, mixed="single voice, unverified",
                  verified_languages=[], volume="playback", languages=list(PREVIEW_LINES))
    local = dict(common, provider="device", external=False, readiness="check localService at playback",
                 voices="runtime inventory", batch=False, format="browser managed", rate=True,
                 pitch=True, resources="installed local voice", evidence="Web Speech API, device dependent")
    if provider == "webspeech-fallback":
        return [local]
    if provider == "elevenlabs":
        common.update(languages=[], mixed="unavailable")
    return [local, dict(common, provider=provider, external=True,
                 readiness="configured, untested" if ready else "unavailable",
                 candidate_voices={k: voices_for(k) for k in PREVIEW_LINES},
                 batch=provider in ("azure", "google"), rate=provider in ("azure", "google"),
                 pitch=False, format="PCM16 mono 16k WAV required", resources="network and credentials",
                 evidence="adapter allowlist only, no live verification")]


def check_voice(language: str, voice: str) -> tuple[bool, list[str]]:
    """Is this voice speakable for this language under the active provider?"""
    supported = voices_for(language)
    if not voice:
        return bool(supported), supported
    return voice in supported, supported


def validate_audio(data: bytes):
    # Accept only canonical RIFF PCM, no metadata or additional payloads.
    if not 44 < len(data) <= MAX_AUDIO or len(data) % 2:
        raise ValueError("Invalid audio length")
    header = struct.unpack("<4sI8sIHHIIHH4sI", data[:44])
    if header != (b"RIFF", len(data)-8, b"WAVEfmt ", 16, 1, 1, 16000, 32000, 2, 16, b"data", len(data)-44):
        raise ValueError("Invalid PCM header")
    if not any(data[44:]):
        raise ValueError("Silent audio")


async def _request(url, headers, limit, **kwargs):
    async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
        async with client.stream("POST", url, headers={**headers, "Accept-Encoding": "identity"}, **kwargs) as resp:
            if resp.status_code != 200 or resp.headers.get("content-encoding", "identity") != "identity":
                raise RuntimeError(f"TTS error {resp.status_code}")
            buf = bytearray()
            async for chunk in resp.aiter_raw(65536):
                if len(buf) + len(chunk) > limit:
                    raise ValueError("Provider response too large")
                buf.extend(chunk)
            return bytes(buf)


async def synthesize(text: str, language: str, voice: str, speed: float, output) -> dict:
    provider = settings.TTS_PROVIDER
    if provider == "webspeech-fallback":
        return dict(provider=provider, voice="", fallback=True, note="Device voice required.")
    ok, supported = check_voice(language, voice)
    if not ok:
        raise ValueError("Voice not available")
    voice = voice or supported[0]
    locale = voice[:5]
    if provider == "google":
        if not settings.GOOGLE_TTS_API_KEY:
            raise RuntimeError("Google TTS not configured")
        raw = await _request("https://texttospeech.googleapis.com/v1/text:synthesize",
                             {"X-Goog-Api-Key": settings.GOOGLE_TTS_API_KEY}, 4_000_000,
                             json={"input": {"text": text}, "voice": {"languageCode": locale, "name": voice},
                                   "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 16000,
                                                   "speakingRate": speed}})
        try:
            data = base64.b64decode(json.loads(raw)["audioContent"], validate=True)
        except (ValueError, KeyError, TypeError, RecursionError) as exc:
            raise RuntimeError("Google TTS malformed response") from exc
    elif provider == "azure" and settings.AZURE_SPEECH_KEY and settings.AZURE_SPEECH_REGION.isalnum():
        ssml = (f"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='{locale}'>"
                f"<voice name='{voice}'><prosody rate='{speed}'>{escape(text)}</prosody></voice></speak>")
        data = await _request(f"https://{settings.AZURE_SPEECH_REGION}.tts.speech.microsoft.com/cognitiveservices/v1",
                              {"Ocp-Apim-Subscription-Key": settings.AZURE_SPEECH_KEY,
                               "Content-Type": "application/ssml+xml",
                               "X-Microsoft-OutputFormat": "riff-16khz-16bit-mono-pcm"},
                              MAX_AUDIO, content=ssml.encode())
    else:
        raise RuntimeError("Provider unavailable")
    validate_audio(data)
    output.write(data)
    return dict(provider=provider, voice=voice, fallback=False)
