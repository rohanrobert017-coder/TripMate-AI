"""
Unit tests for TripMate AI database configuration and session management.
Passwords and credentials are never hardcoded or logged.
"""

import unittest

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from database import (
    check_database_connection,
    is_database_url_configured,
    mask_database_url,
    normalize_database_url,
)


class TestDatabaseHelpers(unittest.TestCase):
    def test_placeholder_url_detected_as_unconfigured(self):
        self.assertFalse(is_database_url_configured(""))
        self.assertFalse(
            is_database_url_configured(
                "postgresql+psycopg://postgres:your-postgres-password-here@localhost:5432/tripmate_ai"
            )
        )
        self.assertTrue(
            is_database_url_configured(
                "postgresql+psycopg://postgres:s3cr3t@localhost:5432/tripmate_ai"
            )
        )

    def test_normalize_database_url_uses_psycopg(self):
        self.assertEqual(
            normalize_database_url("postgres://user:pass@localhost:5432/tripmate_ai"),
            "postgresql+psycopg://user:pass@localhost:5432/tripmate_ai",
        )
        self.assertEqual(
            normalize_database_url("postgresql://user:pass@localhost:5432/tripmate_ai"),
            "postgresql+psycopg://user:pass@localhost:5432/tripmate_ai",
        )

    def test_mask_database_url_hides_password(self):
        masked = mask_database_url(
            "postgresql://postgres:SuperSecret99@localhost:5432/tripmate_ai"
        )
        self.assertNotIn("SuperSecret99", masked)
        self.assertIn("***", masked)
        self.assertIn("tripmate_ai", masked)

    def test_unconfigured_check_reports_honestly(self):
        result = check_database_connection("")
        self.assertFalse(result["configured"])
        self.assertFalse(result["connected"])
        self.assertIsNotNone(result["error"])

    def test_check_connection_succeeds_with_sqlalchemy_engine(self):
        result = check_database_connection("sqlite:///:memory:")
        self.assertTrue(result["configured"])
        self.assertTrue(result["connected"])
        self.assertIsNone(result["error"])

    def test_session_lifecycle_executes_query(self):
        test_engine = create_engine("sqlite:///:memory:")
        session_factory = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)
        session = session_factory()
        try:
            self.assertEqual(session.execute(text("SELECT 1")).scalar(), 1)
        finally:
            session.close()
            test_engine.dispose()


if __name__ == "__main__":
    unittest.main()
