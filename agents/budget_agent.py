"""
TripMate AI - Budget Optimization Agent

Estimates trip costs using the local sample datasets (accommodation, food,
local transport, and activities) and filters options so the plan fits within
the traveler's budget whenever possible.
"""

from typing import Any


# Simple daily baseline allowances per person (USD sample estimates)
DAILY_FOOD_PER_PERSON = {
    "budget": 20.0,
    "mid": 45.0,
    "luxury": 95.0,
}

DAILY_TRANSPORT_PER_PERSON = {
    "budget": 10.0,
    "mid": 22.0,
    "luxury": 50.0,
}


class BudgetAgent:
    """Balances hotel, food, transport, and attraction costs against a budget."""

    name = "Budget Agent"

    def optimize(
        self,
        preference_profile: dict[str, Any],
        recommendations: dict[str, Any],
    ) -> dict[str, Any]:
        days = int(preference_profile["days"])
        travelers = int(preference_profile["travelers"])
        total_budget = float(preference_profile["total_budget"])
        preferred_tier = preference_profile["preferred_hotel_tier"]

        hotels = recommendations.get("hotels", [])
        attractions = recommendations.get("attractions", [])

        # Number of nights equals days - 1 for 1-day trips? Use max(days, 1) - 1 only for 1 day:
        # for multi-day trips in beginner planners, using days nights is easy to understand
        # unless it's a 1-day trip (0 nights). Let's handle 1 day clearly as 0 nights!
        nights = max(days - 1, 0)
        # Rooms needed (assuming up to 2 travelers per room)
        rooms = max((travelers + 1) // 2, 1)

        # Target budget split (gives ~45% stay, ~28% food, ~12% transport, ~15% activities)
        hotel_allocation = total_budget * 0.45

        # Choose the highest-ranked hotel that fits inside the accommodation allocation
        selected_hotel = None
        if nights > 0 and hotels:
            # Prefer matching tier first when affordable
            affordable_hotels = [
                h for h in hotels if h["nightly_rate_usd"] * nights * rooms <= hotel_allocation
            ]
            if affordable_hotels:
                matching_tier = [
                    h for h in affordable_hotels if h["tier"] == preferred_tier
                ]
                selected_hotel = matching_tier[0] if matching_tier else affordable_hotels[0]
            else:
                # Fallback to cheapest available hotel so we can show honest over-budget math
                selected_hotel = min(hotels, key=lambda h: h["nightly_rate_usd"])

        accommodation_cost = (
            selected_hotel["nightly_rate_usd"] * nights * rooms
            if selected_hotel
            else 0.0
        )

        # Estimate food and local transport using the selected tier (or preferred tier)
        effective_tier = selected_hotel["tier"] if selected_hotel else preferred_tier
        food_cost = DAILY_FOOD_PER_PERSON.get(effective_tier, 45.0) * days * travelers
        transport_cost = (
            DAILY_TRANSPORT_PER_PERSON.get(effective_tier, 22.0) * days * travelers
        )

        # Remaining budget left for attraction tickets
        remaining_for_activities = max(
            total_budget - accommodation_cost - food_cost - transport_cost, 0.0
        )

        selected_attractions: list[dict[str, Any]] = []
        skipped_attractions: list[dict[str, Any]] = []
        activities_cost = 0.0

        for item in attractions:
            item_total_cost = item["estimated_cost_usd"] * travelers
            if item_total_cost == 0 or (
                activities_cost + item_total_cost <= remaining_for_activities
            ):
                selected_attractions.append(item)
                activities_cost += item_total_cost
            else:
                skipped_attractions.append(item)

        # Safety net: if budget is extremely tight, keep free attractions or cheapest top pick
        if not selected_attractions and attractions:
            cheapest = min(attractions, key=lambda a: a["estimated_cost_usd"])
            selected_attractions.append(cheapest)
            activities_cost = cheapest["estimated_cost_usd"] * travelers
            skipped_attractions = [a for a in attractions if a is not cheapest]

        total_estimated = round(
            accommodation_cost + food_cost + transport_cost + activities_cost, 2
        )
        remaining_budget = round(total_budget - total_estimated, 2)
        within_budget = total_estimated <= total_budget

        tips: list[str] = []
        if within_budget:
            tips.append(
                f"Estimated plan fits within your budget with ${remaining_budget:.2f} USD buffer."
            )
            if remaining_budget > total_budget * 0.2:
                tips.append(
                    "You have comfortable headroom to upgrade dining or add guided experiences."
                )
        else:
            shortfall = abs(remaining_budget)
            tips.append(
                f"Estimated costs exceed your budget by ${shortfall:.2f} USD. "
                "Consider reducing trip days, choosing a budget stay, or prioritizing free attractions."
            )

        if nights == 0:
            tips.append("Single-day trip detected: accommodation cost is set to $0.")

        return {
            "agent": self.name,
            "currency": "USD",
            "pricing_note": (
                "Estimates are calculated from local sample datasets (USD), "
                "not live hotel or ticket prices."
            ),
            "nights": nights,
            "rooms": rooms if nights > 0 else 0,
            "selected_hotel": selected_hotel,
            "selected_attractions": selected_attractions,
            "skipped_attractions": skipped_attractions,
            "breakdown": {
                "accommodation_usd": round(accommodation_cost, 2),
                "food_usd": round(food_cost, 2),
                "local_transport_usd": round(transport_cost, 2),
                "activities_usd": round(activities_cost, 2),
            },
            "total_budget_usd": round(total_budget, 2),
            "total_estimated_usd": total_estimated,
            "remaining_budget_usd": remaining_budget,
            "within_budget": within_budget,
            "tips": tips,
        }
