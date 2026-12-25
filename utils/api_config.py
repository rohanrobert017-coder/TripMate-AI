"""
TripMate AI - Safe External API Credential Validation

Loads GEMINI_API_KEY and OPENWEATHER_API_KEY from .env using python-dotenv,
checks whether each key is missing, empty, placeholder, or configured, and
produces clear user-friendly messages without EVER exposing actual key values.
"""

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

REQUIRED_API_KEYS: tuple[tuple[str, str, str], ...] = (
    (
        "GEMINI_API_KEY",
        "Gemini LLM",
        "Add GEMINI_API_KEY=<your-real-key> to .env when enabling LLM features.",
    ),
    (
        "OPENWEATHER_API_KEY",
        "OpenWeather",
        "Add OPENWEATHER_API_KEY=<your-real-key> to .env for live weather; "
        "seasonal fallback guidance will be used in the meantime.",
    ),
)

_PLACEHOLDER_PREFIXES = ("your-", "your_", "replace-with-", "paste-")


def _classify_key(raw_value: str | None) -> str:
    """Classify a key strictly without returning or logging its value."""
    if raw_value is None:
        return "missing"
    cleaned = raw_value.strip()
    if not cleaned:
        return "empty"
    if cleaned.lower().startswith(_PLACEHOLDER_PREFIXES):
        return "placeholder"
    return "configured"


def validate_api_keys(
    env_file: Path | str | None = None,
    values_override: dict[str, str | None] | None = None,
    load_env: bool = True,
) -> dict[str, dict[str, Any]]:
    """
    Validate GEMINI_API_KEY and OPENWEATHER_API_KEY safely.

    Returns a dictionary keyed by environment variable name containing only:
      - service (str)
      - configured (bool)
      - status ('configured' | 'missing' | 'empty' | 'placeholder')
      - message (str)  -- never contains any key value
    """
    if load_env and values_override is None:
        target_env = Path(env_file) if env_file is not None else BASE_DIR / ".env"
        load_dotenv(target_env, override=False)

    source = values_override if values_override is not None else os.environ
    report: dict[str, dict[str, Any]] = {}

    for key_name, service_label, hint in REQUIRED_API_KEYS:
        raw_val = source.get(key_name) if key_name in source else None
        status = _classify_key(raw_val)

        if status == "configured":
            message = f"{key_name} ({service_label}) is configured."
        elif status == "missing":
            message = f"{key_name} ({service_label}) is missing from environment/.env. {hint}"
        elif status == "empty":
            message = f"{key_name} ({service_label}) is present but empty. {hint}"
        else:
            message = (
                f"{key_name} ({service_label}) still contains a placeholder value. {hint}"
            )

        report[key_name] = {
            "service": service_label,
            "configured": status == "configured",
            "status": status,
            "message": message,
        }

    return report


def format_api_key_messages(report: dict[str, dict[str, Any]]) -> list[str]:
    """Format safe CLI/log lines for each validated API key."""
    lines: list[str] = []
    for info in report.values():
        tag = "[OK]" if info["configured"] else "[WARN]"
        lines.append(f"  {tag} {info['message']}")
    return lines
