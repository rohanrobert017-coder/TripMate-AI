# TripMate AI – Intelligent Multi-Agent Travel Planning and Recommendation System

## Milestone 1: Environment Setup & Dependency Installation (Windows)

### 1. Check Python Installation
```powershell
python --version
# If Windows opens the Microsoft Store or fails, use:
py --version
# Or check installed paths:
where.exe python
```

### 2. Navigate to the Project Folder
```powershell
cd "C:\Users\tania\Downloads\TripMate AI"
```

### 3. Create the Virtual Environment
```powershell
python -m venv venv
```

### 4. Activate the Virtual Environment
- **PowerShell:**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **Command Prompt (cmd):**
  ```bat
  venv\Scripts\activate.bat
  ```

> If PowerShell blocks script execution, run this once for your user account:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### 5. Install Required Dependencies
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 6. Verify the Environment
```powershell
python verify_env.py
```

## Project Folder Structure
```text
TripMate AI/
├── agents/          # Multi-agent modules (itinerary, budget, recommender, etc.)
├── data/            # Travel datasets (destinations, hotels, attractions)
├── models/          # Saved scikit-learn ML models
├── static/
│   ├── css/         # Stylesheets
│   └── js/          # Client-side JavaScript
├── templates/       # Flask HTML templates
├── tests/           # Test scripts
├── utils/           # Shared helper utilities
├── venv/            # Python virtual environment (ignored by Git)
├── .gitignore       # Files excluded from version control
├── ARCHITECTURE.md  # Multi-agent system architecture diagrams & design
├── README.md        # Setup instructions & milestone documentation
├── app.py           # Flask starter application (factory pattern)
├── config.py        # Centralized environment-based configuration
├── requirements.txt # Python package dependencies
├── routes/          # Flask Blueprint API routes
│   └── trip_routes.py
└── verify_env.py    # Environment verification script
```

---

## Milestone 2: Multi-Agent System & Flask Blueprint Integration

### Implemented Modules
- **Sample Datasets (`data/`):** `destinations.csv` (6 cities), `attractions.csv` (36 places), `hotels.csv` (18 stays). All prices and seasonal notes are **sample local dataset estimates** in USD.
- **Utilities (`utils/`):**
  - `data_loader.py` — loads and cleans CSV datasets using `pandas`.
  - `validators.py` — validates trip requests (destination, days, budget, interests, dates, pace, group type).
- **Agents (`agents/`):**
  - `preference_agent.py` — normalizes interests, infers hotel tier, builds search queries.
  - `recommendation_agent.py` — TF-IDF + cosine similarity (`scikit-learn`), cached with `joblib` in `models/`.
  - `budget_agent.py` — estimates stay, food, transport, and activity costs and flags shortfalls honestly.
  - `weather_agent.py` — queries live OpenWeather API when `OPENWEATHER_API_KEY` is configured; otherwise returns clearly labeled seasonal fallback guidance (never fabricated live data).
  - `itinerary_agent.py` — arranges approved places into morning / afternoon / evening day-by-day plans.
  - `coordinator.py` — orchestrates all five specialist agents in sequence.
- **Flask Blueprint (`routes/`):**
  - `routes/trip_routes.py` registers new `/api/*` endpoints while preserving all 4 Milestone 1 routes (`/`, `/api/health`, `/api/config-status`, `/api/agents`).

### API Endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | Starter status dashboard |
| `GET` | `/api/health` | Server health check |
| `GET` | `/api/config-status` | Safe non-secret config & API key flags |
| `GET` | `/api/agents` | Lists all 6 agents and their status |
| `GET` | `/api/destinations` | Lists available sample destinations |
| `POST` | `/api/recommendations` | Preference + ML Recommendation results |
| `GET` | `/api/weather/<destination>` | Live OpenWeather data or seasonal fallback |
| `POST` | `/api/plan-trip` | Full multi-agent trip plan |

### Sample Request (`POST /api/plan-trip`)
```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:5000/api/plan-trip" `
  -ContentType "application/json" `
  -Body '{"destination":"Paris","days":3,"budget":1100,"interests":["art","food"],"travelers":2,"pace":"balanced","group_type":"couple"}'
```

### Run All Automated Tests
```powershell
python -m unittest discover -s tests -v
```
