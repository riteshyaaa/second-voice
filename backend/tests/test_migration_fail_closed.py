"""PostgreSQL startup must never stamp or create tables after a failed migration."""
import pytest

from app.core import database


def test_postgres_migration_failure_does_not_create_or_stamp(monkeypatch):
    from alembic import command

    monkeypatch.setattr(database.settings, "DATABASE_URL", "postgresql+psycopg2://unreachable/test")
    monkeypatch.setattr(database, "_alembic_ini", lambda: "alembic.ini")

    def failed_upgrade(*_args, **_kwargs):
        raise RuntimeError("migration failed")

    def forbidden(*_args, **_kwargs):
        raise AssertionError("fallback must not run")

    monkeypatch.setattr(command, "upgrade", failed_upgrade)
    monkeypatch.setattr(command, "stamp", forbidden)
    monkeypatch.setattr(database.Base.metadata, "create_all", forbidden)
    with pytest.raises(RuntimeError, match="migration failed"):
        database.init_db()


def test_postgres_requires_alembic_config(monkeypatch):
    monkeypatch.setattr(database.settings, "DATABASE_URL", "postgresql+psycopg2://unreachable/test")
    monkeypatch.setattr(database, "_alembic_ini", lambda: None)
    with pytest.raises(RuntimeError, match="alembic.ini not found"):
        database.init_db()
