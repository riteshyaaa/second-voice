"""Offline only. Three warm pairs after one unreported warmup pair."""
import asyncio
import hashlib
import io
import json
from pathlib import Path
import resource
import time
import wave

from app.api.streaming import _wav
from app.asr_worker import EXPECTED
from app.core import telemetry
from app.services.asr_providers import LocalWhisperProvider
from app.services.audio_service import normalize_to_wav16k


async def main():
    clips = Path("/infrastructure/bench-clips")
    refs = json.loads((clips/"refs.jsonl").read_text(encoding="utf8"))
    path = (Path("/") / next(x["file"] for x in refs if x["language"] == "en")).resolve()
    assert path.is_relative_to(clips)
    wav = normalize_to_wav16k(path.read_bytes(), "audio/wav")
    with wave.open(io.BytesIO(wav)) as reader:
        pcm = reader.readframes(reader.getnframes())
    model = Path("/models/pin")
    with (model/"model.bin").open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest() != EXPECTED:
            raise RuntimeError("Pin mismatch")
    provider = LocalWhisperProvider(str(model))
    provider.preload()
    assert provider.capabilities().model_revision == EXPECTED
    for n in range(4):
        for sample in (pcm[:64000], pcm):
            baseline = telemetry.snapshot()["rows"].get("native.ok", [0,0])
            cpu, start = time.process_time(), time.perf_counter()
            result = await provider.transcribe(_wav(sample), "audio/wav", "en")
            elapsed, used = time.perf_counter()-start, time.process_time()-cpu
            native = telemetry.snapshot()["rows"]["native.ok"]
            assert result["text"] and not result["fallback"] and native[0] == baseline[0]+1
            if n:
                print(n, len(sample)/32000, round(elapsed,3), round(native[1]-baseline[1],3),
                      round(used,3), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    asyncio.run(main())
