"""
Automated tests for the TripMate AI FastAPI application (main.py & schemas.py).
Covers valid requests, Pydantic validation errors, CORS, OpenAPI docs, and
safe secret-free configuration status.
"""

import unittest

from fastapi.testclient import TestClient

from main import app


class TestFastAPIApplication(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_root_and_health_endpoints(self):
        for path in ("/", "/api/health"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["status"], "ok")
            self.assertEqual(data["framework"], "FastAPI")
            self.assertEqual(data["app"], "TripMate AI")

    def test_openapi_docs_available(self):
        docs_res = self.client.get("/docs")
        self.assertEqual(docs_res.status_code, 200)
        schema_res = self.client.get("/openapi.json")
        self.assertEqual(schema_res.status_code, 200)
        paths = schema_res.json().get("paths", {})
        self.assertIn("/api/plan-trip", paths)
        self.assertIn("post", paths["/api/plan-trip"])

    def test_cors_header_present_for_allowed_origin(self):
        response = self.client.options(
            "/api/plan-trip",
            headers={
                "Origin": "http://localhost:5000",
                "Access-Control-Request-Method": "POST",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("access-control-allow-origin"),
            "http://localhost:5000",
        )

    def test_config_status_hides_secrets(self):
        response = self.client.get("/api/config-status")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["framework"], "FastAPI")
        self.assertIn("api_key_validation", data)
        self.assertIn("GEMINI_API_KEY", data["api_key_validation"])
        self.assertIn("OPENWEATHER_API_KEY", data["api_key_validation"])
        self.assertNotIn("SECRET_KEY", data)
        if "@" in data["database_url_masked"]:
            self.assertIn("***", data["database_url_masked"])

    def test_plan_trip_valid_request(self):
        response = self.client.post(
            "/api/plan-trip",
            json={
                "source": "Mumbai",
                "destination": "Paris",
                "start_date": "2026-05-15",
                "end_date": "2026-05-17",
                "travelers": 2,
                "budget": 1100,
                "interests": ["art", "food", "romance"],
                "pace": "balanced",
                "group_type": "couple",
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["source"], "Mumbai")
        self.assertEqual(data["trip_dates"]["days"], 3)
        self.assertEqual(data["destination_overview"]["name"], "Paris")
        self.assertEqual(len(data["itinerary"]["days"]), 3)
        self.assertEqual(len(data["workflow_steps"]), 5)

    def test_plan_trip_accepts_travellers_spelling(self):
        response = self.client.post(
            "/api/plan-trip",
            json={
                "source": "Delhi",
                "destination": "Jaipur",
                "start_date": "2026-11-10",
                "end_date": "2026-11-11",
                "travellers": 2,
                "budget": 600,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["preferences"]["travelers"], 2)

    def test_plan_trip_invalid_missing_fields(self):
        response = self.client.post("/api/plan-trip", json={})
        self.assertEqual(response.status_code, 422)
        data = response.json()
        self.assertEqual(data["status"], "error")
        fields = {err["field"] for err in data["errors"]}
        self.assertTrue(
            {"source", "destination", "start_date", "end_date", "travelers", "budget"}.issubset(
                fields
            )
        )

    def test_plan_trip_invalid_source_travelers_budget(self):
        response = self.client.post(
            "/api/plan-trip",
            json={
                "source": " ",
                "destination": "Paris",
                "start_date": "2026-05-15",
                "end_date": "2026-05-17",
                "travelers": 0,
                "budget": -100,
            },
        )
        self.assertEqual(response.status_code, 422)
        data = response.json()
        self.assertEqual(data["status"], "error")
        fields = {err["field"] for err in data["errors"]}
        self.assertEqual(fields, {"source", "travelers", "budget"})

    def test_plan_trip_invalid_date_order(self):
        response = self.client.post(
            "/api/plan-trip",
            json={
                "source": "Mumbai",
                "destination": "Paris",
                "start_date": "2026-05-20",
                "end_date": "2026-05-15",
                "travelers": 2,
                "budget": 1000,
            },
        )
        self.assertEqual(response.status_code, 422)
        messages = " ".join(err["message"] for err in response.json()["errors"])
        self.assertIn("end_date must be on or after start_date", messages)

    def test_plan_trip_rejects_trip_longer_than_14_days(self):
        response = self.client.post(
            "/api/plan-trip",
            json={
                "source": "London",
                "destination": "Rome",
                "start_date": "2026-06-01",
                "end_date": "2026-06-20",
                "travelers": 1,
                "budget": 2000,
            },
        )
        self.assertEqual(response.status_code, 422)
        messages = " ".join(err["message"] for err in response.json()["errors"])
        self.assertIn("14 days", messages)

    def test_plan_trip_rejects_unknown_destination(self):
        response = self.client.post(
            "/api/plan-trip",
            json={
                "source": "London",
                "destination": "Atlantis",
                "start_date": "2026-06-01",
                "end_date": "2026-06-03",
                "travelers": 1,
                "budget": 900,
            },
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data["status"], "error")
        self.assertIn("Atlantis", data["errors"][0]["message"])


if __name__ == "__main__":
    unittest.main()
