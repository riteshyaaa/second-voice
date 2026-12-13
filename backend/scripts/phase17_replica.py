"""Kill only the disposable API verified by phase13_runtime.worker()."""
import json
import os
import subprocess
import time

import httpx
from websockets.exceptions import ConnectionClosed, InvalidStatus
from websockets.sync.client import connect

from .phase13_runtime import Account, base, client, stream, worker


def main():
    worker()
    name = os.environ["SV13_PROJECT"] + "-api1-1"
    meta = json.loads(subprocess.check_output(["docker", "inspect", name]))[0]
    labels = meta["Config"]["Labels"]
    assert labels["com.docker.compose.project"] == os.environ["SV13_PROJECT"]
    assert labels["com.docker.compose.service"] == "api1"
    replica = meta["Id"]
    a = Account()
    path = a.path + "/stream"
    ticket = a.api(1, path+"-ticket", {})["ticket"]

    def open_socket(i):
        return connect(base(i).replace("http:", "ws:")+"/api/v1/"+path,
                       origin="http://localhost:13000", proxy=None, open_timeout=5,
                       subprotocols=["sv-stream-v1", "ticket."+ticket])

    with open_socket(0) as socket:
        ready = json.loads(socket.recv(5))
        fields = {k: ready[k] for k in ("v", "session_id", "generation")}
        socket.send(json.dumps(dict(fields, type="start", language="en",
                                    format="pcm_s16le", sample_rate=16000)))
        assert json.loads(socket.recv(5))["state"] == "RECORDING"
        socket.send(json.dumps(dict(fields, type="audio_chunk", seq=1, data="AAAA" * 1024)))
        assert json.loads(socket.recv(5))["type"] == "chunk_ack"
        try:
            with open_socket(1):
                raise AssertionError("ticket replay accepted")
        except InvalidStatus as exc:
            assert exc.response.status_code == 403
        try:
            subprocess.run(["docker", "kill", replica], check=True, stdout=subprocess.DEVNULL)
            start = time.monotonic()
            try:
                socket.recv(5)
                raise AssertionError("expected interrupted session")
            except ConnectionClosed:
                pass
            assert not a.detail()["items"]
            body = {"generation": fields["generation"]}
            assert a.api(1, path+"-cancel", body)["lease_released"]
        finally:
            subprocess.run(["docker", "start", replica], check=True, stdout=subprocess.DEVNULL)
        while time.monotonic()-start < 35:
            try:
                if client.get(base(0)+"/readyz", timeout=1).status_code == 200:
                    break
            except OSError:
                pass
            except httpx.TransportError:
                pass
            time.sleep(.2)
        else:
            raise TimeoutError("API recovery")
        print("kill through lease release and readiness s", round(time.monotonic()-start, 3))
    stream(1, "en", "ingest", account=a)
    assert not a.detail()["items"]
    a.delete()
    print("fresh ticket and interrupted session cleanup passed")


if __name__ == "__main__":
    main()
