"""Step 8a: get_checkpointer() picks SQLite or Postgres from the settings."""

from types import SimpleNamespace
from pathlib import Path

import pytest

from app.agent import checkpointer as cp


@pytest.fixture(autouse=True)
def fresh_cache():
    cp.get_checkpointer.cache_clear()
    yield
    cp.get_checkpointer.cache_clear()


def fake_settings(**kw):
    base = dict(
        uses_postgres=False,
        postgres_dsn="postgresql://u:p@db/app",
        db_pool_size=5,
        db_max_overflow=10,
        resolved_checkpoint_db_path=Path("unused.db"),
    )
    base.update(kw)
    return SimpleNamespace(**base)


def test_sqlite_is_used_when_postgres_is_not_configured(monkeypatch):
    calls = {}
    monkeypatch.setattr(cp, "get_settings", lambda: fake_settings())
    monkeypatch.setattr(cp, "_sqlite_checkpointer", lambda path: calls.setdefault("sqlite", path) or "sqlite-saver")
    monkeypatch.setattr(cp, "_postgres_checkpointer", lambda *a: pytest.fail("Postgres must not be touched"))
    cp.get_checkpointer()
    assert calls["sqlite"] == Path("unused.db")


def test_postgres_is_used_with_a_pool_sized_from_the_settings(monkeypatch):
    calls = {}
    monkeypatch.setattr(cp, "get_settings", lambda: fake_settings(uses_postgres=True, db_pool_size=4, db_max_overflow=6))
    monkeypatch.setattr(cp, "_postgres_checkpointer", lambda dsn, n: calls.update(dsn=dsn, n=n) or "pg-saver")
    monkeypatch.setattr(cp, "_sqlite_checkpointer", lambda path: pytest.fail("SQLite must not be touched"))
    assert cp.get_checkpointer() == "pg-saver"
    assert calls == {"dsn": "postgresql://u:p@db/app", "n": 10}


def test_the_checkpointer_is_created_once(monkeypatch):
    made = []
    monkeypatch.setattr(cp, "get_settings", lambda: fake_settings())
    monkeypatch.setattr(cp, "_sqlite_checkpointer", lambda path: made.append(path) or object())
    assert cp.get_checkpointer() is cp.get_checkpointer()
    assert len(made) == 1