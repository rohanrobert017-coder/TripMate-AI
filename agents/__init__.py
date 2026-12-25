"""
TripMate AI - Multi-Agent Package

Contains the Coordinator Agent and all five specialist agents defined in
ARCHITECTURE.md.
"""

PLANNED_AGENTS = [
    {
        "name": "Coordinator Agent",
        "role": "Orchestrates all agents and combines the final trip plan",
        "status": "ready",
    },
    {
        "name": "Preference Agent",
        "role": "Interprets traveler interests, pace, and trip constraints",
        "status": "ready",
    },
    {
        "name": "Recommendation Agent",
        "role": "Ranks attractions and stays using scikit-learn similarity models",
        "status": "ready",
    },
    {
        "name": "Budget Agent",
        "role": "Balances lodging, food, transport, and activities within budget",
        "status": "ready",
    },
    {
        "name": "Weather Agent",
        "role": "Provides live OpenWeather data (when key is set) or seasonal guidance",
        "status": "ready",
    },
    {
        "name": "Itinerary Agent",
        "role": "Builds a structured day-by-day schedule",
        "status": "ready",
    },
]
