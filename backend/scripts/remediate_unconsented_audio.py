"""Inventory and, with explicit opt-in, remediate legacy false-consent audio.

Run from backend/: python scripts/remediate_unconsented_audio.py --database secondvoice.db
Execution additionally requires --storage-root, --execute and the dry-run fingerprint.
Never prints recording or transcript content or raw file paths.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def open_db(path: Path, execute: bool) -> sqlite3.Connection:
    if not path.is_file():
        raise ValueError("Database does not exist")
    conn = sqlite3.connect(path if execute else f"file:{path.as_posix()}?mode=ro", uri=not execute)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("Database integrity check failed")
    if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("Database foreign key check failed")
    return conn


def references(conn: sqlite3.Connection) -> dict[Path, list[str]]:
    refs: dict[Path, list[str]] = {}
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for table, column in (("audio_assets", "file_path"), ("audio_derivatives", "file_path"),
                          ("tts_requests", "audio_path")):
        if table not in tables:
            continue
        for row in conn.execute(f"SELECT id, {column} FROM {table} WHERE {column} IS NOT NULL AND {column} != ''"):
            path = Path(row[column]).resolve(strict=False)
            refs.setdefault(path, []).append(f"{table}:{row['id']}")
    return refs


def safe_file(raw: str, root: Path | None) -> tuple[Path, str]:
    path = Path(raw).absolute()
    if path.is_symlink():
        return path, "unsafe_type"
    if not path.exists():
        # A missing file can be a partial prior run. Still validate its parent.
        resolved = path.resolve(strict=False)
        return resolved, "missing" if root is None or resolved.is_relative_to(root) else "outside_root"
    if path.is_symlink() or not path.is_file():
        return path, "unsafe_type"
    resolved = path.resolve(strict=True)
    if root is not None and not resolved.is_relative_to(root):
        return resolved, "outside_root"
    return resolved, "present"


def inventory(conn: sqlite3.Connection, root: Path | None,
              protected_refs: dict[Path, list[str]] | None = None) -> tuple[list[dict], str]:
    refs = references(conn)
    for path, owners in (protected_refs or {}).items():
        refs.setdefault(path, []).extend(owners)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"audio_assets", "communication_sessions"}.issubset(tables):
        raise ValueError("Required session/audio tables are missing")
    rows = conn.execute("""SELECT a.id, a.session_id, a.file_path FROM audio_assets a
        JOIN communication_sessions s ON s.id=a.session_id
        WHERE a.consent_stored=0 AND a.file_path IS NOT NULL AND a.file_path != ''
        ORDER BY a.id""").fetchall()
    result: list[dict] = []
    for row in rows:
        asset_id = row["id"]
        linked = [("audio_assets", asset_id, row["file_path"])]
        if "audio_derivatives" in tables:
            linked += [("audio_derivatives", d["id"], d["file_path"] or "") for d in conn.execute(
                "SELECT id,file_path FROM audio_derivatives WHERE parent_asset_id=? ORDER BY id", (asset_id,))]
        files = []
        for table, record_id, raw in linked:
            if not raw:
                continue
            path, state = safe_file(raw, root)
            own_ref = f"{table}:{record_id}"
            others = [x for x in refs.get(path, []) if x != own_ref]
            files.append({"table": table, "row_id": record_id, "path_ref": digest(str(path)),
                          "state": state, "shared_references": others,
                          "bytes": path.stat().st_size if state == "present" else None,
                          "hardlinks": path.stat().st_nlink if state == "present" else None})
        result.append({"audio_id": asset_id, "session_id": row["session_id"],
                       "files": files, "expected_db_change": "clear file paths; mark derivatives remediated"})
    fingerprint = digest(json.dumps([(r["audio_id"], [(f["table"], f["row_id"], f["path_ref"], f["state"],
        f["bytes"], f["hardlinks"], f["shared_references"]) for f in r["files"]]) for r in result], sort_keys=True))
    return result, fingerprint


def execute(conn: sqlite3.Connection, root: Path, expected: str, expected_ids: set[int],
            protected_refs: dict[Path, list[str]] | None = None) -> dict:
    rows, fingerprint = inventory(conn, root, protected_refs)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if fingerprint != expected or {r["audio_id"] for r in rows} != expected_ids:
        raise ValueError("Dry-run fingerprint or target IDs changed; rerun dry-run")
    failures: list[dict] = []
    completed: list[int] = []
    for item in rows:
        audio_id = item["audio_id"]
        if any(f["state"] not in ("present", "missing") or f["shared_references"] or
               (f["hardlinks"] or 1) > 1 for f in item["files"]):
            failures.append({"audio_id": audio_id, "reason": "unsafe or shared file reference"})
            continue
        try:
            conn.execute("BEGIN IMMEDIATE")
            current = conn.execute("SELECT consent_stored,file_path FROM audio_assets WHERE id=?", (audio_id,)).fetchone()
            if current is None or current["consent_stored"] or not current["file_path"]:
                raise ValueError("Row changed during execution")
            linked = [("audio_assets", audio_id, current["file_path"])]
            if "audio_derivatives" in tables:
                linked += [("audio_derivatives", d["id"], d["file_path"] or "") for d in conn.execute(
                    "SELECT id,file_path FROM audio_derivatives WHERE parent_asset_id=?", (audio_id,))]
            for table, record_id, raw in linked:
                if not raw:
                    continue
                path, state = safe_file(raw, root)
                all_refs = references(conn)
                for protected_path, owners in (protected_refs or {}).items():
                    all_refs.setdefault(protected_path, []).extend(owners)
                if state not in ("present", "missing") or (state == "present" and path.stat().st_nlink > 1) or [
                    x for x in all_refs.get(path, []) if x != f"{table}:{record_id}"]:
                    raise ValueError("File became unsafe or shared")
                if state == "present":
                    path.unlink()
                    if path.exists():
                        raise OSError("File remains after unlink")
            if "audio_derivatives" in tables:
                conn.execute("UPDATE audio_derivatives SET file_path='',status='revoked' WHERE parent_asset_id=?", (audio_id,))
            conn.execute("UPDATE audio_assets SET file_path='',consent_stored=0 WHERE id=?", (audio_id,))
            conn.commit()
            completed.append(audio_id)
        except (OSError, ValueError, sqlite3.Error) as exc:
            conn.rollback()
            failures.append({"audio_id": audio_id, "reason": type(exc).__name__})
    remaining, _ = inventory(conn, root, protected_refs)
    return {"completed_ids": completed, "failures": failures,
            "remaining_false_consent_rows_with_paths": [r["audio_id"] for r in remaining],
            "verified": not failures and not remaining}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path("secondvoice.db"))
    parser.add_argument("--storage-root", type=Path)
    parser.add_argument("--backup", type=Path, help="Exclusive database-only backup path for execution")
    parser.add_argument("--verify-backup", type=Path, help="Read-only post-run comparison against the database-only backup")
    parser.add_argument("--protect-database", type=Path, action="append", default=[],
                        help="Read-only additional database whose file references must be protected")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--show-roots", action="store_true", help="Show candidate parent directories to the local operator")
    parser.add_argument("--fingerprint", default="")
    parser.add_argument("--ids", default="", help="Comma-separated IDs from reviewed dry-run")
    args = parser.parse_args()
    if args.execute and (not args.storage_root or not args.fingerprint or not args.ids or not args.backup):
        parser.error("execution requires --storage-root, --backup, --fingerprint, and --ids")
    root = args.storage_root.resolve(strict=True) if args.storage_root else None
    try:
        if args.verify_backup:
            if root is None:
                raise ValueError("Verification requires --storage-root")
            with open_db(args.verify_backup.resolve(), False) as before, open_db(args.database.resolve(), False) as after:
                original = before.execute("SELECT id,file_path FROM audio_assets WHERE consent_stored=0 AND file_path != '' ORDER BY id").fetchall()
                failures = []
                for row in original:
                    path, state = safe_file(row["file_path"], root)
                    current = after.execute("SELECT consent_stored,file_path FROM audio_assets WHERE id=?", (row["id"],)).fetchone()
                    if current is None or current["consent_stored"] or current["file_path"] or state != "missing":
                        failures.append(row["id"])
                remaining = after.execute("SELECT count(*) FROM audio_assets WHERE consent_stored=0 AND file_path != ''").fetchone()[0]
                print(json.dumps({"mode": "verify", "expected_ids": [r["id"] for r in original],
                    "deleted_and_cleared": len(original) - len(failures), "failed_ids": failures,
                    "remaining_false_consent_paths": remaining,
                    "users_before": before.execute("SELECT count(*) FROM users").fetchone()[0],
                    "users_after": after.execute("SELECT count(*) FROM users").fetchone()[0],
                    "transcripts_before": before.execute("SELECT count(*) FROM transcripts").fetchone()[0],
                    "transcripts_after": after.execute("SELECT count(*) FROM transcripts").fetchone()[0],
                    "verified": not failures and remaining == 0}, indent=2))
                return 0 if not failures and remaining == 0 else 2
        protected_refs: dict[Path, list[str]] = {}
        for protected_db in args.protect_database:
            with open_db(protected_db.resolve(), False) as protected:
                for path, owners in references(protected).items():
                    protected_refs.setdefault(path, []).extend(
                        f"protected:{digest(str(protected_db.resolve()))}:{owner}" for owner in owners)
        with open_db(args.database.resolve(), args.execute) as conn:
            rows, fingerprint = inventory(conn, root, protected_refs)
            if not args.execute:
                roots = sorted({str(Path(r[0]).absolute().parent) for r in conn.execute(
                    "SELECT file_path FROM audio_assets WHERE consent_stored=0 AND file_path != ''")})
                root_entries = []
                associated_unreferenced = []
                if root is not None:
                    root_entries = [entry for entry in root.iterdir() if entry.is_file()]
                    known = set(references(conn))
                    stems = {Path(r[0]).stem for r in conn.execute(
                        "SELECT file_path FROM audio_assets WHERE consent_stored=0 AND file_path != ''")}
                    associated_unreferenced = [digest(str(entry.resolve())) for entry in root_entries
                        if entry.resolve() not in known and any(entry.stem.startswith(stem + "_") for stem in stems)]
                print(json.dumps({"mode": "dry-run", "database_ref": digest(str(args.database.resolve())),
                    "storage_root_ref": digest(str(root)) if root else None, "fingerprint": fingerprint,
                    **({"candidate_parent_directories": roots} if args.show_roots else {}),
                    "storage_root_file_count": len(root_entries) if root else None,
                    "unreferenced_name_related_candidates": associated_unreferenced,
                    "records": rows, "record_count": len(rows),
                    "file_count": sum(len(r["files"]) for r in rows)}, indent=2))
                return 0
            expected_ids = {int(x) for x in args.ids.split(",")}
            if fingerprint != args.fingerprint or {r["audio_id"] for r in rows} != expected_ids:
                raise ValueError("Dry-run target changed before backup")
            backup = args.backup.resolve(strict=False)
            if backup.exists() or backup == args.database.resolve() or not backup.parent.is_dir():
                raise ValueError("Backup path must be a new file in an existing directory")
            descriptor = os.open(backup, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
            with sqlite3.connect(backup) as destination:
                conn.backup(destination)
                if destination.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("Database-only backup failed integrity check")
            result = execute(conn, root, args.fingerprint, expected_ids, protected_refs)
            print(json.dumps({"mode": "execute", **result}, indent=2))
            return 0 if result["verified"] else 2
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(json.dumps({"error": type(exc).__name__}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
