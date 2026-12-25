"""
Individual unit tests for each specialist agent in TripMate AI.
"""

import tempfile
import unittest
from unittest.mock import MagicMock, patch

import requests

from agents.budget_agent import BudgetAgent
from agents.itinerary_agent import ItineraryAgent
from agents.preference_agent import PreferenceAgent
from agents.recommendation_agent import RecommendationAgent
from agents.weather_agent import WeatherAgent
from config import BaseConfig
from utils.data_loader import TravelDataStore


class TestPreferenceAgent(unittest.TestCase):
    def test_normalizes_interests_and_infers_tier(self):
        agent = PreferenceAgent()
        profile = agent.analyze(
            {
                "destination": "Paris",
                "days": 3,
                "travelers": 1,
                "budget": 450,
                "interests": ["Museums", "food", "museums"],
                "pace": "relaxed",
                "group_type": "couple",
            }
        )
        self.assertEqual(profile["interests"], ["museums", "food"])
        self.assertEqual(profile["activities_per_day"], 2)
        self.assertEqual(profile["preferred_hotel_tier"], "mid")
        self.assertIn("art", profile["search_query"])
        self.assertIn("romance", profile["search_query"])


class TestRecommendationAgent(unittest.TestCase):
    def test_tfidf_ranks_and_persists_models(self):
        store = TravelDataStore(BaseConfig.DATA_DIR)
        with tempfile.TemporaryDirectory() as tmp_dir:
            agent = RecommendationAgent(store, models_dir=tmp_dir)
            pref = PreferenceAgent().analyze(
                {
                    "destination": "Bali",
                    "days": 3,
                    "travelers": 1,
                    "budget": 300,
                    "interests": ["temples", "wellness", "nature"],
                    "pace": "balanced",
                    "group_type": "solo",
                }
            )
            first = agent.recommend(pref)
            self.assertFalse(first["model_info"]["attractions_model_cached"])
            self.assertGreater(len(first["attractions"]), 0)
            self.assertGreater(len(first["hotels"]), 0)

            # Second call should load cached joblib model from tmp_dir
            agent_reloaded = RecommendationAgent(store, models_dir=tmp_dir)
            second = agent_reloaded.recommend(pref)
            self.assertTrue(second["model_info"]["attractions_model_cached"])
            self.assertTrue(second["model_info"]["hotels_model_cached"])

            # Verify similarity scores are floats between 0 and 1
            top_score = second["attractions"][0]["similarity_score"]
            self.assertGreaterEqual(top_score, 0.0)
            self.assertLessEqual(top_score, 1.0)


class TestBudgetAgent(unittest.TestCase):
    def setUp(self):
        store = TravelDataStore(BaseConfig.DATA_DIR)
        self.pref_agent = PreferenceAgent()
        self.rec_agent = RecommendationAgent(store, models_dir=BaseConfig.MODELS_DIR)
        self.budget_agent = BudgetAgent()

    def test_comfortable_budget_stays_within_limit(self):
        pref = self.pref_agent.analyze(
            {
                "destination": "Jaipur",
                "days": 3,
                "travelers": 2,
                "budget": 800,
                "interests": ["history", "shopping"],
                "pace": "balanced",
                "group_type": "couple",
            }
        )
        recs = self.rec_agent.recommend(pref)
        plan = self.budget_agent.optimize(pref, recs)
        self.assertTrue(plan["within_budget"])
        self.assertIsNotNone(plan["selected_hotel"])
        self.assertGreater(len(plan["selected_attractions"]), 0)

    def test_tight_budget_reports_shortfall_honestly(self):
        pref = self.pref_agent.analyze(
            {
                "destination": "New York",
                "days": 4,
                "travelers": 2,
                "budget": 120,
                "interests": ["art"],
                "pace": "balanced",
                "group_type": "friends",
            }
        )
        recs = self.rec_agent.recommend(pref)
        plan = self.budget_agent.optimize(pref, recs)
        self.assertFalse(plan["within_budget"])
        self.assertLess(plan["remaining_budget_usd"], 0)


class TestWeatherAgent(unittest.TestCase):
    def setUp(self):
        self.dest_info = {
            "name": "Paris",
            "best_months": "Apr-Jun Sep-Oct",
            "seasonal_notes": "Mild spring weather; cool and occasionally rainy winters.",
        }

    def test_missing_api_key_falls_back_gracefully(self):
        agent = WeatherAgent(api_key="your-openweather-api-key-here")
        result = agent.get_weather(self.dest_info, start_date="2026-05-10")
        self.assertEqual(result["source"], "seasonal_fallback")
        self.assertFalse(result["live_weather_available"])
        self.assertIsNone(result["current_weather"])
        self.assertIn("OPENWEATHER_API_KEY", result["reason"])

    @patch("agents.weather_agent.requests.get")
    def test_live_api_call_when_key_present(self, mock_get):
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {
            "main": {"temp": 18.5, "feels_like": 17.8, "humidity": 62},
            "weather": [{"description": "clear sky"}],
            "wind": {"speed": 3.4},
        }
        mock_get.return_value = mock_response

        agent = WeatherAgent(api_key="real-test-key-12345")
        result = agent.get_weather(self.dest_info)
        self.assertEqual(result["source"], "openweather_live")
        self.assertTrue(result["live_weather_available"])
        self.assertEqual(result["current_weather"]["temperature_c"], 18.5)
        self.assertEqual(result["current_weather"]["condition"], "clear sky")

    @patch("agents.weather_agent.requests.get")
    def test_api_failure_falls_back_without_leaking_key(self, mock_get):
        mock_get.side_effect = requests.ConnectionError(
            "Connection failed for url https://api.openweathermap.org?appid=secret123"
        )
        agent = WeatherAgent(api_key="secret123")
        result = agent.get_weather(self.dest_info)
        self.assertEqual(result["source"], "seasonal_fallback")
        self.assertFalse(result["live_weather_available"])
        self.assertNotIn("secret123", result["reason"])


class TestItineraryAgent(unittest.TestCase):
    def test_builds_day_by_day_schedule(self):
        store = TravelDataStore(BaseConfig.DATA_DIR)
        pref = PreferenceAgent().analyze(
            {
                "destination": "Rome",
                "days": 2,
                "travelers": 1,
                "budget": 900,
                "interests": ["history", "food"],
                "pace": "balanced",
                "group_type": "solo",
                "start_date": "2026-09-15",
            }
        )
        recs = RecommendationAgent(store, models_dir=BaseConfig.MODELS_DIR).recommend(pref)
        budget_plan = BudgetAgent().optimize(pref, recs)
        weather = WeatherAgent(api_key="").get_weather(
            store.get_destination_row("Rome"), pref["start_date"]
        )

        itinerary = ItineraryAgent().build(pref, budget_plan, weather)
        self.assertEqual(itinerary["total_days"], 2)
        self.assertEqual(len(itinerary["days"]), 2)
        self.assertEqual(itinerary["days"][0]["date"], "2026-09-15")
        self.assertEqual(itinerary["days"][1]["date"], "2026-09-16")
        self.assertEqual(len(itinerary["days"][0]["activities"]), 3)


if __name__ == "__main__":
    unittest.main()
