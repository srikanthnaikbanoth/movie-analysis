"""Centralised SQLAlchemy session/engine helpers shared by API, Airflow, and scripts."""

from __future__ import annotations

import os
from contextlib import contextmanager
from functools import lru_cache
from typing import Generator
from urllib.parse import quote_plus

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

Base = declarative_base()


def _env(name: str, default: str) -> str:
    """Read prediction DB env vars with sensible fallbacks."""

    return os.getenv(f"PREDICTIONS_{name}", os.getenv(f"POSTGRES_{name}", default))


def build_sync_url() -> str:
    user = _env("USER", "airflow")
    password = quote_plus(_env("PASSWORD", "airflow"))
    host = _env("HOST", "postgres_db")
    port = _env("PORT", "5433")
    dbname = _env("DB", "predictions")
    return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{dbname}"


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_engine(build_sync_url(), pool_pre_ping=True, future=True)


SessionLocal = sessionmaker(bind=get_engine(), expire_on_commit=False, class_=Session)


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Provide a transactional scope for SQLAlchemy work."""

    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
