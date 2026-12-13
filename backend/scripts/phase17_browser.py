"""Run existing browser checks against isolated SQLite and a loopback Next build."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

import httpx


def main():
    front = Path(os.environ["SV_FRONT"]).resolve()
    if not (front / ".sv17-disposable").is_file():
        raise SystemExit("Disposable frontend copy required")
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, DATABASE_URL="sqlite:///"+tmp+"/check.db", STORAGE_DIR=tmp+"/audio",
                   JWT_SECRET=secrets.token_hex(32), APP_ENV="development", CORS_ORIGINS="http://localhost:13000",
                   PHASE5A_BROWSER="1", PRIMARY_ASR_PROVIDER="meta-asr", META_API_KEY="", LOCAL_ASR_MODEL="",
                   TTS_PROVIDER="webspeech-fallback", NEXT_PUBLIC_API_URL="http://localhost:18000")
        processes = []
        failed = []
        try:
            for cmd, cwd, url in [
                ([sys.executable, "-m", "uvicorn", "app.main:app", "--port", "18000",
                  "--no-access-log", "--ws-max-size", "45000"], ".", "http://127.0.0.1:18000/readyz"),
                (["node", "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1",
                  "-p", "13000"], front, "http://127.0.0.1:13000")
            ]:
                p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                processes.append(p)
                for _ in range(120):
                    time.sleep(.25)
                    if p.poll() is not None:
                        raise RuntimeError("Test server exited")
                    try:
                        if httpx.get(url, trust_env=False, timeout=2).status_code < 400:
                            break
                    except httpx.HTTPError:
                        pass
                else:
                    raise TimeoutError("Test server unavailable")
            for phase in ("0-gate-a", "8", "9", "10", "11"):
                with (front / f"browser-{phase}.log").open("w") as log:
                    run = subprocess.run(["node", f"tests/phase{phase}-browser.cjs"], cwd=front,
                                         env=env, timeout=200, stdout=log, stderr=log)
                    print(phase, run.returncode, flush=True)
                    if run.returncode:
                        failed.append(phase)
        finally:
            for p in processes:
                p.terminate()
                p.wait(10)
        if failed:
            raise SystemExit(f"Browser failures {failed}")


if __name__ == "__main__":
    main()
