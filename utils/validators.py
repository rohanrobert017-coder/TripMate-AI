"""
TripMate AI - Input Validation Utilities

Validates incoming trip planning requests before dispatching them to the
Coordinator Agent. Keeps error messages clear and beginner-friendly.
"""

from datetime import datetime
from typing import Any


VALID_PACES = {"relaxed", "balanced", "packed"}
VALID_GROUP_TYPES = {"solo", "couple", "family", "friends"}
VALID_BUDGET_TIERS = {"budget", "mid", "luxury"}


def validate_trip_request(
    payload: Any,
    available_destinations: list[str] | None = None,
    default_days: int = 3,
    default_currency: str = "USD",
) -> tuple[dict[str, Any] | None, list[str]]:
    """
    Validate and lightly clean a trip planning JSON payload.

    Returns:
        (cleaned_data, errors)
        If errors is empty, cleaned_data contains safe typed values.
    """
    if not isinstance(payload, dict):
        return None, ["Request body must be a JSON object."]

    errors: list[str] = []

    # Destination (required)
    raw_destination = str(payload.get("destination", "")).strip()
    destination = raw_destination
    if not raw_destination:
        errors.append("Field 'destination' is required.")
    elif available_destinations:
        lookup = {name.lower(): name for name in available_destinations}
        if raw_destination.lower() not in lookup:
            options = ", ".join(available_destinations)
            errors.append(
                f"Destination '{raw_destination}' is not in the local dataset yet. "
                f"Available options: {options}."
            )
        else:
            destination = lookup[raw_destination.lower()]

    # Days (1..14)
    raw_days = payload.get("days", default_days)
    try:
        days = int(raw_days)
        if days < 1 or days > 14:
            errors.append("Field 'days' must be an integer between 1 and 14.")
    except (TypeError, ValueError):
        days = default_days
        errors.append("Field 'days' must be a valid integer.")

    # Budget (positive number)
    raw_budget = payload.get("budget")
    budget: float | None = None
    if raw_budget is None or raw_budget == "":
        errors.append("Field 'budget' is required (total trip budget).")
    else:
        try:
            budget = float(raw_budget)
            if budget <= 0:
                errors.append("Field 'budget' must be greater than 0.")
        except (TypeError, ValueError):
            errors.append("Field 'budget' must be a valid number.")

    # Interests (list of strings or comma-separated string)
    raw_interests = payload.get("interests", [])
    if isinstance(raw_interests, str):
        interests = [item.strip() for item in raw_interests.split(",") if item.strip()]
    elif isinstance(raw_interests, list):
        interests = [str(item).strip() for item in raw_interests if str(item).strip()]
    else:
        interests = []
        errors.append("Field 'interests' must be a list or comma-separated string.")

    # Optional traveler count
    raw_travelers = payload.get("travelers", 1)
    try:
        travelers = int(raw_travelers)
        if travelers < 1 or travelers > 20:
            errors.append("Field 'travelers' must be between 1 and 20.")
    except (TypeError, ValueError):
        travelers = 1
        errors.append("Field 'travelers' must be a valid integer.")

    # Optional pace
    pace = str(payload.get("pace", "balanced")).strip().lower()
    if pace not in VALID_PACES:
        errors.append(
            f"Field 'pace' must be one of: {', '.join(sorted(VALID_PACES))}."
        )

    # Optional group_type
    group_type = str(payload.get("group_type", "solo")).strip().lower()
    if group_type not in VALID_GROUP_TYPES:
        errors.append(
            f"Field 'group_type' must be one of: {', '.join(sorted(VALID_GROUP_TYPES))}."
        )

    # Optional preferred budget tier (optional override)
    raw_tier = payload.get("hotel_tier")
    hotel_tier: str | None = None
    if raw_tier is not None and str(raw_tier).strip() != "":
        hotel_tier = str(raw_tier).strip().lower()
        if hotel_tier not in VALID_BUDGET_TIERS:
            errors.append(
                f"Field 'hotel_tier' must be one of: {', '.join(sorted(VALID_BUDGET_TIERS))}."
            )

    # Optional start_date (YYYY-MM-DD)
    start_date_str = str(payload.get("start_date", "")).strip() or None
    if start_date_str:
        try:
            datetime.strptime(start_date_str, "%Y-%m-%d")
        except ValueError:
            errors.append("Field 'start_date' must use YYYY-MM-DD format.")

    # Currency (currently sample datasets are priced in USD)
    currency = str(payload.get("currency", default_currency)).strip().upper() or "USD"

    if errors:
        return None, errors

    cleaned = {
        "destination": destination,
        "days": days,
        "budget": round(budget, 2) if budget is not None else 0.0,
        "currency": currency,
        "interests": interests,
        "travelers": travelers,
        "pace": pace,
        "group_type": group_type,
        "hotel_tier": hotel_tier,
        "start_date": start_date_str,
    }
    return cleaned, []
