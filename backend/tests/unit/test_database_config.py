"""Step 8a: the data layer can run on SQLite (default) or Postgres (DATABASE_URL)."""

import pytest

from app.config import Settings
from app.db.session import build_engine_options


def make_settings(**overrides) -> Settings:
    # Ignore the developer's own .env so these tests do not depend on it. The three
    # required keys are given dummy values because they normally come from .env.
    return Settings(
        _env_file=None,
        google_api_key="test",
        e2b_api_key="test",
        jwt_secret_key="test",
        **overrides,
    )

def test_sqlite_is_the_default_when_database_url_is_not_set():
    s = make_settings()
    assert s.database_url is None
    assert not s.uses_postgres
    assert s.sqlalchemy_database_url.startswith("sqlite:///")


def test_blank_database_url_means_not_set():
    s = make_settings(database_url="")
    assert s.database_url is None
    assert not s.uses_postgres
    assert s.sqlalchemy_database_url.startswith("sqlite:///")


def test_plain_postgresql_url_gets_the_psycopg_driver():
    s = make_settings(database_url="postgresql://u:p@db:5432/app")
    assert s.database_url == "postgresql+psycopg://u:p@db:5432/app"
    assert s.sqlalchemy_database_url == "postgresql+psycopg://u:p@db:5432/app"
    assert s.uses_postgres


def test_psycopg_url_is_kept_as_it_is():
    s = make_settings(database_url="postgresql+psycopg://u:p@db:5432/app")
    assert s.database_url == "postgresql+psycopg://u:p@db:5432/app"


def test_postgres_dsn_is_the_plain_form_for_psycopg_and_langgraph():
    s = make_settings(database_url="postgresql+psycopg://u:p@db:5432/app")
    assert s.postgres_dsn == "postgresql://u:p@db:5432/app"


def test_sqlite_engine_options_disable_the_same_thread_check():
    opts = build_engine_options("sqlite:///x.db", pool_size=5, max_overflow=10)
    assert opts == {"connect_args": {"check_same_thread": False}}


def test_postgres_engine_options_use_a_checked_pool():
    opts = build_engine_options("postgresql+psycopg://u:p@db/app", pool_size=7, max_overflow=3)
    assert opts == {"pool_size": 7, "max_overflow": 3, "pool_pre_ping": True}