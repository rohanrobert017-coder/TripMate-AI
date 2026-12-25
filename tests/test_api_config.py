"""
Unit tests for safe API credential validation (GEMINI_API_KEY & OPENWEATHER_API_KEY).
Ensures secret values are NEVER leaked and missing keys never crash the app.
"""

from pathlib import Path
import tempfile
import unittest

from app import create_app
from config import TestingConfig
from utils.api_config import format_api_key_messages, validate_api_keys


class TestApiConfigValidation(unittest.TestCase):
    def test_missing_keys_report_clear_messages(self):
        report = validate_api_keys(values_override={})
        self.assertEqual(report["GEMINI_API_KEY"]["status"], "missing")
        self.assertFalse(report["GEMINI_API_KEY"]["configured"])
        self.assertIn("missing", report["GEMINI_API_KEY"]["message"])

        self.assertEqual(report["OPENWEATHER_API_KEY"]["status"], "missing")
        self.assertFalse(report["OPENWEATHER_API_KEY"]["configured"])
        self.assertIn("seasonal fallback", report["OPENWEATHER_API_KEY"]["message"])

    def test_empty_and_whitespace_keys_detected(self):
        report = validate_api_keys(
            values_override={"GEMINI_API_KEY": "", "OPENWEATHER_API_KEY": "   "}
        )
        self.assertEqual(report["GEMINI_API_KEY"]["status"], "empty")
        self.assertEqual(report["OPENWEATHER_API_KEY"]["status"], "empty")
        self.assertIn("empty", report["GEMINI_API_KEY"]["message"])
        self.assertIn("empty", report["OPENWEATHER_API_KEY"]["message"])

    def test_placeholder_keys_detected(self):
        report = validate_api_keys(
            values_override={
                "GEMINI_API_KEY": "your-gemini-api-key-here",
                "OPENWEATHER_API_KEY": "replace-with-key",
            }
        )
        self.assertEqual(report["GEMINI_API_KEY"]["status"], "placeholder")
        self.assertEqual(report["OPENWEATHER_API_KEY"]["status"], "placeholder")
        self.assertFalse(report["GEMINI_API_KEY"]["configured"])
        self.assertFalse(report["OPENWEATHER_API_KEY"]["configured"])

    def test_configured_keys_never_expose_secret_values(self):
        fake_gemini_marker = "test-secret-gemini-value-98765"
        fake_weather_marker = "test-secret-weather-value-54321"
        report = validate_api_keys(
            values_override={
                "GEMINI_API_KEY": fake_gemini_marker,
                "OPENWEATHER_API_KEY": fake_weather_marker,
            }
        )
        self.assertTrue(report["GEMINI_API_KEY"]["configured"])
        self.assertTrue(report["OPENWEATHER_API_KEY"]["configured"])

        combined_text = repr(report) + "\n".join(format_api_key_messages(report))
        self.assertNotIn(fake_gemini_marker, combined_text)
        self.assertNotIn(fake_weather_marker, combined_text)

    def test_dotenv_reads_temp_env_file(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            env_path = Path(tmp_dir) / ".env"
            env_path.write_text(
                "GEMINI_API_KEY=\nOPENWEATHER_API_KEY=\n", encoding="utf-8"
            )
            # Load using dotenv explicitly via a clean dict check (no mutation of os.environ)
            from dotenv import dotenv_values

            parsed = dotenv_values(env_path)
            report = validate_api_keys(values_override=parsed)
            self.assertEqual(report["GEMINI_API_KEY"]["status"], "empty")
            self.assertEqual(report["OPENWEATHER_API_KEY"]["status"], "empty")

    def test_app_runs_cleanly_with_missing_keys_and_exposes_safe_status(self):
        app = create_app(TestingConfig)
        client = app.test_client()

        health = client.get("/api/health")
        self.assertEqual(health.status_code, 200)

        cfg = client.get("/api/config-status")
        self.assertEqual(cfg.status_code, 200)
        data = cfg.get_json()
        self.assertIn("api_key_validation", data)
        validation = data["api_key_validation"]
        self.assertIn("GEMINI_API_KEY", validation)
        self.assertIn("OPENWEATHER_API_KEY", validation)
        self.assertIn("status", validation["GEMINI_API_KEY"])
        self.assertIn("message", validation["OPENWEATHER_API_KEY"])


if __name__ == "__main__":
    unittest.main()
