"""Coverage gate fixtures contain no application data."""
import json
import sys

import pytest

from scripts import quality


@pytest.mark.parametrize("hits,strict,blocked", [(90, True, False), (89, True, True),
                                                  (89, False, False), (79, False, True),
                                                  (None, False, True)])
def test_independent_coverage_thresholds(tmp_path, monkeypatch, hits, strict, blocked):
    name = "lib/example.ts"
    monkeypatch.setattr(quality, "CRITICAL", [])
    monkeypatch.setattr(quality, "WEB", [name])
    monkeypatch.setattr(quality, "BASELINE", {name: ((8, 10), (8, 10))})
    backend = tmp_path / "backend.json"
    frontend = tmp_path / "frontend.json"
    backend.write_text('{"files":{}}')
    counts = {"statements": {"covered": 100, "total": 100},
              "branches": {"covered": hits, "total": 100}}
    frontend.write_text(json.dumps({name: counts} if hits is not None else {}))
    args = ["quality", str(backend), str(frontend)] + (["--acceptance"] if strict else [])
    monkeypatch.setattr(sys, "argv", args)
    if blocked:
        with pytest.raises(SystemExit) as error:
            quality.main()
        assert error.value.code == 1
    else:
        quality.main()
