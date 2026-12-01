from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

settings = get_settings()


def build_engine_options(url: str, pool_size: int, max_overflow: int) -> dict:
    if url.startswith("sqlite"):
        # SQLite + FastAPI: requests can be served on different threads than the
        # one that created the connection, so the default same-thread check must
        # be disabled. Safe here because each request gets its own Session.
        return {"connect_args": {"check_same_thread": False}}
    # Postgres: keep a pool of connections, and test each one before use so a
    # connection dropped by the server or a restart does not fail a request.
    return {"pool_size": pool_size, "max_overflow": max_overflow, "pool_pre_ping": True}


engine = create_engine(
    settings.sqlalchemy_database_url,
    **build_engine_options(settings.sqlalchemy_database_url, settings.db_pool_size, settings.db_max_overflow),
)

if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
        """SQLite ignores FOREIGN KEY / ON DELETE CASCADE unless this is set per-connection."""
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db_session() -> Session:
    """
    Yields a session and guarantees it's closed afterwards. FastAPI's
    `deps.py` (point 8) will wrap this in a `Depends()`; kept here too so
    scripts/tests can use it directly without touching the API layer.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()