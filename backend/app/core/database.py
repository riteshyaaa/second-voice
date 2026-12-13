"""SQLAlchemy session + table creation (Alembic migration mirrors this schema)."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


def _engine():
    url = settings.DATABASE_URL
    kwargs: dict = dict(pool_pre_ping=True, pool_size=6, max_overflow=2, pool_timeout=2,
                        connect_args=dict(connect_timeout=3, options="-c lock_timeout=1500 -c statement_timeout=10000"))
    if url.startswith("sqlite"):
        kwargs = {"connect_args": {"check_same_thread": False}}
        path = url.replace("sqlite:///", "")
        if path and path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    from sqlalchemy import event
    import time
    from .telemetry import observe

    db = create_engine(url, hide_parameters=True, **kwargs)

    @event.listens_for(db, "before_cursor_execute")
    def before(conn, cursor, statement, parameters, context, many):
        context.sv_begin = time.perf_counter()

    @event.listens_for(db, "after_cursor_execute")
    def after(conn, cursor, statement, parameters, context, many):
        observe("query", "ok", time.perf_counter()-context.sv_begin)

    @event.listens_for(db, "handle_error")
    def error(context):
        observe("query", "unavailable" if context.is_disconnect else "failed", event=True)

    return db


engine = _engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def _alembic_ini() -> str | None:
    import app as _app

    ini = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(_app.__file__)), "..", "alembic.ini"))
    return ini if os.path.exists(ini) else None


def init_db(*, migrate: bool = False) -> None:
    """Migrate PostgreSQL on startup; fail rather than conceal migration errors.

    Manage fresh SQLite databases through the same revision chain.
    """
    import logging as _logging

    log = _logging.getLogger("secondvoice")
    from app import models  # noqa: F401  (register tables)

    from sqlalchemy import inspect
    if not settings.DATABASE_URL:
        raise RuntimeError("DATABASE_URL required")
    if settings.DATABASE_URL.startswith("sqlite"):
        tables = set(inspect(engine).get_table_names())
        if tables and "alembic_version" not in tables:
            # Historical unversioned databases require explicit owner migration.
            for table in Base.metadata.sorted_tables:
                if table.name not in tables or set(table.columns.keys()) - {
                        col["name"] for col in inspect(engine).get_columns(table.name)}:
                    raise RuntimeError("Incomplete legacy SQLite schema. Back up and migrate a copy before startup.")
            return
    from alembic import command
    from alembic.config import Config

    ini = _alembic_ini()
    if ini is None:
        raise RuntimeError("alembic.ini not found; startup requires migrations")
    config = Config(ini)
    config.attributes["startup_url"] = settings.DATABASE_URL
    if engine.dialect.name == "postgresql":
        from alembic.runtime.migration import MigrationContext
        from alembic.script import ScriptDirectory
        from sqlalchemy import text

        with engine.begin() as conn:
            if migrate or settings.APP_ENV != "production":
                if not conn.scalar(text("SELECT pg_try_advisory_xact_lock(180025)")):
                    raise RuntimeError("Migration already running")
                command.upgrade(config, "head")
            expected = ScriptDirectory.from_config(config).get_current_head()
            if MigrationContext.configure(conn).get_current_revision() != expected:
                raise RuntimeError("Incompatible schema. Run the coordinated migration job.")
        return
    command.upgrade(config, "head")
    log.info("alembic upgrade head ok")
    return
