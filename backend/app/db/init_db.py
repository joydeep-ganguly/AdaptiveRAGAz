"""
Creates every table declared in db/models.py inside app.db.

Run once (and again any time a model changes) from inside backend/:

    python -m app.db.init_db

With DATABASE_URL set to Postgres it also creates LangGraph's checkpoint tables.
That is done here, once, so that several API and worker processes starting at the
same time do not race to create them.
"""

from app.config import get_settings
from app.db.models import Base
from app.db.session import engine


def init_db() -> None:
    settings = get_settings()
    settings.ensure_storage_dirs()  # makes sure storage/sqlite/ exists before SQLite creates the file
    Base.metadata.create_all(bind=engine)
    if settings.uses_postgres:
        from app.agent.checkpointer import get_checkpointer

        saver = get_checkpointer()
        saver.setup()
        saver.conn.close()  # release the pool's threads so this script exits cleanly
        print("Initialized Postgres (app tables and LangGraph checkpoint tables)")
    else:
        print(f"Initialized {settings.resolved_app_db_path}")


if __name__ == "__main__":
    init_db()