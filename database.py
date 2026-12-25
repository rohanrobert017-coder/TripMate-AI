"""
TripMate AI - PostgreSQL Database Configuration & Session Management

Uses SQLAlchemy 2.x with psycopg (v3) and loads DATABASE_URL from .env using
python-dotenv. Passwords and credentials are NEVER logged or printed.
"""

from collections.abc import Generator
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Load environment variables from project root .env (if present)
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Base(DeclarativeBase):
    """Base class for future SQLAlchemy ORM models."""


def is_database_url_configured(database_url: str | None = None) -> bool:
    """Return True if DATABASE_URL is present and not a placeholder value."""
    url = os.getenv("DATABASE_URL", "") if database_url is None else database_url
    cleaned = url.strip()
    if not cleaned:
        return False
    lowered = cleaned.lower()
    placeholders = (
        "your-postgres-password",
        "your_password",
        "replace-with-",
        "your-password",
    )
    return not any(marker in lowered for marker in placeholders)


def normalize_database_url(database_url: str) -> str:
    """
    Ensure standard PostgreSQL URLs use the installed psycopg v3 driver.
    Example: postgresql://... -> postgresql+psycopg://...
    """
    cleaned = database_url.strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://") :]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
    return cleaned


def mask_database_url(database_url: str | None) -> str:
    """Return a safe display string with any password replaced by '***'."""
    if not database_url:
        return "(not set)"
    try:
        parsed = make_url(normalize_database_url(database_url))
        return parsed.render_as_string(hide_password=True)
    except (ArgumentError, ValueError):
        return "(invalid DATABASE_URL format)"


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy Engine for the given (or configured) DATABASE_URL."""
    raw_url = os.getenv("DATABASE_URL", "") if database_url is None else database_url
    if not is_database_url_configured(raw_url):
        raise ValueError(
            "DATABASE_URL is not configured. Copy .env.example to .env and "
            "set your PostgreSQL connection string."
        )

    normalized_url = normalize_database_url(raw_url)
    engine_kwargs: dict[str, Any] = {"pool_pre_ping": True}
    if normalized_url.startswith("postgresql"):
        engine_kwargs["connect_args"] = {"connect_timeout": 5}

    return create_engine(normalized_url, **engine_kwargs)


def _init_default_engine() -> tuple[Engine | None, sessionmaker[Session] | None]:
    """Initialize module-level engine/SessionLocal only when DATABASE_URL is valid."""
    raw_url = os.getenv("DATABASE_URL", "")
    if not is_database_url_configured(raw_url):
        return None, None
    try:
        eng = create_db_engine(raw_url)
        factory = sessionmaker(bind=eng, autocommit=False, autoflush=False)
        return eng, factory
    except (ArgumentError, ValueError):
        return None, None


engine, SessionLocal = _init_default_engine()


def get_db() -> Generator[Session, None, None]:
    """
    Yield a SQLAlchemy database session and always close it afterward.
    Suitable for FastAPI Depends(get_db) or manual `with next(get_db())` usage.
    """
    if SessionLocal is None:
        raise RuntimeError(
            "Database session is not initialized. Configure DATABASE_URL in .env first."
        )
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _sanitize_error(error: Exception, raw_url: str) -> str:
    """Ensure accidental passwords or full DSNs never leak in error messages."""
    message = str(error).splitlines()[0] if str(error) else error.__class__.__name__
    try:
        parsed = make_url(normalize_database_url(raw_url))
        if parsed.password:
            message = message.replace(parsed.password, "***")
    except Exception:
        pass
    return message


def check_database_connection(database_url: str | None = None) -> dict[str, Any]:
    """
    Verify connectivity to PostgreSQL using `SELECT 1` and `SELECT version()`.
    Never exposes passwords in its return value.
    """
    raw_url = os.getenv("DATABASE_URL", "") if database_url is None else database_url
    masked = mask_database_url(raw_url)

    if not is_database_url_configured(raw_url):
        return {
            "configured": False,
            "connected": False,
            "masked_url": masked,
            "database": None,
            "version": None,
            "error": (
                "DATABASE_URL is not configured yet. Copy .env.example to .env "
                "and replace the placeholder password with your PostgreSQL password."
            ),
        }

    temp_engine: Engine | None = None
    try:
        parsed = make_url(normalize_database_url(raw_url))
        use_existing = database_url is None and engine is not None
        active_engine = engine if use_existing else create_db_engine(raw_url)
        if not use_existing:
            temp_engine = active_engine

        with active_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            version_str = None
            if active_engine.dialect.name == "postgresql":
                version_str = conn.execute(text("SELECT version()")).scalar()
            elif active_engine.dialect.name == "sqlite":
                version_str = conn.execute(text("SELECT sqlite_version()")).scalar()

        return {
            "configured": True,
            "connected": True,
            "masked_url": masked,
            "database": parsed.database,
            "version": version_str,
            "error": None,
        }
    except (SQLAlchemyError, ArgumentError, ValueError, OSError) as exc:
        return {
            "configured": True,
            "connected": False,
            "masked_url": masked,
            "database": None,
            "version": None,
            "error": _sanitize_error(exc, raw_url),
        }
    finally:
        if temp_engine is not None:
            temp_engine.dispose()
