"""Small paired typical-speech language-hint probe; no private text is printed."""
import asyncio
import hashlib
import json
import os
import platform
import resource
import time
from pathlib import Path

from app.research.phase3 import score
from app.services.asr_providers import LocalWhisperProvider


async def main() -> None:
    root = Path(__file__).resolve().parents[2]
    model = Path(os.environ["LOCAL_ASR_MODEL"])
    refs = json.loads((root / "infrastructure/bench-clips/refs.jsonl").read_text(encoding="utf-8"))
    selected = [next(row for row in refs if row["language"] == lang)
                for lang in ("en", "hi")]
    digest = hashlib.sha256()
    with (model / "model.bin").open("rb") as artifact:
        for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
            digest.update(chunk)
    provider = LocalWhisperProvider(str(model))
    report = {"model_sha256": digest.hexdigest(), "model": model.name,
              "runtime": {"python": platform.python_version(), "platform": platform.platform(),
                          "faster_whisper": __import__("importlib.metadata", fromlist=["version"]).version("faster-whisper"),
                          "ctranslate2": __import__("importlib.metadata", fromlist=["version"]).version("ctranslate2")},
              "results": []}
    for hint in ("auto", "explicit"):
        for row in selected:
            data = (root / row["file"]).read_bytes()
            chosen = row["language"] if hint == "explicit" else "auto"
            start = time.perf_counter()
            entry = {"reference_language": row["language"], "hint": chosen,
                     "audio_sha256": hashlib.sha256(data).hexdigest()}
            try:
                out = await provider.transcribe(data, "audio/wav", chosen)
                metrics = score(row["reference"], out["text"], row["language"])
                entry.update(status="success", reported_language=out.get("language"),
                             strict_wer=metrics["strict_wer"], normalized_wer=metrics["normalized_wer"],
                             strict_cer=metrics["strict_cer"], normalized_cer=metrics["normalized_cer"])
            except Exception as exc:
                entry.update(status="failed", error_type=type(exc).__name__)
            entry["elapsed_s"] = round(time.perf_counter() - start, 3)
            report["results"].append(entry)
    report["peak_rss_kib_linux"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
