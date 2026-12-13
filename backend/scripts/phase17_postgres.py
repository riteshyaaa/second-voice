"""Isolated PostgreSQL integration. Only a fresh, self-owned container is used."""
from concurrent.futures import ThreadPoolExecutor
import os
import secrets
import subprocess
import tempfile
import time
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from threading import Event


def exercise():
    from app.core import coordination as c, security
    from app.api import speech
    from app.main import app
    from app.services import adaptation

    assert c.shared
    with TestClient(app) as client, ThreadPoolExecutor(2) as executor:
        prefix = "/api/v1/"
        token = client.post(prefix+"auth/register", json={
            "email": secrets.token_hex(10)+"@example.org", "password": secrets.token_hex(16)
        }).json()["access_token"]
        client.headers["Authorization"] = "Bearer "+token
        key = security.marker(token)
        uid, tag = security.identity(key)
        sid = client.post(prefix+"audio/sessions", json={"title":"synthetic"}).json()["id"]
        ticket = security.issue_ticket(key, sid)
        responses = list(executor.map(lambda _: security.consume_ticket(ticket, sid), range(2)))
        assert responses.count((uid, tag, key)) == responses.count(None) == 1

        def reserve():
            lease = c.reserve("stream", uid, key, 12, 4, 1)
            c.reserve("recording", uid, key, 12, 4, 1, lease)
            return lease

        def valid(conn, lease, renew=False):
            return c.stream_valid(conn, key, uid, tag, lease, renew)

        old = reserve()
        with c.transaction() as db:
            assert valid(db, old, True)
            db.execute(text("UPDATE sv_coord SET expires=clock_timestamp() WHERE token=:t"), {"t":old})
            assert not valid(db, old, True)
        lease = reserve()
        assert not c.cancel_stream(key, uid, tag, old)
        with c.transaction() as db:
            assert valid(db, lease)
        # Cancellation wins. A stale final must fail the actual publication guard.
        assert c.cancel_stream(key, uid, tag, lease)
        with c.transaction() as db:
            assert not valid(db, lease)
        assert not c.cancel_stream(key, uid, tag, lease)

        # Publication wins. Observe the blocked DELETE on another connection
        # before releasing the transaction, without a sleep-based ordering guess.
        lease = reserve()
        entered = Event()
        waiter = []

        def watch_delete(conn, cursor, statement, *args):
            if statement.startswith("DELETE FROM sv_coord WHERE scope='stream'"):
                waiter.append(cursor.connection.get_backend_pid())
                entered.set()

        event.listen(c.pool, "before_cursor_execute", watch_delete)
        try:
            with c.transaction() as publishing, c.transaction() as observer:
                assert valid(publishing, lease)
                pid = publishing.scalar(text("SELECT pg_backend_pid()"))
                pending = executor.submit(c.cancel_stream, key, uid, tag, lease)
                assert entered.wait(4)
                until = time.monotonic()+1.2
                while pid not in observer.scalar(text("SELECT pg_blocking_pids(:waiting)"), {"waiting":waiter[0]}):
                    assert not pending.done() and time.monotonic() < until
                assert not pending.done()
        finally:
            event.remove(c.pool, "before_cursor_execute", watch_delete)
        assert pending.result(3)
        with c.transaction() as db:
            assert not valid(db, lease)
        print("ticket replay, lease recovery and both lock orders passed", flush=True)

        body = {"final_text":"Please wait.", "confirm":True, "language":"en"}
        idem = {"Idempotency-Key":secrets.token_hex(16)}
        assert client.post(prefix+"speech/authored", json=body, headers=idem).status_code == 200
        assert client.post(prefix+"speech/authored", json=body, headers=idem).status_code == 409
        with c.transaction() as db:
            password = db.scalar(text("SELECT password_hash FROM users WHERE id=:id"), {"id":uid})
        secondary = security.create_token(uid, password)
        headers = {"Authorization":"Bearer "+secondary}

        async def revoke(*args):
            executor.submit(security.revoke, security.marker(secondary)).result(3)
            return dict(provider="fixture", voice="", fallback=True, audio_url="denied")

        with patch.object(speech, "render", revoke):
            reply = client.post(prefix+"speech/authored", json=body, headers=headers)
            assert reply.status_code == 401 and "denied" not in reply.text
        with c.transaction() as db:
            assert db.scalar(text("SELECT count(*) FROM tts_requests")) == 1
        with patch.object(adaptation, "revoke_user", side_effect=HTTPException(503, "interrupted")):
            assert client.delete(prefix+"account/data").status_code == 503
        assert security.identity(key) is None
        assert client.post(prefix+"speech/authored", json=body).status_code == 401
        assert client.delete(prefix+"account/data").status_code == 200
        assert client.delete(prefix+"account/data").status_code == 401
        print("duplicate speech, in-flight revocation and interrupted deletion retry passed")


def migration_checks():
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text
    from app.core.database import engine, init_db
    from app.core.config import settings

    cfg = Config("alembic.ini")
    command.upgrade(cfg, "0018_speech")
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO users(email,password_hash,display_name) "
                          "VALUES ('migration@example.org','disabled','fixture')"))
        conn.execute(text("CREATE TABLE sv_coord (id int)"))
    with patch.object(settings, "APP_ENV", "production"):
        for migrate in (False, True):
            try:
                init_db(migrate=migrate)
            except Exception as exc:
                assert ("Incompatible schema" if not migrate else "already exists") in str(exc)
            else:
                raise AssertionError("Incompatible startup or broken upgrade accepted")
        with engine.begin() as conn:
            assert conn.scalar(text("SELECT version_num FROM alembic_version")) == "0018_speech"
            conn.execute(text("DROP TABLE sv_coord"))
            conn.execute(text("SELECT pg_advisory_xact_lock(180025)"))
            try:
                init_db(migrate=True)
            except RuntimeError as exc:
                assert "already running" in str(exc)
            else:
                raise AssertionError("Concurrent migration accepted")
        init_db(migrate=True)
        init_db()
    with engine.begin() as conn:
        assert conn.scalar(text("SELECT display_name FROM users")) == "fixture"
    print("Fresh through 0018, failure, lock, upgrade and record preservation passed")


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    password = secrets.token_hex(20)
    with tempfile.TemporaryDirectory() as tmp:
        container = subprocess.check_output([
            "docker","run","--rm","--pull=never","-d","--memory=512m","--cpus=1",
            "-p","127.0.0.1::5432","-e","POSTGRES_PASSWORD",os.environ.get("SV_TEST_PG_IMAGE", "postgres:16-alpine")
        ], env=dict(os.environ, POSTGRES_PASSWORD=password), text=True, timeout=45).strip()
        try:
            address = subprocess.check_output(["docker","port",container,"5432/tcp"], text=True).strip()
            host, port = address.split(":")
            assert host == "127.0.0.1" and port.isdecimal()
            os.environ.update(APP_ENV="test", STORAGE_DIR=tmp, JWT_SECRET=secrets.token_hex(32),
                              META_API_KEY="", LOCAL_ASR_MODEL="", TTS_PROVIDER="webspeech-fallback",
                              DATABASE_URL=f"postgresql+psycopg2://postgres:{password}@{address}/postgres")
            until = time.monotonic()+45
            while subprocess.run(["docker","exec",container,"pg_isready","-h","127.0.0.1","-U","postgres"],
                                 stdout=subprocess.DEVNULL, timeout=6).returncode:
                assert time.monotonic() < until
                time.sleep(.25)
            migration_checks()
            exercise()
        finally:
            subprocess.run(["docker","stop",container], check=True, timeout=30, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
