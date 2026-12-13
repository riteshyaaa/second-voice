"""Explicit additive Phase 5B migration for an existing private SQLite database.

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

TABLES = {"adaptation_datasets", "adaptation_jobs", "adaptation_models"}


def upgrade(path: Path):
    path = path.resolve(strict=True)
    engine = create_engine(URL.create("sqlite", database=str(path)))
    try:
        with engine.connect() as conn:
            inspector = inspect(conn)
            existing = set(inspector.get_table_names())
            if "calibration_clips" not in existing or "training_consent" not in {
                    col["name"] for col in inspector.get_columns("calibration_clips")}:
                raise RuntimeError("Phase 5A calibration schema is required")
            found = TABLES & existing
            if found == TABLES:
                return "already upgraded"
            if found:
                raise RuntimeError("Partial Phase 5B schema detected; review before migrating")
            module_path = Path(__file__).resolve().parents[1] / "alembic/versions/0017_phase5b_adaptation.py"
            spec = importlib.util.spec_from_file_location("phase5b_migration", module_path)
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
        return "upgraded; Phase 5B tables contain no historical training grants"
    finally:
        engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path)
    args = parser.parse_args()
    print(upgrade(args.database))
