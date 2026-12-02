"""SQLAlchemy database engine and session management supporting MySQL and local SQLite."""

from __future__ import annotations

from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    url = settings.DATABASE_URL
    connect_args = {}
    engine_kwargs = {"pool_pre_ping": True}

    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        connect_args["timeout"] = 30
    elif url.startswith("mysql"):
        engine_kwargs["pool_recycle"] = 280
        engine_kwargs["pool_size"] = 10
        engine_kwargs["max_overflow"] = 20
        if settings.DATABASE_SSL_CA:
            connect_args["ssl"] = {"ca": settings.DATABASE_SSL_CA}
        elif "tidbcloud" in url or "aivencloud" in url or "ssl=true" in url.lower():
            connect_args["ssl"] = {"ssl_mode": "REQUIRED"}

    engine = create_engine(url, connect_args=connect_args, **engine_kwargs)

    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
