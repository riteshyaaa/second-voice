"""Separate conservative unit and mixed pytest contexts. Run from backend."""
import os
import sys
from pathlib import Path

import coverage
import pytest


class Contexts:
    def __init__(self, cov):
        self.cov = cov

    @pytest.hookimpl(hookwrapper=True, tryfirst=True)
    def pytest_runtest_protocol(self, item, nextitem):
        unit = item.path.stem in {
            "test_phase18_security", "test_phase4_asr", "test_language", "test_phase17_socket",
            "test_reconstruction", "test_hierarchy", "test_phase8_evaluation",
        } or (item.path.stem == "test_phase17" and not item.name.startswith("test_cancel_during"))
        self.cov.switch_context("unit" if unit else "mixed")
        try:
            yield
        finally:
            self.cov.switch_context("collection")


if __name__ == "__main__":
    out = Path(os.environ["SV17_REPORT"]).resolve()
    out.mkdir(exist_ok=True)
    unit_only = "--unit-only" in sys.argv
    data = ".coverage.unit" if unit_only else ".coverage.suite"
    selected = ["tests/test_"+s+".py" for s in ("phase18_security", "phase4_asr", "language", "reconstruction",
                "hierarchy", "phase8_evaluation", "phase17", "phase17_socket")] if unit_only else []
    if unit_only:
        selected += ["-k", "not cancel_during_finalization"]
    cov = coverage.Coverage(branch=True, source=["app"], data_file=str(out / data))
    # Count unimported modules in app/services and other namespace packages as zero.
    cov.set_option("report:include_namespace_packages", True)
    cov.start()
    cov.switch_context("collection")
    try:
        status = pytest.main(["-q", "-rs", "--disable-warnings", "--tb=short", *selected], plugins=[Contexts(cov)])
    finally:
        cov.stop()
        cov.save()
    for context in (("unit",) if unit_only else ("suite","unit")):
        cov.json_report(outfile=str(out / (context+".json")),
                        contexts=None if context == "suite" else ["^"+context+"$"])
    raise SystemExit(status)
