"""
TripMate AI - Weather & Season Agent

Calls the live OpenWeather API ONLY when a valid OPENWEATHER_API_KEY is set.
When no API key is configured (or if the API call fails), this agent NEVER
fabricates live forecast numbers—instead, it clearly returns general seasonal
guidance from the local destinations dataset.
"""

from datetime import datetime
from typing import Any

import requests

from config import _is_configured


OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"


def _build_packing_tips(seasonal_notes: str, start_date: str | None) -> list[str]:
    """Create practical general packing tips based on text hints."""
    tips = ["Comfortable walking shoes", "Reusable water bottle", "Light daypack"]
    lowered = seasonal_notes.lower()
    if "rain" in lowered or "monsoon" in lowered or "damp" in lowered:
        tips.append("Compact umbrella or light rain jacket")
    if "hot" in lowered or "humid" in lowered or "tropical" in lowered:
        tips.append("Breathable clothing, sunscreen, and sunglasses")
    if "cold" in lowered or "snow" in lowered or "cool" in lowered:
        tips.append("Warm layered jacket for cooler mornings and evenings")
    if start_date:
        month = datetime.strptime(start_date, "%Y-%m-%d").strftime("%B")
        tips.append(f"Double-check the live 5-day forecast closer to your {month} departure.")
    return tips


class WeatherAgent:
    """Provides live OpenWeather data (when configured) or seasonal guidance."""

    name = "Weather Agent"

    def __init__(self, api_key: str = "", timeout_seconds: int = 5):
        self.api_key = api_key or ""
        self.timeout_seconds = timeout_seconds

    def get_weather(
        self,
        destination_info: dict[str, Any],
        start_date: str | None = None,
    ) -> dict[str, Any]:
        destination_name = destination_info.get("name", "Unknown")
        best_months = destination_info.get("best_months", "Varies by season")
        seasonal_notes = destination_info.get(
            "seasonal_notes", "Check seasonal weather before booking."
        )
        packing_tips = _build_packing_tips(seasonal_notes, start_date)

        # Graceful fallback when API key is missing or still a placeholder
        if not _is_configured(self.api_key):
            return {
                "agent": self.name,
                "destination": destination_name,
                "source": "seasonal_fallback",
                "live_weather_available": False,
                "reason": (
                    "OPENWEATHER_API_KEY is not configured. Showing general seasonal "
                    "guidance from the local dataset instead of live weather."
                ),
                "current_weather": None,
                "best_months": best_months,
                "seasonal_notes": seasonal_notes,
                "packing_tips": packing_tips,
            }

        # Attempt real OpenWeather API call
        try:
            response = requests.get(
                OPENWEATHER_URL,
                params={
                    "q": destination_name,
                    "appid": self.api_key,
                    "units": "metric",
                },
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            payload = response.json()

            main = payload.get("main", {})
            weather_list = payload.get("weather", [{}])
            wind = payload.get("wind", {})

            return {
                "agent": self.name,
                "destination": destination_name,
                "source": "openweather_live",
                "live_weather_available": True,
                "reason": None,
                "current_weather": {
                    "temperature_c": main.get("temp"),
                    "feels_like_c": main.get("feels_like"),
                    "humidity_percent": main.get("humidity"),
                    "condition": weather_list[0].get("description", "unknown"),
                    "wind_speed_ms": wind.get("speed"),
                },
                "best_months": best_months,
                "seasonal_notes": seasonal_notes,
                "packing_tips": packing_tips,
            }

        except requests.RequestException as exc:
            # Never print or expose the API key in error text
            safe_error = str(exc).split("appid=")[0].strip()
            return {
                "agent": self.name,
                "destination": destination_name,
                "source": "seasonal_fallback",
                "live_weather_available": False,
                "reason": (
                    f"Live OpenWeather request failed ({safe_error}). "
                    "Showing general seasonal guidance instead."
                ),
                "current_weather": None,
                "best_months": best_months,
                "seasonal_notes": seasonal_notes,
                "packing_tips": packing_tips,
            }
