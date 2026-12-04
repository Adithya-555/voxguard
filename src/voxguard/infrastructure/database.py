"""Database engine and session management."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from voxguard.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""


def build_database_url() -> str:
    """Return the configured database URL."""
    return get_settings().database_url


DATABASE_URL = build_database_url()

connect_args = (
    {"check_same_thread": False}
    if DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Provide a database session and always close it."""
    session = SessionLocal()

    try:
        yield session
    finally:
        session.close()


def initialize_database() -> None:
    """Create database tables registered with the declarative base."""
    Base.metadata.create_all(bind=engine)
