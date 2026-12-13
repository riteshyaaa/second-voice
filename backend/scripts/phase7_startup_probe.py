"""Offline Phase 7A startup and native-slot probe using archived typical speech."""
import asyncio
import hashlib
import json
import platform
import sys
import time
from pathlib import Path


def timed_imports():
    started = time.perf_counter()
    import ctranslate2
    import faster_whisper
    return ctranslate2, faster_whisper, time.perf_counter() - started


async def main(model_path: Path):
    ctranslate2, faster_whisper, import_s = timed_imports()
    from app.services.asr_providers import LocalWhisperProvider
    from app.services.audio_service import normalize_to_wav16k
    from app.api.streaming import _wav
    import wave
    from io import BytesIO

    root = Path(__file__).resolve().parents[2]
    clip = root / "infrastructure/bench-clips/fleurs_en.wav"
    if not clip.exists():
        refs = json.loads((root / "infrastructure/bench-clips/refs.jsonl").read_text(encoding="utf-8"))
        clip = root / next(row["file"] for row in refs if row["language"] == "en")
    raw = clip.read_bytes()
    started = time.perf_counter()
    normalized = normalize_to_wav16k(raw, "audio/wav")
    preprocess_s = time.perf_counter() - started
    with wave.open(BytesIO(normalized), "rb") as audio:
        pcm = audio.readframes(audio.getnframes())
    provider = LocalWhisperProvider(str(model_path))
    started = time.perf_counter()
    model = faster_whisper.WhisperModel(str(model_path), device="cpu", compute_type="int8",
                                         num_workers=1, local_files_only=True)
    model_init_s = time.perf_counter() - started
    provider._model = model
    provider.model_load_latency_s = model_init_s
    started = time.perf_counter()
    with (model_path / "model.bin").open("rb") as artifact:
        digest = hashlib.file_digest(artifact, "sha256").hexdigest()
    hash_s = time.perf_counter() - started
    provider._artifact_hash = digest
    first = _wav(pcm[:2 * 32000])
    started = time.perf_counter()
    first_result = await provider.transcribe(first, "audio/wav", "en")
    first_inference_s = time.perf_counter() - started
    started = time.perf_counter()
    warm_result = await provider.transcribe(first, "audio/wav", "en")
    warm_inference_s = time.perf_counter() - started
    # Same provider and native slot as streaming; measure a final waiting for
    # an already-running provisional call. This does not simulate transport.
    provisional = asyncio.create_task(provider.transcribe(_wav(pcm[:8 * 32000]), "audio/wav", "en"))
    await asyncio.sleep(0.05)
    waiting_started = time.perf_counter()
    await provisional
    wait_for_provisional_s = time.perf_counter() - waiting_started
    final_started = time.perf_counter()
    final_result = await provider.transcribe(normalized, "audio/wav", "en")
    final_inference_s = time.perf_counter() - final_started
    import resource
    print(json.dumps({
        "platform": platform.platform(), "python": sys.version.split()[0],
        "ctranslate2": ctranslate2.__version__, "faster_whisper": faster_whisper.__version__,
        "model_sha256": digest, "model_instance_reused": provider._model is model,
        "clip": str(clip.relative_to(root)), "clip_duration_s": len(pcm) / 32000,
        "imports_s": import_s, "audio_preprocess_s": preprocess_s,
        "model_init_s": model_init_s, "artifact_hash_s": hash_s,
        "first_2s_inference_call_s": first_inference_s,
        "warm_2s_inference_call_s": warm_inference_s,
        "provisional_8s_wait_after_stop_s": wait_for_provisional_s,
        "final_inference_after_wait_s": final_inference_s,
        "stop_to_final_s": wait_for_provisional_s + final_inference_s,
        "first_has_text": bool(first_result["text"]),
        "warm_has_text": bool(warm_result["text"]),
        "final_has_text": bool(final_result["text"]),
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "note": "Offline provider slot measurement; no WebSocket, browser, or physical microphone timing."}, indent=2))


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]).resolve(strict=True)))
