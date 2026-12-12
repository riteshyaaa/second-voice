"""Fixed, isolated Phase 5B control worker. No audio or model data is read."""
import json
import os
import sys
import time
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 4:
        return 2
    work = Path(sys.argv[1])
    steps = int(sys.argv[2])
    digest = sys.argv[3]
    if not 1 <= steps <= 20 or len(digest) != 64 or not work.is_dir() or work.is_symlink():
        return 2
    for step in range(1, steps + 1):
        time.sleep(0.03)
        temp = work / "progress.partial"
        temp.write_text(json.dumps({"step": step}), encoding="utf-8")
        for retry in range(5):
            try:
                os.replace(temp, work / "progress.json")
                break
            except PermissionError:  # Windows reader may briefly hold the previous progress file.
                if retry == 4:
                    raise
                time.sleep(.01)
    artifact = {"schema_version": 1, "classification": "synthetic_test_only",
                "trainer": "deterministic_test", "config_checksum": digest,
                "completed_control_steps": steps, "neural_training": False,
                "accuracy_metrics": None, "weights": None}
    (work / "synthetic.json").write_text(
        json.dumps(artifact, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
