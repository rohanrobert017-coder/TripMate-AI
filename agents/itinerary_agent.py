"""
TripMate AI - Itinerary Builder Agent

Arranges budget-approved attractions into a balanced day-by-day schedule
broken into morning, afternoon, and evening slots.
"""

from datetime import datetime, timedelta
from typing import Any


TIME_SLOTS = ("morning", "afternoon", "evening")


class ItineraryAgent:
    """Constructs a structured day-wise travel itinerary."""

    name = "Itinerary Agent"

    def build(
        self,
        preference_profile: dict[str, Any],
        budget_plan: dict[str, Any],
        weather_info: dict[str, Any],
    ) -> dict[str, Any]:
        days = int(preference_profile["days"])
        activities_per_day = min(int(preference_profile.get("activities_per_day", 3)), 3)
        destination = preference_profile["destination"]
        start_date_str = preference_profile.get("start_date")
        start_date = (
            datetime.strptime(start_date_str, "%Y-%m-%d").date()
            if start_date_str
            else None
        )

        # Work from a copy of affordable attractions so we don't mutate upstream data
        remaining_places = list(budget_plan.get("selected_attractions", []))

        # Bucket by preferred time of day for smarter scheduling
        buckets: dict[str, list[dict[str, Any]]] = {slot: [] for slot in TIME_SLOTS}
        for place in remaining_places:
            preferred = str(place.get("best_time", "afternoon")).strip().lower()
            if preferred not in buckets:
                preferred = "afternoon"
            buckets[preferred].append(place)

        slots_to_use = TIME_SLOTS[:activities_per_day]
        if preference_profile.get("pace") == "relaxed":
            # Relaxed pace favors morning and evening to avoid midday rush
            slots_to_use = ("morning", "evening")

        schedule: list[dict[str, Any]] = []
        scheduled_count = 0

        for day_num in range(1, days + 1):
            day_date = (
                (start_date + timedelta(days=day_num - 1)).isoformat()
                if start_date
                else None
            )
            activities: list[dict[str, Any]] = []

            for slot in slots_to_use:
                chosen = self._pop_best_for_slot(buckets, slot)
                if chosen is not None:
                    scheduled_count += 1
                    activities.append(
                        {
                            "time_slot": slot,
                            "name": chosen["name"],
                            "category": chosen["category"],
                            "duration_hours": chosen["duration_hours"],
                            "estimated_cost_usd": chosen["estimated_cost_usd"],
                            "description": chosen["description"],
                            "similarity_score": chosen.get("similarity_score"),
                        }
                    )
                else:
                    activities.append(
                        {
                            "time_slot": slot,
                            "name": "Flexible Exploration / Free Time",
                            "category": "leisure",
                            "duration_hours": 2.0,
                            "estimated_cost_usd": 0.0,
                            "description": (
                                f"Unscheduled {slot} block to revisit a favorite spot, "
                                f"relax, or explore local cafes in {destination}."
                            ),
                            "similarity_score": None,
                        }
                    )

            day_cost = round(sum(a["estimated_cost_usd"] for a in activities), 2)
            schedule.append(
                {
                    "day": day_num,
                    "date": day_date,
                    "theme": self._suggest_day_theme(day_num, activities),
                    "activities": activities,
                    "estimated_activity_cost_per_person_usd": day_cost,
                }
            )

        return {
            "agent": self.name,
            "destination": destination,
            "total_days": days,
            "pace": preference_profile.get("pace", "balanced"),
            "scheduled_attractions_count": scheduled_count,
            "selected_hotel": (
                budget_plan["selected_hotel"]["name"]
                if budget_plan.get("selected_hotel")
                else None
            ),
            "weather_note": (
                "Live weather retrieved from OpenWeather."
                if weather_info.get("live_weather_available")
                else f"Seasonal note: {weather_info.get('seasonal_notes', '')}"
            ),
            "days": schedule,
        }

    @staticmethod
    def _pop_best_for_slot(
        buckets: dict[str, list[dict[str, Any]]],
        preferred_slot: str,
    ) -> dict[str, Any] | None:
        """Pick the highest-ranked attraction for the slot, or borrow from another."""
        if buckets[preferred_slot]:
            return buckets[preferred_slot].pop(0)
        for fallback_slot in TIME_SLOTS:
            if buckets[fallback_slot]:
                return buckets[fallback_slot].pop(0)
        return None

    @staticmethod
    def _suggest_day_theme(day_num: int, activities: list[dict[str, Any]]) -> str:
        categories = [
            a["category"] for a in activities if a["category"] != "leisure"
        ]
        if not categories:
            return f"Day {day_num}: Leisure & Local Discovery"
        unique = list(dict.fromkeys(categories))[:2]
        label = " & ".join(cat.title() for cat in unique)
        return f"Day {day_num}: {label}"
