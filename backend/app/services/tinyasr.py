"""Hindi recognition on the local server, with no network access or audio files."""
import asyncio
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import wave

from ..core.config import settings
from .asr_providers import ASRCapabilities, ASRFailure, ASRProvider
from .audio_service import ALLOWED_MIME, normalize_async

RUNNER = Path(__file__).with_suffix(".mjs")
MANIFEST = json.loads(RUNNER.with_suffix(".json").read_text())


class TinyASR(ASRProvider):
    name = "local-tinyasr"

    def supported_languages(self):
        return ["hi"]

    def supported_formats(self):
        return sorted(ALLOWED_MIME)

    def capabilities(self):
        return ASRCapabilities(self.name, "hi-mr-ur", MANIFEST["revision"], ("hi",),
                               tuple(self.supported_formats()), batch=True, device="cpu",
                               provisional_transcripts=True, chunked_incremental_batch=True,
                               explicit_language_hints=True, word_timestamps=True)

    def provider_metadata(self):
        return {"provider": self.name, "model_version": "hi-mr-ur",
                "model_revision": MANIFEST["revision"]}

    async def health_check(self):
        path = settings.LOCAL_TINYASR_DIR.strip()
        ready = bool(path and shutil.which("node") and RUNNER.is_file() and
                     all((Path(path) / name).is_file() for name in MANIFEST["files"]))
        return {"ok": ready, "live": ready,
                "detail": "TinyASR installed" if ready else "Install Node and the TinyASR Hindi pack."}

    async def transcribe(self, data: bytes, mime: str, language_hint="auto", keywords=None):
        if language_hint != "hi":
            raise ASRFailure("ASR_UNSUPPORTED_LANGUAGE", "Select Hindi for TinyASR.")
        if not (await self.health_check())["live"]:
            raise ASRFailure("ASR_MODEL_UNAVAILABLE", "TinyASR Hindi is unavailable.")
        try:
            wav = await normalize_async(data, mime)
            with wave.open(io.BytesIO(wav)) as reader:
                frames = reader.readframes(reader.getnframes())
        except (ValueError, wave.Error, EOFError) as exc:
            raise ASRFailure("ASR_DECODE", "Could not decode audio.") from exc
        silent = not any(frames)
        words = []
        if not silent:
            try:
                words = await _infer(frames)
            except TimeoutError as exc:
                raise ASRFailure("ASR_TIMEOUT", "Hindi recognition timed out.", retryable=True) from exc
            except (OSError, ValueError, NotImplementedError) as exc:
                raise ASRFailure("ASR_INFERENCE_FAILED", "TinyASR Hindi recognition failed.") from exc
        text = "".join(("" if w.get("join") else " ") + w["text"] for w in words).strip()
        times = [{"word": w["text"], "start": w["start"], "end": w["end"]}
                 for w in words if "start" in w and "end" in w]
        return {**self.provider_metadata(), "language": "hi", "language_hint": language_hint,
                "text": text, "timestamps": times or None, "confidence": None,
                "input_representation": "normalized", "fallback": False, "abstained": not text,
                "inference_skipped": "digital_silence" if silent else None}


async def _infer(frames: bytes) -> list[dict]:
    # Avoid passing provider credentials and Node preload options to the worker.
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "TEMP", "TMP") if k in os.environ}
    process = await asyncio.create_subprocess_exec(
        shutil.which("node") or "node", str(RUNNER), settings.LOCAL_TINYASR_DIR.strip(),
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL, env=env,
        **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}),
    )
    try:
        output, _ = await asyncio.wait_for(process.communicate(frames), settings.ASR_TIMEOUT_S)
        if process.returncode:
            raise ValueError("TinyASR worker failed")
        return json.loads(output)
    finally:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await process.wait()
