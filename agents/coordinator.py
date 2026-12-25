"""
TripMate AI - Coordinator (Orchestrator) Agent

Dispatches each stage of trip planning to the five specialist agents in the
order defined in ARCHITECTURE.md and merges their results into one response.
"""

from pathlib import Path
from typing import Any

from agents.budget_agent import BudgetAgent
from agents.itinerary_agent import ItineraryAgent
from agents.preference_agent import PreferenceAgent
from agents.recommendation_agent import RecommendationAgent
from agents.weather_agent import WeatherAgent
from utils.data_loader import TravelDataStore
from utils.validators import validate_trip_request


class CoordinatorAgent:
    """Orchestrates the TripMate AI multi-agent planning pipeline."""

    name = "Coordinator Agent"

    def __init__(
        self,
        data_dir: Path | str,
        models_dir: Path | str,
        openweather_api_key: str = "",
        default_days: int = 3,
        default_currency: str = "USD",
        max_recommendations: int = 10,
    ):
        self.data_store = TravelDataStore(data_dir)
        self.default_days = default_days
        self.default_currency = default_currency
        self.max_recommendations = max_recommendations

        self.preference_agent = PreferenceAgent()
        self.recommendation_agent = RecommendationAgent(
            data_store=self.data_store,
            models_dir=models_dir,
        )
        self.budget_agent = BudgetAgent()
        self.weather_agent = WeatherAgent(api_key=openweather_api_key)
        self.itinerary_agent = ItineraryAgent()

    def list_destinations(self) -> list[dict[str, Any]]:
        """Return summary metadata for every destination in the local dataset."""
        cols = [
            "destination_id",
            "name",
            "country",
            "description",
            "tags",
            "best_months",
            "avg_daily_cost_usd",
        ]
        records = self.data_store.destinations[cols].to_dict(orient="records")
        for record in records:
            record["tags"] = str(record["tags"]).split()
            record["avg_daily_cost_usd"] = float(record["avg_daily_cost_usd"])
        return records

    def validate_request(
        self, payload: Any
    ) -> tuple[dict[str, Any] | None, list[str]]:
        """Validate raw trip planning input against available destinations."""
        return validate_trip_request(
            payload=payload,
            available_destinations=self.data_store.list_destination_names(),
            default_days=self.default_days,
            default_currency=self.default_currency,
        )

    def get_recommendations(self, payload: Any) -> tuple[dict[str, Any] | None, list[str]]:
        """Run Preference + ML Recommendation agents for a destination request."""
        cleaned, errors = self.validate_request(payload)
        if errors:
            return None, errors

        preferences = self.preference_agent.analyze(cleaned)
        recommendations = self.recommendation_agent.recommend(
            preferences,
            max_attractions=self.max_recommendations,
        )
        return {
            "coordinator": self.name,
            "preferences": preferences,
            "recommendations": recommendations,
        }, []

    def get_weather(
        self, destination: str, start_date: str | None = None
    ) -> tuple[dict[str, Any] | None, str | None]:
        """Run the Weather Agent for a known destination."""
        dest_row = self.data_store.get_destination_row(destination)
        if dest_row is None:
            options = ", ".join(self.data_store.list_destination_names())
            return (
                None,
                f"Destination '{destination}' not found. Available options: {options}.",
            )
        weather = self.weather_agent.get_weather(dest_row, start_date=start_date)
        return weather, None

    def plan_trip(self, payload: Any) -> tuple[dict[str, Any] | None, list[str]]:
        """
        Execute the complete multi-agent workflow:
        Validate -> Preferences -> Recommendations -> Weather -> Budget -> Itinerary
        """
        cleaned, errors = self.validate_request(payload)
        if errors:
            return None, errors

        destination_info = self.data_store.get_destination_row(cleaned["destination"])
        workflow_steps: list[str] = []

        # Step 1: Preference Analysis Agent
        preferences = self.preference_agent.analyze(cleaned)
        workflow_steps.append(self.preference_agent.name)

        # Step 2: ML Recommendation Agent
        recommendations = self.recommendation_agent.recommend(
            preferences,
            max_attractions=self.max_recommendations,
        )
        workflow_steps.append(self.recommendation_agent.name)

        # Step 3: Weather & Season Agent
        weather = self.weather_agent.get_weather(
            destination_info,
            start_date=preferences.get("start_date"),
        )
        workflow_steps.append(self.weather_agent.name)

        # Step 4: Budget Optimization Agent
        budget_plan = self.budget_agent.optimize(preferences, recommendations)
        workflow_steps.append(self.budget_agent.name)

        # Step 5: Itinerary Builder Agent
        itinerary = self.itinerary_agent.build(preferences, budget_plan, weather)
        workflow_steps.append(self.itinerary_agent.name)

        result = {
            "coordinator": self.name,
            "workflow_steps": workflow_steps,
            "destination_overview": {
                "name": destination_info["name"],
                "country": destination_info["country"],
                "description": destination_info["description"],
                "best_months": destination_info["best_months"],
                "avg_daily_cost_usd": float(destination_info["avg_daily_cost_usd"]),
            },
            "preferences": preferences,
            "recommendations": {
                "model_info": recommendations["model_info"],
                "data_source": recommendations["data_source"],
                "top_attractions": recommendations["attractions"][:5],
                "hotel_options": recommendations["hotels"],
            },
            "weather": weather,
            "budget_plan": budget_plan,
            "itinerary": itinerary,
            "data_notices": [
                "Attractions, hotels, and cost estimates come from local sample CSV datasets (USD).",
                (
                    "Weather reflects live OpenWeather API data."
                    if weather["live_weather_available"]
                    else "Live weather API is unavailable; general seasonal notes are provided instead."
                ),
            ],
        }
        return result, []
