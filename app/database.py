"""Database setup: engine, session factory and base model.

Default database is a local SQLite file (zero setup, perfect for a demo).
To switch to PostgreSQL, set the DATABASE_URL environment variable, e.g.:

    export DATABASE_URL="postgresql+psycopg2://user:password@localhost:5432/prices"

No code change is needed — SQLAlchemy reads the URL from the environment.
The only SQLite-specific bit is ``connect_args={"check_same_thread": False}``,
which is only applied when the URL points to SQLite.
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Read from the environment so the same code runs against SQLite locally
# and PostgreSQL in production / Docker. Never hard-code credentials here.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./prices.db")

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    # SQLite only allows one thread per connection by default; FastAPI
    # serves requests on multiple threads, so this flag is required.
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

# One session per request (see get_db in main.py); autocommit/autofush off
# so every write is explicit and easy to reason about.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency: yields a session, closes it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
