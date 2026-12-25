"""
TripMate AI - Trip Planning API Blueprint

Connects the multi-agent system (via CoordinatorAgent) to Flask API endpoints
without crowding app.py or altering existing Milestone 1 routes.
"""

from datetime import datetime

from flask import Blueprint, current_app, jsonify, request

trip_bp = Blueprint("trip_api", __name__, url_prefix="/api")


def _get_coordinator():
    """Retrieve the shared CoordinatorAgent stored on the Flask app."""
    return current_app.extensions["coordinator"]


@trip_bp.get("/destinations")
def get_destinations():
    """List available travel destinations from the local sample dataset."""
    coordinator = _get_coordinator()
    return jsonify(
        {
            "data_source": "local_sample_dataset",
            "destinations": coordinator.list_destinations(),
        }
    )


@trip_bp.post("/recommendations")
def create_recommendations():
    """Run Preference Analysis + ML Recommendation agents."""
    payload = request.get_json(silent=True)
    coordinator = _get_coordinator()
    result, errors = coordinator.get_recommendations(payload)
    if errors:
        return jsonify({"status": "error", "errors": errors}), 400
    return jsonify({"status": "ok", **result})


@trip_bp.get("/weather/<destination>")
def get_destination_weather(destination: str):
    """Run the Weather Agent (live API when configured, honest fallback otherwise)."""
    start_date = request.args.get("start_date", "").strip() or None
    if start_date:
        try:
            datetime.strptime(start_date, "%Y-%m-%d")
        except ValueError:
            return (
                jsonify(
                    {
                        "status": "error",
                        "errors": ["Query parameter 'start_date' must use YYYY-MM-DD format."],
                    }
                ),
                400,
            )

    coordinator = _get_coordinator()
    weather, error = coordinator.get_weather(destination, start_date=start_date)
    if error:
        return jsonify({"status": "error", "errors": [error]}), 404
    return jsonify({"status": "ok", "weather": weather})


@trip_bp.post("/plan-trip")
def plan_trip():
    """Execute the full multi-agent travel planning workflow."""
    payload = request.get_json(silent=True)
    coordinator = _get_coordinator()
    trip_plan, errors = coordinator.plan_trip(payload)
    if errors:
        return jsonify({"status": "error", "errors": errors}), 400
    return jsonify({"status": "ok", **trip_plan})
