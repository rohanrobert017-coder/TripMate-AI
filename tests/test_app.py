"""
TripMate AI - Starter Application Tests

Run inside your activated virtual environment:
    python -m unittest discover -s tests -v
"""

import unittest

from app import create_app
from config import TestingConfig


class TestTripMateApp(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()

    def test_home_page_renders(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"TripMate AI", response.data)
        self.assertIn(b"Coordinator Agent", response.data)

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["app"], "TripMate AI")
        self.assertEqual(data["environment"], "testing")

    def test_config_status_hides_secrets(self):
        response = self.client.get("/api/config-status")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("integrations_configured", data)
        self.assertNotIn("SECRET_KEY", data)
        self.assertNotIn("OPENAI_API_KEY", data)
        self.assertTrue(data["directories"]["data_dir_exists"])
        self.assertTrue(data["directories"]["models_dir_exists"])

    def test_agents_endpoint(self):
        response = self.client.get("/api/agents")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(len(data["agents"]), 6)


if __name__ == "__main__":
    unittest.main()
