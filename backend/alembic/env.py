"""Alembic env — imports Base metadata from the app (single source of truth)."""
from logging.config import fileConfig

from alembic import context
from app.core.database import Base
import app.models  # noqa: F401

config = context.config
if not config.attributes.get("startup_url"):
    fileConfig(config.config_file_name, disable_existing_loggers=False)
target_metadata = Base.metadata

# Phase 12: DATABASE_URL env wins over the ini default; `-x url=...` wins
# over both (scratch-database verification). Unset → ini default unchanged.
import os as _os

_override = config.attributes.get("startup_url") or _os.getenv("DATABASE_URL")
for _opt in (getattr(config.cmd_opts, "x", None) or []):
    if _opt.startswith("url="):
        _override = _opt[4:]
if _override:
    config.set_main_option("sqlalchemy.url", _override.replace("%", "%%"))


def run_migrations_offline():
    context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata, literal_binds=True,
                      compare_server_default=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    from sqlalchemy import engine_from_config

    engine = engine_from_config(config.get_section(config.config_ini_section), prefix="sqlalchemy.")
    with engine.connect() as connection:
        sqlite = connection.dialect.name == "sqlite"
        if sqlite:
            # Explicit BEGIN keeps batch DDL and the revision marker atomic.
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        metadata = target_metadata
        if connection.dialect.name == "postgresql":
            import sqlalchemy as sa
            metadata = sa.MetaData()
            for table in target_metadata.tables.values():
                table.to_metadata(metadata)
            jobs = metadata.tables["adaptation_jobs"]
            for column in ("dispatch_at", "lease_until"):
                jobs.append_column(sa.Column(column, sa.DateTime(timezone=True)))
            sa.Index("sv_dispatch", jobs.c.dispatch_at, postgresql_where=jobs.c.status == "queued")
            state = sa.Table("sv_coord", metadata,
                sa.Column("scope", sa.String(32), primary_key=True),
                sa.Column("token", sa.String(64), primary_key=True),
                sa.Column("owner", sa.BigInteger), sa.Column("binding", sa.String(64)),
                sa.Column("expires", sa.DateTime(timezone=True), nullable=False))
            sa.Index("sv_expiry", state.c.scope, state.c.expires)
        context.configure(connection=connection, target_metadata=metadata,
                          compare_server_default=True)
        with context.begin_transaction():
            context.run_migrations()
        if sqlite:
            if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
                raise RuntimeError("Migration left invalid references")
            connection.commit()


run_migrations_offline() if context.is_offline_mode() else run_migrations_online()
