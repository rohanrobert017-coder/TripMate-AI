"""
TripMate AI - Preference Analysis Agent

Normalizes raw traveler preferences (interests, pace, group type, budget) into
a clean preference profile that downstream agents can understand.
"""

from typing import Any


# Simple synonym hints to help TF-IDF match common user phrasing
INTEREST_EXPANSIONS = {
    "museum": "art history museum culture",
    "museums": "art history museum culture",
    "sightseeing": "landmark views architecture culture",
    "beaches": "beach relaxation sunset",
    "hiking": "adventure nature hiking outdoor",
    "trekking": "adventure nature hiking outdoor",
    "temples": "temples culture heritage shrines",
    "shrines": "shrines temples culture history",
    "food": "food local cafes street dining",
    "foodie": "food local cafes dining",
    "shopping": "shopping market local",
    "relax": "relaxation wellness peaceful",
    "night": "nightlife evening city",
    "kids": "family indoor park",
    "photography": "photography views landmark sunset",
}

GROUP_HINTS = {
    "solo": "walking local culture",
    "couple": "romance sunset views",
    "family": "family park museum",
    "friends": "nightlife food adventure",
}

PACE_ACTIVITIES = {
    "relaxed": 2,
    "balanced": 3,
    "packed": 3,  # capped to 3 main slots (morning, afternoon, evening)
}


class PreferenceAgent:
    """Builds a structured traveler profile from validated request data."""

    name = "Preference Agent"

    def analyze(self, request_data: dict[str, Any]) -> dict[str, Any]:
        days = int(request_data["days"])
        travelers = int(request_data.get("travelers", 1))
        total_budget = float(request_data["budget"])
        pace = request_data.get("pace", "balanced")
        group_type = request_data.get("group_type", "solo")

        # Normalize and deduplicate interests while preserving order
        raw_interests = request_data.get("interests", [])
        seen: set[str] = set()
        normalized_interests: list[str] = []
        expanded_terms: list[str] = []

        for item in raw_interests:
            cleaned = str(item).strip().lower()
            if not cleaned or cleaned in seen:
                continue
            seen.add(cleaned)
            normalized_interests.append(cleaned)
            expanded_terms.append(INTEREST_EXPANSIONS.get(cleaned, cleaned))

        # Add gentle group-style keywords to enrich recommendations
        group_hint = GROUP_HINTS.get(group_type, "")
        if group_hint:
            expanded_terms.append(group_hint)

        # Calculate daily budget per person to infer a sensible hotel tier
        budget_per_day_per_person = total_budget / max(days, 1) / max(travelers, 1)

        explicit_tier = request_data.get("hotel_tier")
        if explicit_tier:
            preferred_tier = explicit_tier
            tier_source = "user_selected"
        elif budget_per_day_per_person < 120:
            preferred_tier = "budget"
            tier_source = "inferred_from_budget"
        elif budget_per_day_per_person < 260:
            preferred_tier = "mid"
            tier_source = "inferred_from_budget"
        else:
            preferred_tier = "luxury"
            tier_source = "inferred_from_budget"

        # If the user chose a luxury tier, add subtle keyword hints for hotel matching
        hotel_query_terms = [preferred_tier, *expanded_terms]

        return {
            "agent": self.name,
            "destination": request_data["destination"],
            "days": days,
            "travelers": travelers,
            "total_budget": round(total_budget, 2),
            "currency": request_data.get("currency", "USD"),
            "budget_per_day_per_person": round(budget_per_day_per_person, 2),
            "pace": pace,
            "activities_per_day": PACE_ACTIVITIES.get(pace, 3),
            "group_type": group_type,
            "interests": normalized_interests,
            "preferred_hotel_tier": preferred_tier,
            "tier_source": tier_source,
            "start_date": request_data.get("start_date"),
            "search_query": " ".join(expanded_terms).strip() or "culture sightseeing food",
            "hotel_search_query": " ".join(hotel_query_terms).strip(),
        }
