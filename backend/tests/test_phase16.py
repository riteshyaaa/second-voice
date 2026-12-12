import json
import logging
import sys

from fastapi.testclient import TestClient

from app.core import telemetry as t
from app.core.logging import JSONFormatter, ServerErrors
from app.main import app
from scripts.phase16 import alerts


def test_no_payload_or_unbounded_dimensions():
    marker = "private-transcript-password-token-audio"
    record = logging.LogRecord("test", 40, "", 1, marker+" %s", (marker,), None)
    record.sv = ("http", marker, 0)
    assert marker not in JSONFormatter().format(record)
    try:
        raise RuntimeError(marker)
    except RuntimeError:
        record.exc_info = sys.exc_info()
        ServerErrors().filter(record)
        assert marker not in logging.Formatter().format(record)
    before = t.snapshot()["rows"]
    for i in range(10000):
        t.observe(marker+str(i))
        t.observe("http", str(i))
    assert before.keys() == t.snapshot()["rows"].keys()
    t.observe("native", "ok", .012)
    assert len(t.snapshot()["rows"]["native.ok"][2]) == len(t.limits)+1


def test_protected_snapshot(monkeypatch):
    client = TestClient(app)
    key = "a"*40
    headers = {"Authorization": "Bearer "+key}
    monkeypatch.delenv("SV_OPS_KEY", raising=False)
    assert client.get("/ops", headers=headers).status_code == 403
    monkeypatch.setenv("SV_OPS_KEY", key)
    assert client.get("/ops").status_code == 403
    assert client.get("/ops", headers={"Authorization": "Bearer wrong"}).status_code == 403
    result = client.get("/ops", headers=headers)
    assert result.status_code == 200 and result.json()["database"]
    assert result.headers["cache-control"] == "no-store"
    assert key not in result.text and len(result.content) < 200000
    assert client.get("/livez").json() == {"live": True}


def test_local_alert_simulation():
    old = dict(boot="a", cpu_s=0, rows={})
    new = dict(boot="a", cpu_s=180, rows={
        "http.2xx": [18], "http.5xx": [2], "auth.forbidden": [11],
        "database.failed": [1], "queue.ok": [3, 7], "queue.busy": [1],
        "integrity.failed": [2]}, rss_bytes=4*2**30)
    assert set(alerts(old, new, 60, True)) == {
        "errors", "authorization", "database", "queue", "overload", "cpu", "memory", "integrity"}
    assert not alerts(old, old, 60, False)
    assert alerts(old, dict(new, boot="b"), 60, True) == ["restart"]


def test_server_path_redaction_and_trace():
    marker = "private-session"
    record = logging.LogRecord("uvicorn.error", 20, "", 1, "WebSocket %s", (marker,), None)
    ServerErrors().filter(record)
    assert marker not in record.getMessage()
    record.msg = "operation"
    record.sv = ("native", "ok", .1)
    token = t.trace.set(marker)
    link = t.correlation.set("")
    try:
        t.link(marker)
        data = JSONFormatter().format(record)
        assert marker not in data
        assert json.loads(data)["correlation"] == t.correlation.get()
    finally:
        t.trace.reset(token)
        t.correlation.reset(link)


def test_offline_metrics():
    from app.research import phase15, lifecycle
    before = t.snapshot()["rows"]
    report = phase15.track(phase15.fixture(7))
    lifecycle.promotion_blockers(lifecycle.BASELINE, consent_current=False, evidence=None)
    after = t.snapshot()["rows"]
    for key in ("promotion.denied", "experiment.ok", "evaluation.ok"):
        assert after[key][0] > before.get(key, [0])[0]
    assert report["experiment_sha256"]
