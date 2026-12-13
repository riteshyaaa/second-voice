"""Use the real Phase 13 client over a verified loopback TLS transport."""

import subprocess
from unittest.mock import patch

import httpx
from websockets.sync.client import connect

from . import phase13_runtime as probe
from .stage import URL


def exercise(stage):
    routed = {}

    def socket(url, **kw):
        kw.update(origin=URL, ssl=stage.ssl)
        ws = connect(url.replace("https:", "wss:"), **kw)
        routed["stream"] = ws.response.headers["x-stage-node"]
        return ws

    def route(response):
        if response.url.path.endswith("stream-cancel") and response.is_success:
            routed["cancel"] = response.headers["x-stage-node"]

    with (
        httpx.Client(
            verify=stage.ssl, trust_env=False, timeout=100, event_hooks={"response": [route]}
        ) as client,
        patch.multiple(probe, create=True, base=lambda i: URL, client=client, connect=socket),
        patch.object(probe, "target", stage.project + "-asr-1", create=True),
    ):
        account = probe.Account()
        auth = URL + "/api/v1/auth/"
        response = client.post(
            auth + "login", json=account.creds, headers={"Origin": URL, "X-SV-Browser": "1"}
        )
        cookie = response.headers["set-cookie"].lower()
        assert all(attr in cookie for attr in ("__host-sv=", "secure", "httponly", "samesite=strict"))
        headers = {"Origin": URL, "X-SV-Session": response.json()["access_token"]}
        assert client.get(auth + "me", headers=headers).is_success
        saved = dict(client.cookies)
        logout = client.post(auth + "logout", headers=headers)
        assert logout.is_success
        client.cookies.update(saved)
        denied = client.get(auth + "me", headers=headers)
        assert denied.status_code == 401
        assert logout.headers["x-stage-node"] != denied.headers["x-stage-node"]
        client.cookies.clear()
        account.login()
        account.delete()
        print("secure cookie, cross-replica logout passed", flush=True)
        probe.stream(0, "en")
        probe.stream(0, "en", "remote")
        assert routed["stream"] != routed["cancel"]
        print("distinct streaming and cancellation replicas", flush=True)
        from .stage_recovery import drill

        drill(stage, probe)
        stage.dc("kill", "asr")
        assert not client.get(URL + "/healthz").json()["asr_model_ready"]
        stage.dc("up", "-d", "--no-deps", "--wait", "--pull", "never", "asr")
        stage.verify()
        account = probe.Account()
        assert account.batch(0, "en").is_success
        account.delete()
        print("worker outage and real inference recovery passed", flush=True)


def rollout(stage, candidate):
    previous = stage.env["RELEASE"]

    def preflight(tag):
        stage.env["RELEASE"] = tag
        # Refuse even a forward schema change for this reversible release path.
        stage.dc(
            "run",
            "--rm",
            "--pull",
            "never",
            "--no-deps",
            "migrate",
            "python",
            "-c",
            "from app.core.database import init_db; init_db()",
        )

    def switch():
        stage.dc("stop", "proxy")
        stage.dc("stop", "api1", "api2", "web", "asr")
        stage.deploy()

    if candidate == previous:
        raise ValueError("Use distinct release tags")
    try:
        preflight(candidate)
    except BaseException:
        stage.env["RELEASE"] = previous
        raise
    try:
        switch()
    except (subprocess.SubprocessError, httpx.HTTPError, AssertionError):
        print("candidate failed, checking previous release", flush=True)
        raise
    finally:
        preflight(previous)
        switch()
        print("prior release restored", flush=True)
