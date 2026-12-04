"""Synthetic files only; never touches the historical account database."""
import sqlite3
from pathlib import Path

import pytest
from scripts import remediate_unconsented_audio as utility


def _db(tmp_path: Path):
    path = tmp_path / "test.db"
    root = tmp_path / "audio"
    root.mkdir()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE communication_sessions (id INTEGER PRIMARY KEY, user_id INTEGER);
        CREATE TABLE audio_assets (id INTEGER PRIMARY KEY, session_id INTEGER, file_path TEXT,
            consent_stored INTEGER);
        CREATE TABLE audio_derivatives (id INTEGER PRIMARY KEY, parent_asset_id INTEGER,
            file_path TEXT, status TEXT);
        CREATE TABLE tts_requests (id INTEGER PRIMARY KEY, audio_path TEXT);
        INSERT INTO communication_sessions VALUES (1, 1), (2, 2);
    """)
    conn.commit()
    return conn, root


def test_dry_run_and_execute_preserve_other_record(tmp_path):
    conn, root = _db(tmp_path)
    bad = root / "bad.wav"
    good = root / "good.wav"
    derivative = root / "bad_normalized.wav"
    for path in (bad, good, derivative):
        path.write_bytes(b"synthetic")
    conn.execute("INSERT INTO audio_assets VALUES (1,1,?,0)", (str(bad),))
    conn.execute("INSERT INTO audio_assets VALUES (2,2,?,1)", (str(good),))
    conn.execute("INSERT INTO audio_derivatives VALUES (3,1,?,'ready')", (str(derivative),))
    conn.commit()
    rows, fingerprint = utility.inventory(conn, root)
    assert [r["audio_id"] for r in rows] == [1]
    assert len(rows[0]["files"]) == 2 and bad.exists() and good.exists()
    out = utility.execute(conn, root, fingerprint, {1})
    assert out["verified"] and out["completed_ids"] == [1]
    assert not bad.exists() and not derivative.exists() and good.exists()
    assert conn.execute("SELECT file_path FROM audio_assets WHERE id=1").fetchone()[0] == ""
    assert conn.execute("SELECT file_path,status FROM audio_derivatives WHERE id=3").fetchone()[:] == ("", "revoked")
    assert utility.inventory(conn, root)[0] == []


def test_shared_reference_and_outside_root_are_not_deleted(tmp_path):
    conn, root = _db(tmp_path)
    shared = root / "shared.wav"
    shared.write_bytes(b"synthetic")
    outside = tmp_path / "outside.wav"
    outside.write_bytes(b"synthetic")
    conn.execute("INSERT INTO audio_assets VALUES (1,1,?,0)", (str(shared),))
    conn.execute("INSERT INTO audio_assets VALUES (2,2,?,1)", (str(shared),))
    conn.execute("INSERT INTO audio_assets VALUES (3,1,?,0)", (str(outside),))
    conn.commit()
    rows, fingerprint = utility.inventory(conn, root)
    assert rows[0]["files"][0]["shared_references"] == ["audio_assets:2"]
    assert rows[1]["files"][0]["state"] == "outside_root"
    out = utility.execute(conn, root, fingerprint, {1, 3})
    assert len(out["failures"]) == 2 and shared.exists() and outside.exists()
    assert len(utility.inventory(conn, root)[0]) == 2


def test_partial_unlink_failure_can_be_retried(tmp_path, monkeypatch):
    conn, root = _db(tmp_path)
    first = root / "first.wav"
    second = root / "second.wav"
    first.write_bytes(b"synthetic")
    second.write_bytes(b"synthetic")
    conn.execute("INSERT INTO audio_assets VALUES (1,1,?,0)", (str(first),))
    conn.execute("INSERT INTO audio_assets VALUES (2,1,?,0)", (str(second),))
    conn.commit()
    rows, fingerprint = utility.inventory(conn, root)
    original = Path.unlink

    def fail_second(path, *args, **kwargs):
        if path == second:
            raise OSError("simulated failure")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", fail_second)
    out = utility.execute(conn, root, fingerprint, {1, 2})
    assert out["completed_ids"] == [1] and out["remaining_false_consent_rows_with_paths"] == [2]
    assert not first.exists() and second.exists()
    monkeypatch.setattr(Path, "unlink", original)
    rows, fingerprint = utility.inventory(conn, root)
    assert utility.execute(conn, root, fingerprint, {2})["verified"]
    assert not second.exists()


def test_missing_file_is_recoverable(tmp_path):
    conn, root = _db(tmp_path)
    absent = root / "absent.wav"
    conn.execute("INSERT INTO audio_assets VALUES (1,1,?,0)", (str(absent),))
    conn.commit()
    rows, fingerprint = utility.inventory(conn, root)
    assert rows[0]["files"][0]["state"] == "missing"
    assert utility.execute(conn, root, fingerprint, {1})["verified"]


def test_symlink_is_rejected_when_platform_allows_it(tmp_path):
    conn, root = _db(tmp_path)
    external = tmp_path / "external.wav"
    external.write_bytes(b"synthetic")
    link = root / "link.wav"
    try:
        link.symlink_to(external)
    except OSError:
        pytest.skip("Creating symlinks requires a Windows privilege on this runner")
    conn.execute("INSERT INTO audio_assets VALUES (2,1,?,0)", (str(link),))
    conn.commit()
    rows, fingerprint = utility.inventory(conn, root)
    assert rows[0]["files"][0]["state"] == "unsafe_type"
    out = utility.execute(conn, root, fingerprint, {2})
    assert [f["audio_id"] for f in out["failures"]] == [2]
    assert link.is_symlink() and external.exists()
