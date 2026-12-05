"""Reproducible synthetic audio processing benchmark; no user recordings.

Run from backend: python -m scripts.bench_audio_phase2
The signals are tones, not examples of ordinary or dysarthric speech.
"""
import array
import argparse
import io
import hashlib
import json
import math
import random
import shutil
import subprocess
import tempfile
import time
import tracemalloc
import urllib.request
import wave

from app.services import audio_intelligence, audio_service


def wav(samples: list[int], rate: int = 16000, channels: int = 1) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes(array.array("h", samples).tobytes())
    return buffer.getvalue()


def tone(seconds: float, rate: int = 16000, amplitude: int = 6000) -> list[int]:
    return [round(amplitude * math.sin(2 * math.pi * 220 * i / rate))
            for i in range(round(seconds * rate))]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", help="write JSON results to this file")
    parser.add_argument("--include-licensed-speech", action="store_true",
                        help="download one CC BY-SA 4.0 typical-speech clip from Wikimedia Commons")
    args = parser.parse_args()
    rate = 16000
    rng = random.Random(7)
    noisy = [max(-32768, min(32767, sample + rng.randint(-1200, 1200))) for sample in tone(2)]
    cases = {
        "synthetic_clean_tone": wav(tone(2)),
        "synthetic_tone_with_noise": wav(noisy),
        "synthetic_quiet_tone": wav(tone(2, amplitude=80)),
        "synthetic_long_pause": wav(tone(0.4) + [0] * (3 * rate) + tone(0.4)),
        "synthetic_short_tone": wav(tone(0.08)),
        "synthetic_clipped_tone": wav([max(-32768, min(32767, sample * 8)) for sample in tone(2)]),
        "synthetic_8khz": wav(tone(2, 8000), 8000),
        "synthetic_48khz": wav(tone(2, 48000), 48000),
        "synthetic_stereo": wav([sample for value in tone(2) for sample in (value, value)], channels=2),
        "corrupt": b"RIFF\x00\x00broken",
    }
    speech_source = None
    if args.include_licensed_speech:
        url = "https://upload.wikimedia.org/wikipedia/commons/0/0f/LL-Q1860_%28eng%29-Vealhurl-livestock.wav"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "SecondVoicePhase2Benchmark/1.0"}),
                                    timeout=15) as response:
            clip = response.read(1024 * 1024 + 1)
        if len(clip) > 1024 * 1024:
            raise ValueError("licensed speech clip exceeds fixture limit")
        cases["licensed_typical_english_livestock"] = clip
        speech_source = {"url": url, "speaker": "Vealhurl", "transcription": "livestock",
                         "license": "CC BY-SA 4.0", "sha256": hashlib.sha256(clip).hexdigest()}
    if shutil.which("ffmpeg"):
        with tempfile.TemporaryDirectory(prefix="sv-audio-bench-") as directory:
            from pathlib import Path
            source = Path(directory) / "source.wav"
            source.write_bytes(cases["synthetic_clean_tone"])
            for kind, codec in (("mp3", "libmp3lame"), ("ogg", "libvorbis"), ("flac", "flac"),
                                ("webm", "libopus"), ("m4a", "aac")):
                target = Path(directory) / f"source.{kind}"
                result = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                                         "-i", str(source), "-c:a", codec, str(target)],
                                        capture_output=True, timeout=15, check=False)
                if result.returncode == 0:
                    cases[f"synthetic_{kind}"] = target.read_bytes()
            if "synthetic_mp3" in cases:
                cases["simulated_decoder_deadline"] = cases["synthetic_mp3"]
    results = []
    for name, original in cases.items():
        mime = "audio/mpeg" if name.endswith("mp3") or name == "simulated_decoder_deadline" else \
            "audio/ogg" if name.endswith("ogg") else "audio/flac" if name.endswith("flac") else \
            "audio/webm" if name.endswith("webm") else "audio/mp4" if name.endswith("m4a") else "audio/wav"
        tracemalloc.start()
        start = time.perf_counter()
        previous_deadline = audio_service.MAX_DECODE_S
        try:
            if name == "simulated_decoder_deadline":
                audio_service.MAX_DECODE_S = 0
            source = audio_service.probe_audio(original, mime)
            derived = audio_service.normalize_to_wav16k(original, mime)
            quality = audio_intelligence.analyze_recording(derived, source["container"], pause_tolerance_s=4)
            row = {"case": name, "status": "ok", "latency_ms": round((time.perf_counter() - start) * 1000, 2),
                   "source_duration_s_estimate": source["source_duration_s_estimate"],
                   "derived_duration_s": quality["duration_s"],
                   "clipping_fraction": quality["clipping_fraction"],
                   "estimated_noise_floor_rms": quality["background_floor_rms_estimate"],
                   "regions_s": quality["speech_activity"]["regions_s"],
                   "original_bytes": len(original), "derived_bytes": len(derived),
                   "temporary_disk_bytes": 0}
        except ValueError:
            row = {"case": name, "status": "rejected", "latency_ms": round((time.perf_counter() - start) * 1000, 2),
                   "temporary_disk_bytes": 0}
        finally:
            audio_service.MAX_DECODE_S = previous_deadline
        row["peak_python_allocated_bytes"] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        results.append(row)
    report = json.dumps({"method": "synthetic PCM tones; tracemalloc measures Python allocations only",
                         "decoder": "miniaudio pinned by backend requirements",
                         "licensed_speech_source": speech_source,
                         "cases": results}, indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(report + "\n", encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
