"""Opt-in multipart recognition. Only the selected vendor receives the WAV."""
import json
import re
from contextlib import aclosing

import httpx

from ..core.config import settings, SUPPORTED_LANGUAGES
from .asr_providers import ASRCapabilities, ASRFailure, ASRProvider
from .audio_service import normalize_async


class CloudASR(ASRProvider):
    def __init__(self, name: str):
        self.name = name
        if name == "openai":
            self.url = "https://api.openai.com/v1/audio/transcriptions"
            self.key, self.model = settings.OPENAI_API_KEY, settings.OPENAI_ASR_MODEL
        elif name == "sarvam":
            self.url = "https://api.sarvam.ai/speech-to-text"
            self.key, self.model = settings.SARVAM_API_KEY, settings.SARVAM_ASR_MODEL
        else:
            raise ValueError("Unsupported ASR provider")

    def supported_languages(self) -> list[str]:
        return ["auto", *SUPPORTED_LANGUAGES]

    def supported_formats(self) -> list[str]:
        from .audio_service import ALLOWED_MIME
        return sorted(ALLOWED_MIME)

    def provider_metadata(self) -> dict:
        return {"name": self.name, "model_version": self.model, "live": False}

    def capabilities(self) -> ASRCapabilities:
        return ASRCapabilities(self.name, self.model, None, tuple(self.supported_languages()),
                               tuple(self.supported_formats()), batch=True, explicit_language_hints=True,
                               automatic_language_detection=True, vocabulary_hints=self.model != "saaras:v3")

    async def readiness(self) -> dict:
        configured = bool(self.key.strip() and self.model.strip())
        return {"configured": configured, "model_ready": None, "inference_verified": False,
                "detail": "Configured, untested" if configured else "Credentials or model missing"}

    async def health_check(self) -> dict:
        status = await self.readiness()
        return {"ok": status["configured"], "live": False, "detail": status["detail"]}

    def _request(self, hint: str, keywords: list[str]) -> tuple[dict, dict]:
        fields = {"model": self.model}
        terms = [w for w in keywords[:50] if 0 < len(w) <= 64]
        if self.name == "sarvam":
            fields["mode"] = "codemix" if hint == "hinglish" else "verbatim"
            fields["language_code"] = "unknown" if hint in ("auto", "hinglish") else f"{hint}-IN"
            if terms and self.model == "saaras:v4":
                fields["keyterms"] = json.dumps(terms, ensure_ascii=False)
            return {"api-subscription-key": self.key}, fields
        if self.model == "gpt-transcribe":
            if hint != "auto":
                fields["languages[]"] = ["hi", "en"] if hint == "hinglish" else [hint]
        elif hint not in ("auto", "hinglish"):
            fields["language"] = hint
        if terms:
            fields["prompt"] = ", ".join(terms)[:512]
        return {"Authorization": f"Bearer {self.key}"}, fields

    async def transcribe(self, data: bytes, mime: str, language_hint: str = "auto",
                         keywords: list[str] | None = None) -> dict:
        if not (await self.readiness())["configured"]:
            raise ASRFailure("ASR_CONFIGURATION", "Speech provider is not configured.")
        try:
            wav = await normalize_async(data, mime)
        except ValueError as exc:
            raise ASRFailure("ASR_DECODE", "Could not decode recording.") from exc
        if self.name == "sarvam" and len(wav) > 44 + 30 * 32000:
            raise ASRFailure("ASR_DURATION_LIMIT", "Sarvam accepts recordings up to 30 seconds.")
        headers, fields = self._request(language_hint, keywords or [])
        result = {"provider": self.name, "model_version": self.model, "input_representation": "normalized",
                  "confidence": None, "timestamps": None, "language": "unknown", "fallback": False}
        if not any(wav[44:]):
            return {**result, "text": "", "inference_skipped": "digital_silence"}
        error = ASRFailure("ASR_PROVIDER_RESPONSE", "Invalid speech provider response.")
        try:
            async with httpx.AsyncClient(timeout=settings.ASR_TIMEOUT_S, trust_env=False,
                                         follow_redirects=False) as client:
                async with client.stream("POST", self.url, headers={**headers, "Accept-Encoding": "identity"},
                                         data=fields, files={"file": ("speech.wav", wav, "audio/wav")}) as response:
                    if not response.is_success:
                        raise ASRFailure("ASR_ERROR", "Speech provider rejected the request.",
                                         retryable=response.status_code == 429 or response.status_code >= 500)
                    if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                        raise error
                    body = bytearray()
                    async with aclosing(response.aiter_bytes()) as chunks:
                        async for part in chunks:
                            if len(body) + len(part) > 128 * 1024:
                                raise error
                            body.extend(part)
            payload = json.loads(body)
        except httpx.TimeoutException as exc:
            raise ASRFailure("ASR_TIMEOUT", "Speech provider timed out.", retryable=True) from exc
        except httpx.HTTPError as exc:
            raise ASRFailure("ASR_TRANSPORT", "Speech provider connection failed.", retryable=True) from exc
        except (ValueError, RecursionError) as exc:
            raise error from exc
        if not isinstance(payload, dict):
            raise error
        text = payload.get("transcript" if self.name == "sarvam" else "text")
        if not isinstance(text, str) or len(text) > 5000:
            raise error
        lang = payload.get("language_code")
        languages = payload.get("languages")
        if self.name == "openai" and isinstance(languages, list):
            lang = languages[0].get("code") if len(languages) == 1 and isinstance(languages[0], dict) else None
        if isinstance(lang, str) and re.fullmatch(r"[a-z]{2,3}(-[a-zA-Z]{2})?", lang):
            result["language"] = lang.split("-")[0]
        return {**result, "text": text}
