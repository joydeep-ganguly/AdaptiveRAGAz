#### Add short term memory

"""
LangGraph short-term memory (the conversation state of each thread).

Default: a SQLite file (SqliteSaver over checkpoints.db).
Scale profile (DATABASE_URL set to Postgres): PostgresSaver on a connection pool,
so many API and worker processes share one store.
"""

import atexit
import sqlite3
from functools import lru_cache

from app.config import get_settings


def _sqlite_checkpointer(checkpoint_path):
    from langgraph.checkpoint.sqlite import SqliteSaver

    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(checkpoint_path), check_same_thread=False)
    return SqliteSaver(conn)


def _postgres_checkpointer(dsn: str, max_connections: int):
    # Imported here so the small setup never needs the Postgres packages.
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(
        conninfo=dsn,
        max_size=max_connections,
        # The settings LangGraph's Postgres saver needs on every connection.
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        open=True,
    )
    atexit.register(pool.close)  # stop the pool's threads cleanly when the process ends
    return PostgresSaver(pool)


@lru_cache
def get_checkpointer():
    settings = get_settings()
    if settings.uses_postgres:
        return _postgres_checkpointer(settings.postgres_dsn, settings.db_pool_size + settings.db_max_overflow)
    return _sqlite_checkpointer(settings.resolved_checkpoint_db_path)