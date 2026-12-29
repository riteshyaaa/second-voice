"""Run the checked CPU recognizer and Next.js on this computer only."""
import argparse
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[2]


def meta_env(path: Path) -> dict[str, str]:
    """Import only Meta speech settings. Keep credentials on the official API host."""
    import re
    from dotenv import dotenv_values

    values = dotenv_values(path, interpolate=False, encoding="utf-8-sig")
    key = (values.get("META_API_KEY") or "").strip()
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise ValueError("Set META_API_KEY in the project root .env file.")
    config = dict(META_API_KEY=key, META_BASE_URL="https://api.meta.ai/v1",
                  PRIMARY_ASR_PROVIDER="meta-asr", PREFER_META_SUGGESTIONS="true")
    for name, prefix, default in (
        ("META_ASR_MODEL", "muse-voice-transcribe-", "muse-voice-transcribe-1.0"),
        ("META_SPARK_MODEL", "muse-spark-", "muse-spark-1.3"),
    ):
        model = (values.get(name) or default).strip()
        if not re.fullmatch(prefix + r"[0-9][a-zA-Z0-9._-]{0,47}", model):
            raise ValueError(f"Invalid {name} in .env")
        config[name] = model
    return config


def local_env(data: Path, web_port: int, model: Path) -> dict[str, str]:
    return dict(
        APP_ENV="development", JWT_SECRET=secrets.token_urlsafe(48),
        DATABASE_URL="sqlite:///" + (data / "local.db").as_posix(),
        STORAGE_DIR=str(data / "audio"), CORS_ORIGINS=f"http://localhost:{web_port}",
        TRUSTED_HOSTS="localhost,127.0.0.1", PRIMARY_ASR_PROVIDER="local-whisper",
        LOCAL_TINYASR_DIR=os.getenv("LOCAL_TINYASR_DIR", str(ROOT / "models/tinyasr") if (ROOT / "models/tinyasr/hi-mr-ur.tzf.gz").exists() else ""),
        LOCAL_ASR_MODEL=str(model), LOCAL_ASR_DEVICE="cpu", LOCAL_ASR_COMPUTE="int8",
        SECOND_ASR_ENABLED="false", LOCAL_FALLBACK_ENABLED="false",
        RESTORATION_ENABLED="false", HF_HUB_OFFLINE="1", META_API_KEY="", PREFER_META_SUGGESTIONS="false",
        TTS_PROVIDER="webspeech-fallback", LOCAL_HINDI_TTS="true",
        GOOGLE_TTS_API_KEY="", AZURE_SPEECH_KEY="",
        OPENAI_API_KEY="", ANTHROPIC_API_KEY="", SARVAM_API_KEY="",
        ELEVENLABS_API_KEY="", LOG_LEVEL="INFO",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=8000)
    parser.add_argument("--web-port", type=int, default=3000)
    parser.add_argument("--data-dir", type=Path, default=Path.home() / ".second-voice")
    providers = parser.add_mutually_exclusive_group()
    providers.add_argument("--meta", action="store_true",
                           help="Use the project .env for Meta transcription and suggestions")
    providers.add_argument("--enable-cloud", action="store_true",
                        help="Read optional speech and text provider keys from the process environment")
    parser.add_argument("--built", type=Path, help="Next production build with matching API origin")
    parser.add_argument("--stop-on-eof", action="store_true", help="For disposable browser tests")
    args = parser.parse_args()
    if args.web_port == args.api_port or not all(1024 <= p <= 65535 for p in (args.web_port, args.api_port)):
        parser.error("Choose distinct ports between 1024 and 65535")
    front = (args.built or ROOT / "frontend").resolve()
    node = shutil.which("node")
    next_cli = front / "node_modules/next/dist/bin/next"
    if not node or not next_cli.is_file():
        parser.error("Install Node and run npm ci in frontend first")
    data = args.data_dir.resolve()
    model = ROOT / "models/whisper-small-hindi-ct2"
    web_env = dict(os.environ, NEXT_PUBLIC_API_URL=f"http://localhost:{args.api_port}",
                   NEXT_TELEMETRY_DISABLED="1")
    config = local_env(data, args.web_port, model)
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "SARVAM_API_KEY", "META_API_KEY"):
        key = web_env.pop(name, "")
        if args.enable_cloud:
            config[name] = key
    if args.meta:
        try:
            config.update(meta_env(ROOT / ".env"))
        except ValueError as exc:
            parser.error(str(exc))
    os.environ.update(config)
    os.chdir(ROOT / "backend")  # Resolve Alembic's relative script_location.
    sys.path.insert(0, str(ROOT / "backend"))
    from app.research.lifecycle import BUNDLE, check_bundle
    if not check_bundle(model, BUNDLE):
        parser.error("Missing or changed local Whisper bundle. Check models/whisper-small-hindi-ct2")
    import uvicorn
    from faster_whisper import WhisperModel  # noqa: F401 - fail before opening the browser
    data.mkdir(mode=0o700, parents=True, exist_ok=True)
    server = uvicorn.Server(uvicorn.Config("app.main:app", host="127.0.0.1",
                                           port=args.api_port, access_log=False))
    # Start the UI only after our own API has successfully bound the port.
    done = threading.Event()

    def serve_web():
        while not server.started:
            if done.wait(.1):
                return
        try:
            with subprocess.Popen([node, str(next_cli), "start" if args.built else "dev",
                                   "-H", "127.0.0.1", "-p", str(args.web_port)],
                                  cwd=front, env=web_env, stdin=subprocess.DEVNULL) as child:
                print(f"Open http://localhost:{args.web_port} once Next is ready", flush=True)
                while child.poll() is None:
                    if done.wait(.25):
                        child.terminate()
                        break
        finally:
            server.should_exit = True

    def watch_input():
        sys.stdin.buffer.read(1)
        server.should_exit = True

    thread = threading.Thread(target=serve_web)
    thread.start()
    if args.stop_on_eof:
        threading.Thread(target=watch_input, daemon=True).start()
    try:
        server.run()
    finally:
        done.set()
        thread.join()


if __name__ == "__main__":
    main()
