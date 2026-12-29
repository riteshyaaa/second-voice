"""Install pinned TinyASR Hindi assets outside source control."""
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / "backend/app/services/tinyasr.json").read_text())
DEST = ROOT / "models/tinyasr"


def install():
    DEST.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEST) as tmp:
        for name, digest in MANIFEST["files"].items():
            target = DEST / name
            if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
                continue
            folder = "web" if name.endswith(".wasm") else "models"
            url = f"https://raw.githubusercontent.com/dkaraush/tinyasr/{MANIFEST['revision']}/{folder}/{name}"
            with urlopen(url, timeout=90) as response:
                data = response.read(40 * 1024 * 1024)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Unexpected checksum for {name}")
            staged = Path(tmp) / name
            staged.write_bytes(data)
            staged.replace(target)
    print(f"Verified TinyASR Hindi assets in {DEST}")


if __name__ == "__main__":
    install()
