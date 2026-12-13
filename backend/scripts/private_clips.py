"""Operator-only access to a pinned, external, read-only evaluation archive."""
import hashlib
import json
import os
from pathlib import Path

MANIFEST = "392aed57fa2f0d0ebdc268ac33a76b53c9e30994c65495080ca99890cd4f3fb3"
HASHES = {
    "infrastructure/bench-clips/hi/hi_in_0.wav": "217f3abbd8e9cd3767d6e8b87d49fbf82421fc920a103de026b4586d7e644dc5",
    "infrastructure/bench-clips/hi/hi_in_1.wav": "e15385240ea707ea4edfce9db06808efc73658090d132015b8baee99514e2f30",
    "infrastructure/bench-clips/hi/hi_in_2.wav": "ebe88dec83ef1fc371bb3b5f6343cd8920d275a8a281b9976977d71a838bc2f4",
    "infrastructure/bench-clips/hi/hi_in_3.wav": "1627aac0f973d5bf25cbfe47cd0185538858b76c88a944fe9e7d7d89e068b932",
    "infrastructure/bench-clips/hi/hi_in_4.wav": "a8e30e9bf7c9e9ece854275692c8ca7d0a2e4045e09197220ce1bda41fc6fb09",
    "infrastructure/bench-clips/hi/hi_in_5.wav": "9571e8c20aeceb3aac93b74f5d8baad5ee80ee8ef338081ab0976451f92eb8a1",
    "infrastructure/bench-clips/hi/hi_in_6.wav": "381a20dc20bbd9cbff15e6bfde3495ae40124f545e540db1362bc68ae8dc2b66",
    "infrastructure/bench-clips/hi/hi_in_7.wav": "4e5c108bc98936dab93e66a35c85d9b19f32fd2bb47349ccb05459a40a25c083",
    "infrastructure/bench-clips/en/en_us_0.wav": "33aca50159ec2e3cbcc894eb26faa916d6badb1b49fb75994973561540a7f012",
    "infrastructure/bench-clips/en/en_us_1.wav": "7603cae3294309ef70d234180cefccc3b13865ee525262228a636069b9b62841",
    "infrastructure/bench-clips/en/en_us_2.wav": "b174be7730f0aab6a26762130b66f2125392b50550645727bd057d8479fb6219",
    "infrastructure/bench-clips/en/en_us_3.wav": "bfa2f3fb72a05cbcb7c0000a460435f2d0eedca7c5cc90f01aacc89127df7f63",
    "infrastructure/bench-clips/en/en_us_4.wav": "3802ffc3e69c66e0d2e66652015bff0c6b1b8498bfb8670623eb4e34bc9e008d",
    "infrastructure/bench-clips/en/en_us_5.wav": "6b3081a29a5bb6fc6434e8525690edc26b23844841e119c916183f4ba1863372",
    "infrastructure/bench-clips/en/en_us_6.wav": "14c9f40d7087ed487823917a9bc1838a037d78d315a694f7ace632651c612a61",
    "infrastructure/bench-clips/en/en_us_7.wav": "8152d901627ad1bb88fee68b1f3adb706e33d2292bca02ef4d92465e2db4c84f"
}


def archive() -> tuple[Path, list[dict[str, str]]]:
    value = os.getenv("SV_BENCH_ROOT")
    if not value or not Path(value).is_absolute():
        raise ValueError("Private evaluation requires an authorized external SV_BENCH_ROOT")
    root = Path(value).resolve(strict=True)
    backend = Path(__file__).resolve().parents[1]
    source = backend.parent if backend.name == "backend" else backend
    path = root / "infrastructure/bench-clips/refs.jsonl"
    if (path.resolve() != path or path.is_relative_to(source) or not path.is_file()
            or path.stat().st_size > 65536):
        raise ValueError("Expected a private manifest outside the checkout")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST:
        raise ValueError("Unexpected evaluation manifest")
    return root, json.loads(raw)


def verified_clip(root: Path, relative: str) -> Path:
    path = root / relative
    if (relative not in HASHES or path.resolve() != path or not path.is_file()
            or path.stat().st_size > 16 * 1024 * 1024):
        raise ValueError("Invalid private evaluation clip")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != HASHES[relative]:
            raise ValueError("Unexpected evaluation clip")
    return path


def first_clip(language: str) -> Path:
    root, rows = archive()
    return verified_clip(root, next(row["file"] for row in rows if row["language"] == language))
