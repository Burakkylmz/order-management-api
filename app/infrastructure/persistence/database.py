from pathlib import Path

from sqlalchemy import Connection, Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry

from app.infrastructure.configuration.settings import DatabaseSettings

# Execution option that selects how a transaction starts. ``IMMEDIATE`` takes
# the write lock at once (DEC-061). The default ``DEFERRED`` is a read transaction.
BEGIN_MODE_OPTION = "sqlite_begin_mode"
_BEGIN_MODES = frozenset({"DEFERRED", "IMMEDIATE"})


def create_db_engine(settings: DatabaseSettings) -> Engine:
    """Create a synchronous SQLite engine.

    Every new connection enforces foreign keys and waits for locks up to the
    busy timeout. pysqlite's implicit BEGIN is disabled and every transaction
    starts with an explicit ``BEGIN`` or ``BEGIN IMMEDIATE`` (SQLAlchemy's
    documented recipe for pysqlite). The same engine is used by migrations. The
    folder of a database file is created when missing.
    """
    url = make_url(settings.url)
    if url.database and url.database != ":memory:":
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)

    # ``hide_parameters`` keeps bound values (such as an email address) out of
    # SQLAlchemy error messages and logs. The SQL text itself is still shown.
    engine = create_engine(url, echo=settings.echo, hide_parameters=True)
    busy_timeout_ms = int(settings.busy_timeout_ms)

    @event.listens_for(engine, "connect")
    def _configure_connection(
        dbapi_connection: DBAPIConnection, _record: ConnectionPoolEntry
    ) -> None:
        # Stop pysqlite from emitting its own BEGIN. SQLAlchemy emits it instead.
        dbapi_connection.isolation_level = None
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.execute(f"PRAGMA busy_timeout = {busy_timeout_ms}")
        finally:
            cursor.close()

    @event.listens_for(engine, "begin")
    def _begin(connection: Connection) -> None:
        mode = connection.get_execution_options().get(BEGIN_MODE_OPTION, "DEFERRED")
        if mode not in _BEGIN_MODES:
            raise ValueError(f"Unsupported SQLite begin mode: {mode!r}")
        connection.exec_driver_sql(f"BEGIN {mode}")

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Return a factory for Sessions. Commits are explicit, never automatic."""
    return sessionmaker(bind=engine, expire_on_commit=False)
