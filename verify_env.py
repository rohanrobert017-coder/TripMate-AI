"""
TripMate AI - Environment & Dependency Verification Script
Run this script inside your activated virtual environment:
    python verify_env.py
"""

import importlib
from importlib.metadata import PackageNotFoundError, version as get_package_version
import sys


REQUIRED_PACKAGES = [
    ("flask", "Flask"),
    ("flask_cors", "flask-cors"),
    ("numpy", "numpy"),
    ("pandas", "pandas"),
    ("scipy", "scipy"),
    ("sklearn", "scikit-learn"),
    ("joblib", "joblib"),
    ("requests", "requests"),
    ("dotenv", "python-dotenv"),
    ("sqlalchemy", "SQLAlchemy"),
    ("psycopg", "psycopg"),
]


def check_virtual_env() -> bool:
    """Return True if Python is running inside a virtual environment."""
    return sys.prefix != sys.base_prefix


def main() -> None:
    print("=" * 60)
    print("TripMate AI - Environment Verification")
    print("=" * 60)
    print(f"Python Version : {sys.version.split()[0]}")
    print(f"Python Path    : {sys.executable}")

    in_venv = check_virtual_env()
    print(f"In Virtual Env : {'YES' if in_venv else 'NO (please activate venv!)'}")
    print("-" * 60)
    print("Checking required packages...")

    all_ok = True
    for module_name, package_label in REQUIRED_PACKAGES:
        try:
            importlib.import_module(module_name)
            try:
                version = get_package_version(package_label)
            except PackageNotFoundError:
                version = "installed"
            print(f"  [OK] {package_label:<16} -> version {version}")
        except ImportError:
            print(f"  [MISSING] {package_label:<16} -> run: pip install -r requirements.txt")
            all_ok = False

    print("-" * 60)
    try:
        from utils.api_config import format_api_key_messages, validate_api_keys

        print("Checking external API credentials (optional, non-blocking)...")
        api_report = validate_api_keys()
        for line in format_api_key_messages(api_report):
            print(line)
    except Exception as exc:
        print(f"  [WARN] Could not validate API keys -> {exc}")

    print("-" * 60)
    db_ok = True
    try:
        from database import check_database_connection

        print("Checking PostgreSQL database connection...")
        db_status = check_database_connection()
        print(f"  DATABASE_URL   : {db_status['masked_url']}")
        if not db_status["configured"]:
            print(f"  [WARN] Database -> {db_status['error']}")
            db_ok = False
        elif db_status["connected"]:
            print(f"  [OK] Database   -> connected to '{db_status['database']}'")
            if db_status["version"]:
                print(f"  Server Version : {db_status['version']}")
        else:
            print(f"  [FAIL] Database -> {db_status['error']}")
            db_ok = False
    except Exception as exc:
        print(f"  [FAIL] Database -> {exc}")
        db_ok = False

    print("-" * 60)
    if all_ok and in_venv and db_ok:
        print("SUCCESS: Virtual environment, dependencies, and PostgreSQL are ready!")
    elif all_ok and in_venv and not db_ok:
        print("PARTIAL: Environment & packages are ready, but PostgreSQL check did not pass.")
        sys.exit(1)
    elif all_ok and not in_venv:
        print("WARNING: All packages found, but virtual environment is NOT active.")
        sys.exit(1)
    else:
        print("FAILED: One or more packages are missing. Check errors above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
