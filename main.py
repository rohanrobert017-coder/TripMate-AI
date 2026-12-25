"""
TripMate AI - FastAPI Application

Runs alongside the existing Flask app (app.py) without deleting or overwriting
any existing working files. Reuses CoordinatorAgent, config.py, database.py,
and utils/api_config.py directly.

Run locally inside your activated virtual environment:
    uvicorn main:app --reload

Interactive OpenAPI docs:
    http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agents.coordinator import CoordinatorAgent
from config import get_config
from database import is_database_url_configured, mask_database_url
from schemas import (
    ConfigStatusResponse,
    ErrorResponse,
    HealthResponse,
    TripDatesInfo,
    TripPlanRequest,
    TripPlanResponse,
)
from utils.api_config import format_api_key_messages, validate_api_keys

logger = logging.getLogger("tripmate.fastapi")


def _build_coordinator(cfg) -> CoordinatorAgent:
    """Create the shared CoordinatorAgent reusing existing project files."""
    return CoordinatorAgent(
        data_dir=cfg.DATA_DIR,
        models_dir=cfg.MODELS_DIR,
        openweather_api_key=cfg.OPENWEATHER_API_KEY,
        default_days=cfg.DEFAULT_TRIP_DAYS,
        default_currency=cfg.DEFAULT_CURRENCY,
        max_recommendations=cfg.MAX_RECOMMENDATIONS,
    )


def create_fastapi_app() -> FastAPI:
    """Initialise and configure the TripMate AI FastAPI application."""
    cfg = get_config()

    @asynccontextmanager
    async def lifespan(fastapi_app: FastAPI):
        # Safely validate optional API keys on startup (never logs secret values)
        report = validate_api_keys(
            values_override={
                "GEMINI_API_KEY": cfg.GEMINI_API_KEY,
                "OPENWEATHER_API_KEY": cfg.OPENWEATHER_API_KEY,
            },
            load_env=False,
        )
        fastapi_app.state.api_key_report = report
        for line in format_api_key_messages(report):
            if "[WARN]" in line:
                logger.warning(line.strip())
        yield

    fastapi_app = FastAPI(
        title=f"{cfg.APP_NAME} API",
        description=cfg.APP_TAGLINE,
        version=cfg.APP_VERSION,
        lifespan=lifespan,
    )

    # Store shared configuration, safe API key report, and CoordinatorAgent
    fastapi_app.state.config = cfg
    fastapi_app.state.api_key_report = validate_api_keys(
        values_override={
            "GEMINI_API_KEY": cfg.GEMINI_API_KEY,
            "OPENWEATHER_API_KEY": cfg.OPENWEATHER_API_KEY,
        },
        load_env=False,
    )
    fastapi_app.state.coordinator = _build_coordinator(cfg)

    # Configure CORS using the same origins defined in config.py / .env
    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @fastapi_app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Return clear, beginner-friendly Pydantic validation error messages."""
        formatted_errors = []
        for err in exc.errors():
            loc_parts = [str(part) for part in err.get("loc", []) if part != "body"]
            field_name = ".".join(loc_parts) if loc_parts else "request"
            message = err.get("msg", "Invalid value.")
            # Strip Pydantic's internal "Value error, " prefix for readability
            if message.startswith("Value error, "):
                message = message[len("Value error, ") :]
            formatted_errors.append({"field": field_name, "message": message})

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "status": "error",
                "message": "Request validation failed. Please fix the fields below.",
                "errors": formatted_errors,
            },
        )

    @fastapi_app.get("/", response_model=HealthResponse, tags=["System"])
    async def root():
        """Basic root endpoint confirming FastAPI is running."""
        return HealthResponse(
            app=cfg.APP_NAME,
            version=cfg.APP_VERSION,
            environment=cfg.ENV_NAME,
        )

    @fastapi_app.get("/api/health", response_model=HealthResponse, tags=["System"])
    async def health_check():
        """Confirm the FastAPI server is healthy."""
        return HealthResponse(
            app=cfg.APP_NAME,
            version=cfg.APP_VERSION,
            environment=cfg.ENV_NAME,
        )

    @fastapi_app.get(
        "/api/config-status",
        response_model=ConfigStatusResponse,
        tags=["System"],
    )
    async def config_status():
        """Return safe, non-secret status flags for DB, API keys, and datasets."""
        return ConfigStatusResponse(
            app=cfg.APP_NAME,
            environment=cfg.ENV_NAME,
            database_configured=is_database_url_configured(cfg.DATABASE_URL),
            database_url_masked=mask_database_url(cfg.DATABASE_URL),
            integrations_configured=cfg.get_integration_status(),
            api_key_validation=fastapi_app.state.api_key_report,
            available_destinations=fastapi_app.state.coordinator.data_store.list_destination_names(),
        )

    @fastapi_app.get("/api/destinations", tags=["Travel Planning"])
    async def list_destinations():
        """List available destinations from the local sample dataset."""
        return {
            "data_source": "local_sample_dataset",
            "destinations": fastapi_app.state.coordinator.list_destinations(),
        }

    @fastapi_app.post(
        "/api/plan-trip",
        response_model=TripPlanResponse,
        responses={
            400: {"model": ErrorResponse, "description": "Unsupported destination"},
            422: {"model": ErrorResponse, "description": "Validation error"},
        },
        tags=["Travel Planning"],
    )
    async def plan_trip(trip_request: TripPlanRequest):
        """
        Validate trip details with Pydantic and run the existing multi-agent
        CoordinatorAgent to generate a personalised travel plan.
        """
        coordinator: CoordinatorAgent = fastapi_app.state.coordinator
        trip_plan, errors = coordinator.plan_trip(trip_request.to_coordinator_payload())
        if errors:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "status": "error",
                    "message": "Unable to generate trip plan with the given input.",
                    "errors": [{"field": "destination", "message": msg} for msg in errors],
                },
            )

        return TripPlanResponse(
            source=trip_request.source,
            trip_dates=TripDatesInfo(
                start_date=trip_request.start_date.isoformat(),
                end_date=trip_request.end_date.isoformat(),
                days=trip_request.days,
            ),
            **trip_plan,
        )

    return fastapi_app


app = create_fastapi_app()
