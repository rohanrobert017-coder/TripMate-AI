"""
Integration tests for CoordinatorAgent and TripMate AI Flask Blueprint routes.
"""

import unittest

from agents.coordinator import CoordinatorAgent
from app import create_app
from config import BaseConfig, TestingConfig


class TestCoordinatorAndTripAPI(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()

    def test_coordinator_full_workflow(self):
        coordinator = CoordinatorAgent(
            data_dir=BaseConfig.DATA_DIR,
            models_dir=BaseConfig.MODELS_DIR,
            openweather_api_key="",
        )
        plan, errors = coordinator.plan_trip(
            {
                "destination": "Paris",
                "days": 3,
                "budget": 1100,
                "interests": ["art", "food", "romance"],
                "travelers": 2,
                "pace": "balanced",
                "group_type": "couple",
                "start_date": "2026-05-15",
            }
        )
        self.assertEqual(errors, [])
        self.assertEqual(
            plan["workflow_steps"],
            [
                "Preference Agent",
                "Recommendation Agent",
                "Weather Agent",
                "Budget Agent",
                "Itinerary Agent",
            ],
        )
        self.assertEqual(plan["destination_overview"]["name"], "Paris")
        self.assertEqual(plan["itinerary"]["total_days"], 3)
        self.assertEqual(plan["weather"]["source"], "seasonal_fallback")
        self.assertFalse(plan["weather"]["live_weather_available"])

    def test_destinations_endpoint(self):
        response = self.client.get("/api/destinations")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["data_source"], "local_sample_dataset")
        names = [d["name"] for d in data["destinations"]]
        self.assertIn("Tokyo", names)
        self.assertEqual(len(names), 6)

    def test_recommendations_endpoint(self):
        response = self.client.post(
            "/api/recommendations",
            json={
                "destination": "Tokyo",
                "days": 3,
                "budget": 900,
                "interests": ["anime", "food"],
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertGreater(len(data["recommendations"]["attractions"]), 0)

    def test_weather_endpoint_valid_and_invalid(self):
        ok_res = self.client.get("/api/weather/Bali?start_date=2026-07-01")
        self.assertEqual(ok_res.status_code, 200)
        ok_data = ok_res.get_json()
        self.assertEqual(ok_data["weather"]["source"], "seasonal_fallback")
        self.assertFalse(ok_data["weather"]["live_weather_available"])

        bad_dest = self.client.get("/api/weather/UnknownCity")
        self.assertEqual(bad_dest.status_code, 404)

        bad_date = self.client.get("/api/weather/Bali?start_date=01-07-2026")
        self.assertEqual(bad_date.status_code, 400)

    def test_plan_trip_endpoint_success_and_validation_error(self):
        ok_res = self.client.post(
            "/api/plan-trip",
            json={
                "destination": "Jaipur",
                "days": 2,
                "budget": 500,
                "interests": ["history", "shopping"],
                "travelers": 2,
                "pace": "relaxed",
                "group_type": "couple",
            },
        )
        self.assertEqual(ok_res.status_code, 200)
        data = ok_res.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(len(data["itinerary"]["days"]), 2)
        self.assertTrue(data["budget_plan"]["within_budget"])

        bad_res = self.client.post(
            "/api/plan-trip",
            json={"destination": "Jaipur", "days": 2},
        )
        self.assertEqual(bad_res.status_code, 400)
        bad_data = bad_res.get_json()
        self.assertEqual(bad_data["status"], "error")
        self.assertGreater(len(bad_data["errors"]), 0)

    def test_existing_milestone_1_routes_still_work(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        self.assertEqual(self.client.get("/api/config-status").status_code, 200)
        agents_res = self.client.get("/api/agents")
        self.assertEqual(agents_res.status_code, 200)
        statuses = {a["status"] for a in agents_res.get_json()["agents"]}
        self.assertEqual(statuses, {"ready"})


if __name__ == "__main__":
    unittest.main()
