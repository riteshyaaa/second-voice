"""Existing SQLite Phase 5A to 5B additive path, using a disposable database."""
import importlib.util
from pathlib import Path

from sqlalchemy import create_engine, inspect

from app import models  # noqa: F401
from app.core.database import Base


def test_existing_sqlite_upgrade_and_idempotence(tmp_path):
    path = tmp_path / "existing.db"
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    tables = [table for table in Base.metadata.sorted_tables if not table.name.startswith("adaptation_")]
    Base.metadata.create_all(engine, tables=tables)
    engine.dispose()
    script = Path(__file__).resolve().parents[1] / "scripts/migrate_phase5b_sqlite.py"
    spec = importlib.util.spec_from_file_location("migrate_phase5b_sqlite", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.upgrade(path).startswith("upgraded")
    assert module.upgrade(path) == "already upgraded"
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    try:
        names = set(inspect(engine).get_table_names())
        assert {"adaptation_datasets", "adaptation_jobs", "adaptation_models"} <= names
        indexes = {index["name"] for index in inspect(engine).get_indexes("adaptation_jobs")}
        assert "uq_adaptation_one_running" in indexes
    finally:
        engine.dispose()
