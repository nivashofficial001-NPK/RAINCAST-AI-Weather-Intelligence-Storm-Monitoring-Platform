"""SQLAlchemy engine, declarative base, and session management."""

from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Shared declarative base for all RAINCAST ORM models."""


def _build_engine():
    settings = get_settings()
    connect_args = {"check_same_thread": False} if settings.is_sqlite else {}
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        connect_args=connect_args,
        future=True,
    )
    if settings.is_sqlite:
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()
    return engine


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_health() -> dict[str, object]:
    """Ping database and return status summary."""
    settings = get_settings()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "status": "CONNECTED",
            "dialect": engine.dialect.name,
            "is_sqlite_dev_fallback": settings.is_sqlite,
        }
    except Exception as exc:
        return {
            "status": "UNAVAILABLE",
            "dialect": engine.dialect.name,
            "error": str(exc)[:200],
        }


def init_db() -> None:
    """Create tables if not present (convenience for SQLite local dev/tests)."""
    import app.models.weather  # noqa: F401

    Base.metadata.create_all(bind=engine)
