"""Shared test setup. Tests run on finance_test_db, never on the real finance_db."""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import make_url

BACKEND_DIR = Path(__file__).resolve().parent.parent
TEST_DATABASE = "finance_test_db"

# This must happen before anything from app is imported, because app/config.py
# reads DATABASE_URL on import and keeps a value that is already set.
real_url = make_url(dotenv_values(BACKEND_DIR / ".env")["DATABASE_URL"])
os.environ["DATABASE_URL"] = real_url.set(database=TEST_DATABASE).render_as_string(
    hide_password=False
)
os.environ["COOKIE_SECURE"] = "false"

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

assert engine.url.database == TEST_DATABASE


@pytest.fixture(scope="session")
def tables():
    """Create the tables once per run, using the real migrations."""
    command.upgrade(Config(BACKEND_DIR / "alembic.ini"), "head")


@pytest.fixture
def db(tables):
    """A database session. All rows are deleted when the test ends."""
    with SessionLocal() as session:
        yield session
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())


@pytest.fixture
def client(db):
    """A pretend browser that remembers cookies."""
    with TestClient(app) as test_client:
        yield test_client
