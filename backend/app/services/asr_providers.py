"""ASR provider interface + registry (Phase 2).

Every recognizer sits behind ASRProvider so engines can be compared,
replaced, or added without touching the transcription flow. No behavior
change by default: MetaASRProvider holds the exact logic (and output
shape) previously in meta_asr_service, and orchestration runs Meta-only
unless a secondary engine is both configured AND justified.

A second engine must be benchmarked before adoption (see
docs/phase-2-asr-orchestration.md) — no engine is added here.
"""
import json
import asyncio
import threading
import time
import hashlib
from dataclasses import dataclass
from abc import ABC, abstractmethod
from pathlib import Path

import httpx
from fastapi import HTTPException

from ..core.config import settings
from ..core.providers import ProviderStatus, meta_available


@dataclass(frozen=True)
class ASRCapabilities:
    name: str
    model_id: str
    model_revision: str | None
    languages: tuple[str, ...]
    formats: tuple[str, ...]
    batch: bool = False
    streaming: bool = False
    chunked_incremental_batch: bool = False
    provisional_transcripts: bool = False
    final_transcripts: bool = True
    word_timestamps: bool = False
    log_probabilities: bool = False
    provider_confidence: bool = False
    vocabulary_hints: bool = False
    n_best: bool = False
    device: str = "remote"
    model_artifact_bytes: int | None = None
    max_concurrency: int = 1
    timeout_supported: bool = True
    cancellation: str = "cooperative"
    language_identification: str = "unverified"
    explicit_language_hints: bool = False
    automatic_language_detection: bool = False
    multilingual_recognition: str = "unverified"
    code_switching: str = "unverified"
    transliteration: str = "none"
    translation: str = "none"
    language_evidence: str = "No local multilingual evaluation."


class ASRFailure(Exception):
    def __init__(self, code: str, message: str, *, retryable: bool = False):
        self.code, self.message, self.retryable = code, message, retryable
        super().__init__(message)


def _provider_language_hint(language_hint: str) -> str:
    """Hinglish has no provider language ID in this contract; request auto detection."""
    return "auto" if language_hint == "hinglish" else language_hint


class ASRProvider(ABC):
    """Contract every speech recognizer must satisfy."""

    name: str = "unnamed"

    def capabilities(self) -> ASRCapabilities:
        metadata = self.provider_metadata()
        return ASRCapabilities(self.name, str(metadata.get("model_version", "unknown")), None,
                               tuple(self.supported_languages()), tuple(self.supported_formats()))

    async def readiness(self) -> dict:
        health = await self.health_check()
        return {"configured": bool(health.get("live")), "model_ready": bool(health.get("live")),
                "inference_verified": False, "detail": health.get("detail", "unknown")}

    @abstractmethod
    async def transcribe(self, data: bytes, mime: str, language_hint: str = "auto",
                         keywords: list[str] | None = None) -> dict:
        """Return {text, language, provider, model_version, confidence,
        timestamps, fallback(, note)}. confidence/timestamps are None unless
        the provider truly exposes them — never invented."""

    @abstractmethod
    def supported_languages(self) -> list[str]:
        """Language hints this engine accepts (codes incl. 'auto')."""

    @abstractmethod
    def supported_formats(self) -> list[str]:
        """Upload MIME types accepted (pre-normalization)."""

    @abstractmethod
    async def health_check(self) -> dict:
        """Lightweight liveness: {ok, live, detail}. No audio sent."""

    @abstractmethod
    def provider_metadata(self) -> dict:
        """Stable identity for evidence/provenance records."""


class MetaASRProvider(ASRProvider):
    """Muse Voice Transcribe (verified live 2026-10-31).

    POST {META_BASE_URL}/asr/transcribe with multipart `request` (JSON:
    model, audioEncoding, language, keywords) + `audio` (mono s16le WAV).
    Without META_API_KEY → labelled dev-fallback (never Meta output).
    """

    name = "meta-asr"

    def capabilities(self) -> ASRCapabilities:
        return ASRCapabilities(self.name, settings.META_ASR_MODEL, None,
                               tuple(self.supported_languages()), tuple(self.supported_formats()),
                               batch=True, vocabulary_hints=True, device="remote", cancellation="request",
                               explicit_language_hints=True, automatic_language_detection=True,
                               language_evidence="Provider request accepts language hints; current live multilingual behavior unverified.")

    async def readiness(self) -> dict:
        configured = meta_available(settings.META_API_KEY)
        return {"configured": configured, "model_ready": None,
                "inference_verified": False, "detail": "credentials configured; inference unverified" if configured else "credentials missing"}

    async def transcribe(self, data: bytes, mime: str, language_hint: str = "auto",
                         keywords: list[str] | None = None) -> dict:
        keywords = keywords or []
        if not meta_available(settings.META_API_KEY):
            return {
                "text": "",
                "language": "unknown" if language_hint in ("auto", "hinglish") else language_hint,
                "provider": "dev-fallback",
                "model_version": "dev-fallback-1",
                "confidence": None,
                "timestamps": None,
                "note": "META_API_KEY not configured — record a transcript manually or set the key. Not a Meta response.",
                "fallback": True,
                "input_representation": "none",
            }
        from .audio_service import normalize_async

        try:
            wav = await normalize_async(data, mime)
        except TimeoutError as exc:
            raise HTTPException(status_code=504, detail={"code": "ASR_DECODE_TIMEOUT", "message": "Audio decoding timed out.", "retryable": True}) from exc
        except Exception as exc:
            raise HTTPException(status_code=415, detail={"code": "ASR_DECODE", "message": "Could not decode audio.", "retryable": False}) from exc
        url = settings.META_BASE_URL.rstrip("/") + "/asr/transcribe"
        headers = {"Authorization": f"Bearer {settings.META_API_KEY}"}
        request_part = {"model": settings.META_ASR_MODEL, "audioEncoding": "WAV"}
        provider_language = _provider_language_hint(language_hint)
        if provider_language and provider_language != "auto":
            request_part["language"] = provider_language
        if keywords:
            request_part["keywords"] = keywords[:50]
        files = {"audio": ("audio.wav", wav, "audio/wav")}
        from .meta_http import MetaHTTPError, meta_post

        try:
            resp = await meta_post(url, label="asr", model=settings.META_ASR_MODEL, headers=headers,
                                   timeout_s=settings.META_TIMEOUT_S,
                                   content={"files": files, "data": {"request": json.dumps(request_part)}})
        except MetaHTTPError as exc:
            status, text = exc.status, exc.text
        except httpx.TimeoutException as exc:
            raise HTTPException(status_code=504, detail={"code": "ASR_TIMEOUT", "message": "Speech provider timed out.", "retryable": True}) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail={"code": "ASR_TRANSPORT", "message": "Speech provider connection failed.", "retryable": True}) from exc
        else:
            status, text = resp.status_code, resp.text
        if status == 401:
            raise HTTPException(status_code=502, detail={"code": "ASR_UNAUTHORIZED", "message": "Meta API key rejected.", "retryable": False})
        if status == 429:
            raise HTTPException(status_code=502, detail={"code": "ASR_RATE_LIMIT", "message": "Meta ASR rate limited.", "retryable": True})
        if status >= 400:
            raise HTTPException(status_code=502, detail={"code": "ASR_ERROR", "message": "Speech provider rejected the request.", "retryable": status >= 500})
        try:
            body = resp.json()
        except ValueError as exc:
            raise ASRFailure("ASR_PROVIDER_RESPONSE", "Speech provider returned invalid JSON.") from exc
        if not isinstance(body, dict):
            raise ASRFailure("ASR_PROVIDER_RESPONSE", "Speech provider returned an invalid result.")
        # Accept common shapes; never invent word-level confidence/timestamps.
        text = body.get("text") or body.get("transcript") or ""
        if not isinstance(text, str):
            raise ASRFailure("ASR_PROVIDER_RESPONSE", "Speech provider returned invalid transcript text.")
        return {
            "text": text,
            "language": body.get("language") or (None if language_hint in ("auto", "hinglish") else language_hint) or "unknown",
            "provider": "meta-asr",
            "model_version": settings.META_ASR_MODEL,
            "confidence": body.get("confidence"),
            "timestamps": body.get("words") or body.get("timestamps"),
            "fallback": False,
            "abstained": not bool(text.strip()),
            "input_representation": "normalized",
        }

    def supported_languages(self) -> list[str]:
        # The API has no verified language capability document; these are the
        # modes exercised by the existing integration, not quality claims.
        return ["auto", "en", "hi"]

    def supported_formats(self) -> list[str]:
        from .audio_service import ALLOWED_MIME

        return sorted(ALLOWED_MIME)

    async def health_check(self) -> dict:
        if meta_available(settings.META_API_KEY):
            return {"ok": True, "live": True, "detail": f"key configured; model {settings.META_ASR_MODEL}"}
        return {"ok": True, "live": False, "detail": "META_API_KEY not set (dev-fallback)"}

    def provider_metadata(self) -> dict:
        return {"name": self.name, "model_version": settings.META_ASR_MODEL,
                "live": meta_available(settings.META_API_KEY)}


class LocalWhisperProvider(ASRProvider):
    """CLARIS P2: on-device Whisper via faster-whisper (CPU-first).

    Lazy: importing this module never imports faster-whisper and never
    downloads weights. A complete local CT2 directory is required.
    English/Hindi map to Whisper codes; Hinglish uses explicit auto-detection.
    Raw segment log-probs and word timestamps are preserved when available;
    neither is a calibrated correctness probability.
    Vocabulary keywords become an initial prompt (a bias, not a constraint).
    """

    name = "local-whisper"

    def __init__(self, model_id: str):
        if not (model_id or "").strip():
            raise ValueError("LOCAL_ASR_MODEL not set — local Whisper unconfigured")
        self.model_id = model_id.strip()
        self._model = None
        self._native_lock = threading.Lock()
        self.model_load_latency_s: float | None = None
        self._artifact_hash: str | None = None

    def _artifact_error(self) -> str | None:
        path = Path(self.model_id)
        if not path.is_dir():
            return "local model directory missing (Hub downloads are disabled)"
        if not all((path / name).is_file() for name in ("config.json", "model.bin", "tokenizer.json")):
            return "incomplete CTranslate2 model artifact"
        return None

    def capabilities(self) -> ASRCapabilities:
        artifact = Path(self.model_id) / "model.bin"
        return ASRCapabilities(self.name, Path(self.model_id).name, self._artifact_hash,
                               tuple(self.supported_languages()),
                               tuple(self.supported_formats()), batch=True, chunked_incremental_batch=True,
                               provisional_transcripts=True, word_timestamps=True,
                               log_probabilities=True, vocabulary_hints=True,
                               device=settings.LOCAL_ASR_DEVICE,
                               model_artifact_bytes=artifact.stat().st_size if artifact.is_file() else None,
                               cancellation="between requests", language_identification="utterance-level model output; accuracy unverified",
                               explicit_language_hints=True, automatic_language_detection=True,
                               multilingual_recognition="English and Hindi typical speech locally exercised; quality limited",
                               language_evidence="Phase 4 ten-clip FLEURS and Phase 7 Docker two-clip reports; no Hinglish set.")

    async def readiness(self) -> dict:
        error = self._artifact_error()
        if not error:
            try:
                self._import()
            except OSError:
                error = "Local speech runtime could not load its native libraries."
            except RuntimeError as exc:
                error = str(exc)
        return {"configured": True, "model_ready": error is None,
                "inference_verified": False, "detail": error or "artifact and runtime present; inference unverified"}

    @staticmethod
    def _import():
        try:
            import faster_whisper  # type: ignore
        except ImportError as exc:
            raise RuntimeError("faster-whisper not installed") from exc
        except OSError as exc:
            raise RuntimeError("Local speech runtime could not load its native libraries.") from exc
        return faster_whisper

    def supported_languages(self) -> list[str]:
        return ["auto", "en", "hi"]

    def supported_formats(self) -> list[str]:
        from .audio_service import ALLOWED_MIME

        return sorted(ALLOWED_MIME)

    async def health_check(self) -> dict:
        ready = await self.readiness()
        return {"ok": True, "live": ready["model_ready"], "detail": ready["detail"]}

    def provider_metadata(self) -> dict:
        live = self._artifact_error() is None
        if live:
            try:
                self._import()
            except (RuntimeError, OSError):
                live = False
        return {"name": self.name, "model_version": self.model_id, "live": live}

    def preload(self) -> None:
        """Initialize under the same lock used by native decoding."""
        with self._native_lock:
            self._initialize(self._import())

    def _initialize(self, fw) -> None:
        from ..core import telemetry

        if self._model is None:
            started = time.perf_counter()
            try:
                self._model = fw.WhisperModel(self.model_id, device=settings.LOCAL_ASR_DEVICE,
                                              compute_type=settings.LOCAL_ASR_COMPUTE,
                                              num_workers=1, local_files_only=True)
            except Exception:
                telemetry.observe("load", "failed", time.perf_counter()-started, event=True)
                raise
            self.model_load_latency_s = time.perf_counter() - started
            telemetry.observe('load', 'ok', self.model_load_latency_s, event=True)
        if self._artifact_hash is None and (Path(self.model_id) / "model.bin").is_file():
            digest = hashlib.sha256()
            with (Path(self.model_id) / "model.bin").open("rb") as artifact:
                for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
                    digest.update(chunk)
            self._artifact_hash = digest.hexdigest()

    async def transcribe(self, data: bytes, mime: str, language_hint: str = "auto",
                         keywords: list[str] | None = None) -> dict:
        import asyncio
        import io

        error = self._artifact_error()
        if error:
            raise ASRFailure("ASR_MODEL_UNAVAILABLE", error)
        try:
            fw = self._import()
        except RuntimeError as exc:
            raise ASRFailure("ASR_MODEL_UNAVAILABLE", str(exc)) from exc
        from .audio_service import normalize_async

        try:
            wav = await normalize_async(data, mime)
        except TimeoutError as exc:
            raise HTTPException(status_code=504, detail={"code": "ASR_DECODE_TIMEOUT", "message": "Audio decoding timed out.", "retryable": True}) from exc
        except ValueError as exc:
            raise HTTPException(status_code=415, detail={"code": "ASR_DECODE", "message": "Could not decode audio.", "retryable": False}) from exc
        if language_hint not in self.supported_languages() and language_hint != "hinglish":
            raise ASRFailure("ASR_UNSUPPORTED_LANGUAGE", "Local model does not support this language hint.")
        language = {"auto": None, "en": "en", "hi": "hi", "hinglish": None}[language_hint]
        prompt = " ".join(keywords[:20]) if keywords else None

        from ..core import telemetry
        def _run():
            import array
            import wave

            import numpy as np

            if not self._native_lock.acquire(blocking=False):
                raise ASRFailure("ASR_BUSY", "Local model is processing another request.", retryable=True)
            try:
                # Exact digital silence can hallucinate prompt words. Keep
                # even the quietest nonzero signal eligible for recognition.
                with wave.open(io.BytesIO(wav), "rb") as w:
                    frames = w.readframes(w.getnframes())
                if not any(frames):
                    return "", None, [], [], True
                self._initialize(fw)
                samples = array.array("h", frames)
                audio = np.asarray(samples, dtype=np.float32) / 32768.0
                begin = time.perf_counter()
                outcome = "failed"
                try:
                    segments, info = self._model.transcribe(audio, language=language,
                                                             initial_prompt=prompt, vad_filter=False,
                                                             word_timestamps=True, task="transcribe",
                                                             temperature=0.0, beam_size=5)
                    collected = list(segments)
                    outcome = "ok"
                finally:
                    elapsed = time.perf_counter()-begin
                    telemetry.observe("native", outcome, elapsed, event=True)
                    if len(audio) and outcome == "ok":
                        telemetry.observe("rtf", "ok", elapsed*16000/len(audio))
                words = [{"word": word.word, "start": word.start, "end": word.end}
                         for seg in collected for word in (getattr(seg, "words", None) or [])]
                log_probs = [seg.avg_logprob for seg in collected if getattr(seg, "avg_logprob", None) is not None]
                return " ".join(s.text.strip() for s in collected).strip(), info.language, words, log_probs, False
            finally:
                self._native_lock.release()

        try:
            text, detected, words, log_probs, silent = await asyncio.to_thread(_run)
        except ASRFailure:
            raise
        except Exception as exc:
            raise ASRFailure("ASR_INFERENCE_FAILED", "Local speech recognition failed.") from exc
        return {
            "text": text,
            "language": detected or (None if language_hint in ("auto", "hinglish") else language_hint) or "unknown",
            "provider": "local-whisper",
            "model_version": Path(self.model_id).name,
            "model_revision": "sha256:" + self._artifact_hash if self._artifact_hash else None,
            "model_load_latency_s": self.model_load_latency_s,
            "confidence": None,
            "timestamps": words or None,
            "segment_avg_logprobs": log_probs or None,
            "language_hint": language_hint,
            "language_detection_note": "Hinglish hint uses automatic Whisper language detection" if language_hint == "hinglish" else None,
            "fallback": False,
            "abstained": not bool(text.strip()),
            "inference_skipped": "digital_silence" if silent else None,
            "input_representation": "normalized",
        }


_LOCAL: dict[str, LocalWhisperProvider] = {}

_REGISTRY: dict[str, ASRProvider] = {"meta-asr": MetaASRProvider()}


def local_provider() -> LocalWhisperProvider:
    """Build (once) the configured local Whisper provider."""
    model_id = (settings.LOCAL_ASR_MODEL or "").strip()
    if not model_id:
        raise ValueError("LOCAL_ASR_MODEL not set — local Whisper unconfigured")
    if model_id not in _LOCAL:
        from ..core.coordination import shared
        if shared:
            from .asr_socket import SocketProvider
            _LOCAL[model_id] = SocketProvider(model_id)
        else:
            _LOCAL[model_id] = LocalWhisperProvider(model_id)
    return _LOCAL[model_id]


def get_provider(name: str) -> ASRProvider:
    if name == "local-tinyasr":
        from .tinyasr import TinyASR
        return TinyASR()
    if name in ("openai", "sarvam"):
        from .cloud_asr import CloudASR
        return CloudASR(name)
    if name == "local-whisper":
        return local_provider()
    try:
        return _REGISTRY[name]
    except KeyError:
        raise ValueError(f"Unknown ASR provider: {name}. Configured: {sorted(_REGISTRY) + ['local-whisper']}")


def primary_provider() -> ASRProvider:
    return _REGISTRY["meta-asr"]


def second_available() -> tuple[bool, str]:
    """Whether a benchmarked secondary engine is configured.

    local-whisper counts once P2 bench results exist (see
    docs/claris-phase-2-asr.md); unconfigured/uninstalled states explain
    themselves instead of silently falling back.
    """
    if not settings.SECOND_ASR_ENABLED:
        return False, "SECOND_ASR_ENABLED is false"
    name = (settings.SECOND_ASR_PROVIDER or "").strip()
    if not name:
        return False, "SECOND_ASR_PROVIDER not set"
    if name == "local-whisper":
        try:
            provider = local_provider()
            error = provider._artifact_error()
            if error:
                return False, error
            provider._import()
        except (ValueError, RuntimeError) as exc:
            return False, str(exc)
        return True, name
    if name not in _REGISTRY:
        return False, f"provider {name!r} not registered (none benchmarked yet)"
    if name == "meta-asr" and not meta_available(settings.META_API_KEY):
        return False, "Meta credentials missing"
    return True, name
