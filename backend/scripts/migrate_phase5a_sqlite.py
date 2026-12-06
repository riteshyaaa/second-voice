"""Explicit additive upgrade for existing Phase 4A SQLite databases.

Stop the application and make a private backup before running:
  python scripts/migrate_phase5a_sqlite.py --database <existing-private.db>
PostgreSQL uses the ordinary Alembic upgrade head path instead.
No database is selected implicitly; no user data is printed.
"""
import argparse
import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import URL

ADDED = {
    "user_preferences": {"use_personalization", "cloud_personalization"},
    "calibration_clips": {"reference_text", "language", "checksum", "reference_confirmed_at",
                          "training_consent", "consent_updated_at"},
}


def migration_module():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0016_phase5a_context_calibration.py"
    spec = importlib.util.spec_from_file_location("phase5a_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def upgrade(path: Path):
    path = path.resolve(strict=True)
    engine = create_engine(URL.create("sqlite", database=str(path)))
    try:
        with engine.connect() as conn:
            found = {table: {c["name"] for c in inspect(conn).get_columns(table)} for table in ADDED}
            present = {table: cols & found[table] for table, cols in ADDED.items()}
            if all(present[t] == cols for t, cols in ADDED.items()):
                return "already upgraded"
            if any(present.values()):
                raise RuntimeError("Partial schema detected; restore or review before migrating")
            # SQLite legacy transaction mode does not begin for DDL automatically.
            conn.commit()
            conn.exec_driver_sql("BEGIN IMMEDIATE")
            try:
                with Operations.context(MigrationContext.configure(conn)):
                    migration_module().upgrade()
                conn.commit()
            except BaseException:
                conn.rollback()
                raise
        return "upgraded; historical calibration remains unconfirmed with training consent off"
    finally:
        engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path)
    args = parser.parse_args()
    print(upgrade(args.database))
