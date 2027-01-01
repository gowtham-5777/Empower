import os

from fastapi import Request
from sqlalchemy.pool import NullPool
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings


def make_engine(url: str):
    options = (
        {"poolclass": NullPool}
        if os.getenv("VERCEL")
        else {"pool_pre_ping": True, "pool_recycle": 300}
    )
    if url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
    engine = create_engine(url, **options)
    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

    return engine


engine = make_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db(request: Request):
    with SessionLocal() as session:
        session.info["request"] = request
        yield session
