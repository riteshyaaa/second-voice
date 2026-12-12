"""Explicit additive Phase 9 migration for an existing private SQLite database.

Stop the application and make a private backup first. PostgreSQL uses Alembic.
No database path is selected implicitly and no user data is printed.
"""
import argparse
import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import URL

def upgrade(path: Path):
    path = path.resolve(strict=True)
    engine = create_engine(URL.create("sqlite", database=str(path)))
    try:
        with engine.connect() as conn:
            inspector = inspect(conn)
            columns = {(table, col["name"]) for table in ("user_preferences", "confirmation_events")
                       for col in inspector.get_columns(table)}
            required = {("user_preferences", "tts_speed"), ("confirmation_events", "approved_message_id")}
            if not required <= columns:
                raise RuntimeError("Missing base speech tables")
            added = {("user_preferences", name) for name in ("tts_volume", "tts_pitch", "tts_provider")}
            added.add(("confirmation_events", "binding"))
            if added <= columns:
                return "already upgraded"
            if added & columns:
                raise RuntimeError("Partial speech migration detected")
            module_path = Path(__file__).resolve().parents[1] / "alembic/versions/0018_speech.py"
            spec = importlib.util.spec_from_file_location("speech_migration", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            conn.commit()
            conn.exec_driver_sql("BEGIN IMMEDIATE")
            try:
                with Operations.context(MigrationContext.configure(conn)):
                    module.upgrade()
                conn.commit()
            except BaseException:
                conn.rollback()
                raise
        return "upgraded; legacy messages require new confirmation"
    finally:
        engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path)
    args = parser.parse_args()
    print(upgrade(args.database))
