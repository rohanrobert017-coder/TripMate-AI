"""
TripMate AI - Pydantic Request and Response Schemas (FastAPI)

Defines clear input validation rules and response structures for the
TripMate AI FastAPI application.
"""

from datetime import date
import math
from typing import Any, Literal

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class TripPlanRequest(BaseModel):
    """Validated input payload for POST /api/plan-trip."""

    model_config = ConfigDict(
        populate_by_name=True,
        str_strip_whitespace=True,
        json_schema_extra={
            "example": {
                "source": "Mumbai",
                "destination": "Paris",
                "start_date": "2026-05-15",
                "end_date": "2026-05-17",
                "travelers": 2,
                "budget": 1100,
                "interests": ["art", "food", "romance"],
                "pace": "balanced",
                "group_type": "couple",
                "currency": "USD",
            }
        },
    )

    source: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Origin city or starting location.",
    )
    destination: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Target travel destination city.",
    )
    start_date: date = Field(
        ...,
        description="Trip start date in YYYY-MM-DD format.",
    )
    end_date: date = Field(
        ...,
        description="Trip end date in YYYY-MM-DD format (inclusive).",
    )
    travelers: int = Field(
        ...,
        ge=1,
        le=20,
        validation_alias=AliasChoices("travelers", "travellers"),
        description="Number of travelers (1 to 20). Accepts 'travelers' or 'travellers'.",
    )
    budget: float = Field(
        ...,
        gt=0,
        description="Total trip budget (must be greater than 0).",
    )
    interests: list[str] = Field(
        default_factory=list,
        description="Optional list of traveler interests (e.g., ['art', 'food']).",
    )
    pace: Literal["relaxed", "balanced", "packed"] = Field(
        default="balanced",
        description="Preferred itinerary pace.",
    )
    group_type: Literal["solo", "couple", "family", "friends"] = Field(
        default="solo",
        description="Travel group style.",
    )
    hotel_tier: Literal["budget", "mid", "luxury"] | None = Field(
        default=None,
        description="Optional preferred hotel tier override.",
    )
    currency: str = Field(
        default="USD",
        min_length=3,
        max_length=3,
        description="Three-letter ISO currency code (sample datasets are priced in USD).",
    )

    @field_validator("source", "destination")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Must contain at least 2 non-whitespace characters.")
        return cleaned

    @field_validator("budget")
    @classmethod
    def budget_must_be_finite(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("Budget must be a finite positive number.")
        return round(value, 2)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned.isalpha() or len(cleaned) != 3:
            raise ValueError("Currency must be a 3-letter code such as 'USD' or 'INR'.")
        return cleaned

    @field_validator("interests", mode="before")
    @classmethod
    def normalize_interests(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        raise ValueError("Interests must be a list of strings or a comma-separated string.")

    @model_validator(mode="after")
    def validate_trip_dates(self) -> "TripPlanRequest":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        total_days = (self.end_date - self.start_date).days + 1
        if total_days > 14:
            raise ValueError("Trip duration cannot exceed 14 days.")
        return self

    @property
    def days(self) -> int:
        """Total inclusive number of trip days."""
        return (self.end_date - self.start_date).days + 1

    def to_coordinator_payload(self) -> dict[str, Any]:
        """Convert validated fields into the dictionary expected by CoordinatorAgent."""
        return {
            "destination": self.destination,
            "days": self.days,
            "budget": self.budget,
            "currency": self.currency,
            "interests": self.interests,
            "travelers": self.travelers,
            "pace": self.pace,
            "group_type": self.group_type,
            "hotel_tier": self.hotel_tier,
            "start_date": self.start_date.isoformat(),
        }


class TripDatesInfo(BaseModel):
    start_date: str
    end_date: str
    days: int


class TripPlanResponse(BaseModel):
    """Structured response returned by POST /api/plan-trip."""

    status: Literal["ok"] = "ok"
    source: str
    trip_dates: TripDatesInfo
    coordinator: str
    workflow_steps: list[str]
    destination_overview: dict[str, Any]
    preferences: dict[str, Any]
    recommendations: dict[str, Any]
    weather: dict[str, Any]
    budget_plan: dict[str, Any]
    itinerary: dict[str, Any]
    data_notices: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    app: str
    framework: str = "FastAPI"
    version: str
    environment: str


class ConfigStatusResponse(BaseModel):
    app: str
    framework: str = "FastAPI"
    environment: str
    database_configured: bool
    database_url_masked: str
    integrations_configured: dict[str, bool]
    api_key_validation: dict[str, dict[str, Any]]
    available_destinations: list[str]


class ValidationErrorItem(BaseModel):
    field: str
    message: str


class ErrorResponse(BaseModel):
    status: Literal["error"] = "error"
    message: str
    errors: list[ValidationErrorItem]
