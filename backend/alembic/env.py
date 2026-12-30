"""Alembic runs this file on every command. It connects Alembic to our app."""

from logging.config import fileConfig

from alembic import context

from app import models  # noqa: F401  (importing it registers the tables on Base)
from app.db import Base, engine

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

if context.is_offline_mode():
    raise SystemExit("Offline mode (--sql) is not set up for this project.")

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
