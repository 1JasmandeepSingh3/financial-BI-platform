"""Creates the engine: the one object that manages connections to MySQL."""

from sqlalchemy import create_engine

from app.config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
