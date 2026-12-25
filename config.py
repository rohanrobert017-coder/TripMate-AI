"""
TripMate AI - Centralized Application Configuration

Loads settings from environment variables (and a local .env file if present)
and organizes them into beginner-friendly configuration classes.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Project root folder: C:\Users\tania\Downloads\TripMate AI
BASE_DIR = Path(__file__).resolve().parent

# Load variables from .env in the project root (if the file exists)
load_dotenv(BASE_DIR / ".env")


def _str_to_bool(value: str | None, default: bool = False) -> bool:
    """Safely convert environment variable text like 'true'/'1' to a boolean."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _is_configured(value: str | None) -> bool:
    """Return True if an API key is set and not a placeholder from .env.example."""
    if not value:
        return False
    lowered = value.strip().lower()
    return not (lowered.startswith("your-") or lowered.startswith("replace-with-"))


class BaseConfig:
    """Shared default settings inherited by all environments."""

    # Application Identity
    APP_NAME = "TripMate AI"
    APP_VERSION = "0.1.0"
    APP_TAGLINE = "Intelligent Multi-Agent Travel Planning and Recommendation System"

    # Security & Flask Core
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-change-in-env")
    DEBUG = False
    TESTING = False
    JSON_SORT_KEYS = False

    # Server Settings
    HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    PORT = int(os.getenv("FLASK_PORT", "5000"))

    # CORS Origins (converted from comma-separated string into a list)
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://127.0.0.1:5000,http://localhost:5000"
        ).split(",")
        if origin.strip()
    ]

    # Directory Paths
    BASE_DIR = BASE_DIR
    DATA_DIR = BASE_DIR / os.getenv("DATA_DIR", "data")
    MODELS_DIR = BASE_DIR / os.getenv("MODELS_DIR", "models")

    # Database Configuration (PostgreSQL via SQLAlchemy)
    DATABASE_URL = os.getenv("DATABASE_URL", "")

    # Optional External API Keys (used by future agents)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
    GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")

    # Default Travel Planning Parameters
    DEFAULT_CURRENCY = os.getenv("DEFAULT_CURRENCY", "USD")
    DEFAULT_TRIP_DAYS = int(os.getenv("DEFAULT_TRIP_DAYS", "3"))
    MAX_RECOMMENDATIONS = int(os.getenv("MAX_RECOMMENDATIONS", "10"))

    @classmethod
    def get_integration_status(cls) -> dict[str, bool]:
        """Return safe True/False flags showing which optional API keys are set."""
        return {
            "postgresql_db": _is_configured(cls.DATABASE_URL),
            "openai_api": _is_configured(cls.OPENAI_API_KEY),
            "gemini_api": _is_configured(cls.GEMINI_API_KEY),
            "openweather_api": _is_configured(cls.OPENWEATHER_API_KEY),
            "google_maps_api": _is_configured(cls.GOOGLE_MAPS_API_KEY),
        }


class DevelopmentConfig(BaseConfig):
    """Settings used during local development."""

    ENV_NAME = "development"
    DEBUG = _str_to_bool(os.getenv("FLASK_DEBUG"), default=True)


class TestingConfig(BaseConfig):
    """Settings used when running automated tests."""

    ENV_NAME = "testing"
    TESTING = True
    DEBUG = False


class ProductionConfig(BaseConfig):
    """Settings used for live deployment."""

    ENV_NAME = "production"
    DEBUG = False


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None) -> type[BaseConfig]:
    """Select the configuration class matching FLASK_ENV (defaults to development)."""
    selected = (env_name or os.getenv("FLASK_ENV", "development")).strip().lower()
    return CONFIG_MAP.get(selected, DevelopmentConfig)
