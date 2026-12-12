"""Control-path tests. No native inference or third-party processing."""
import asyncio
import base64

import pytest
from fastapi import HTTPException

from app import asr_worker
from app.services import audio_service
from test_audio_utils import valid_wav


def test_container_storage_root(monkeypatch, tmp_path):
    from app.services import adaptation
    image = tmp_path.anchor + "srv/app/services/adaptation.py"
    monkeypatch.setattr(adaptation, "__file__", image)
    monkeypatch.setattr(adaptation.settings, "STORAGE_DIR", str(tmp_path))
    assert adaptation.private_root() == (tmp_path / "adaptation").resolve()
    monkeypatch.setattr(adaptation.settings, "STORAGE_DIR", tmp_path.anchor + "srv/audio")
    with pytest.raises(HTTPException) as exc:
        adaptation.private_root()
    assert exc.value.status_code == 503


def test_recording_integrity(tmp_path, monkeypatch):
    monkeypatch.setattr(audio_service.settings, "STORAGE_DIR", str(tmp_path))
    data = valid_wav()
    path, _ = audio_service.save_audio(3, 8, data, "audio/wav")
    assert audio_service.load_audio(path, 30) == data
    with open(path, "wb") as stream:
        stream.write(data[:-2] + b"xx")
    with pytest.raises(HTTPException) as error:
        audio_service.load_audio(path, 30)
    assert error.value.status_code == 409


@pytest.mark.asyncio
async def test_scheduler(monkeypatch):
    queue = asyncio.PriorityQueue(maxsize=4)
    monkeypatch.setattr(asr_worker, "waiting", queue)
    seen = []

    class Fixture:
        async def transcribe(self, data, *args):
            seen.append(data)
            return {"text":"synthetic"}

    class Request:
        headers = {"content-length":"150"}

        def __init__(self, number, provisional):
            self.payload = asr_worker.Input(data=base64.b64encode(bytes([number])).decode(),
                mime="audio/wav", keywords=[], language="en", partial=provisional)

        async def body(self):
            return self.payload.model_dump_json().encode()

        async def is_disconnected(self):
            return False

    tasks = [asyncio.create_task(asr_worker.infer(Request(i, i<2))) for i in range(4)]
    await asyncio.sleep(0)
    with pytest.raises(HTTPException) as error:
        await asr_worker.infer(Request(4, False))
    assert error.value.status_code == 429
    tasks[1].cancel()
    await asyncio.gather(tasks[1], return_exceptions=True)
    worker = asyncio.create_task(asr_worker.consume(Fixture()))
    try:
        await asyncio.wait_for(queue.join(), 2)
        await asyncio.gather(tasks[0], *tasks[2:])
        assert seen == [bytes([2]), bytes([3]), bytes([0])]
    finally:
        worker.cancel()
        await asyncio.gather(worker, return_exceptions=True)
