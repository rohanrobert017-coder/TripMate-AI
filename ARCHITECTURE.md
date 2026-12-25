# TripMate AI – System Architecture

This document defines the multi-agent architecture for **TripMate AI – Intelligent Multi-Agent Travel Planning and Recommendation System**.

---

## 1. High-Level Architecture Diagram

```mermaid
flowchart TD
    User["User (Web Browser)"] --> UI["Frontend UI (templates/ + static/)"]
    UI --> API["Flask Web Server & API Layer (app.py)"]
    API --> Config["Configuration Loader (config.py + .env)"]
    API --> Orchestrator["Orchestrator / Coordinator Agent"]

    subgraph Agents["Multi-Agent Layer (agents/)"]
        Orchestrator --> Pref["Preference Analysis Agent"]
        Orchestrator --> Rec["Recommendation Agent (ML)"]
        Orchestrator --> Budget["Budget Optimization Agent"]
        Orchestrator --> Weather["Weather & Season Agent"]
        Orchestrator --> Itinerary["Itinerary Builder Agent"]
    end

    subgraph Resources["Data, ML & External Services"]
        Data[("Travel Datasets (data/)")]
        Models[("Saved Models (models/)")]
        ExtAPI["External APIs (Weather / Maps / LLM)"]
    end

    Rec --> Data
    Rec --> Models
    Budget --> Data
    Weather --> ExtAPI
    Itinerary --> ExtAPI
    Itinerary --> Orchestrator
    Orchestrator --> API
```

---

## 2. Request & Planning Sequence

```mermaid
sequenceDiagram
    actor User
    participant Web as Flask App (app.py)
    participant Coord as Coordinator Agent
    participant Rec as Recommendation Agent
    participant Bud as Budget Agent
    participant Wea as Weather Agent
    participant Itin as Itinerary Agent

    User->>Web: Submit destination, days, budget, interests
    Web->>Coord: Validate request & dispatch trip plan job
    Coord->>Rec: Rank matching attractions & hotels
    Rec-->>Coord: Top recommended places with similarity scores
    Coord->>Wea: Check seasonal/weather notes
    Wea-->>Coord: Weather guidance
    Coord->>Bud: Allocate daily budget & filter costs
    Bud-->>Coord: Cost-balanced selection
    Coord->>Itin: Schedule morning / afternoon / evening plan
    Itin-->>Coord: Day-by-day itinerary JSON
    Coord-->>Web: Combined trip plan + summary
    Web-->>User: Display interactive itinerary
```

---

## 3. Responsibilities of Each Agent (Planned in `agents/`)

| Agent | Planned File | Responsibility | Key Inputs | Key Outputs |
|---|---|---|---|---|
| **Coordinator Agent** | `agents/coordinator.py` | Orchestrates all specialist agents and merges their outputs into one response. | Validated user trip request | Final structured trip plan |
| **Preference Agent** | `agents/preference_agent.py` | Extracts and normalizes traveler interests, pace, group type, and constraints. | Raw user preferences | Clean preference profile |
| **Recommendation Agent** | `agents/recommendation_agent.py` | Uses `scikit-learn` (e.g., TF-IDF / cosine similarity) and `pandas` to rank destinations, attractions, and stays. | Preference profile + datasets | Ranked recommendations + scores |
| **Budget Agent** | `agents/budget_agent.py` | Estimates total trip cost and balances accommodation, food, transport, and activities within budget. | Ranked places + budget limit | Budget breakdown + filtered picks |
| **Weather Agent** | `agents/weather_agent.py` | Checks forecast/seasonal tips via OpenWeather API (or falls back to seasonal dataset rules). | Destination + travel dates | Weather summary & packing tips |
| **Itinerary Agent** | `agents/itinerary_agent.py` | Organizes approved places into a balanced day-by-day schedule (morning, afternoon, evening). | Filtered places + weather + days | Day-wise itinerary |

---

## 4. Layer Breakdown

1. **Presentation Layer (`templates/`, `static/`)**
   - Clean HTML/CSS/JS frontend served by Flask.
   - Milestone 1 provides a starter status dashboard showing server health and planned agent modules.
2. **Application & API Layer (`app.py`)**
   - Uses the Flask **application factory pattern** (`create_app()`), making testing and future scaling easy.
   - Current starter routes:
     - `GET /` — renders the TripMate AI starter dashboard (`templates/index.html`).
     - `GET /api/health` — confirms the server is online and reports app name, version, and environment.
     - `GET /api/config-status` — displays safe non-secret settings and boolean flags showing which API keys are configured.
   - Planned future route:
     - `POST /api/plan-trip` — triggers the Coordinator Agent to build a complete itinerary.
3. **Configuration Layer (`config.py`, `.env.example`, `.env`)**
   - Centralizes all environment settings (`development`, `testing`, `production`).
   - Ensures secret API keys live only in `.env` (ignored by Git) and never inside Python source code.
4. **Multi-Agent Layer (`agents/`)**
   - Independent, focused Python modules so each agent can be developed, tested, and improved separately.
5. **Data & ML Layer (`data/`, `models/`, `utils/`)**
   - Stores CSV/JSON travel datasets in `data/`, trained `joblib` models in `models/`, and shared preprocessing helpers in `utils/`.
6. **Testing Layer (`tests/`)**
   - Contains automated checks (starting with `tests/test_app.py`) to verify routes and configuration before moving to the next milestone.

---

## 5. Security & Design Principles

- **No hardcoded secrets:** API keys and `SECRET_KEY` are loaded from environment variables via `python-dotenv`.
- **Safe status endpoints:** `/api/config-status` only returns `true`/`false` flags — never actual key values.
- **Modular separation:** Web routes stay thin in `app.py`; business logic and AI agents live inside `agents/` and `utils/`.
- **Graceful fallbacks:** Optional external APIs are flagged clearly so TripMate AI can still work offline with local datasets during development.
