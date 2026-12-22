"""Explicit JSON schemas for tool inputs, outputs, and structured itineraries."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class FlightSearchInput(BaseModel):
    """Validated input schema for searching synthetic flight options."""

    origin_airport: str = Field(
        ...,
        min_length=3,
        max_length=3,
        description="3-letter IATA airport code for departure (e.g., 'SFO').",
    )
    destination_airport: str = Field(
        ...,
        min_length=3,
        max_length=3,
        description="3-letter IATA airport code for arrival (e.g., 'NRT').",
    )
    departure_date: str = Field(
        ...,
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        description="Departure date in ISO-8601 format (YYYY-MM-DD).",
    )
    passengers: int = Field(
        default=1,
        ge=1,
        le=9,
        description="Number of passengers (1 to 9).",
    )
    cabin_class: Literal["economy", "premium_economy", "business"] = Field(
        default="economy",
        description="Requested cabin class.",
    )

    @field_validator("origin_airport", "destination_airport")
    @classmethod
    def uppercase_iata(cls, value: str) -> str:
        """Normalize IATA codes to uppercase alphabetic characters."""
        cleaned = value.strip().upper()
        if not cleaned.isalpha():
            raise ValueError("IATA airport code must contain only letters (e.g., 'SFO').")
        return cleaned


class FlightOption(BaseModel):
    """Structured flight quote returned to the travel agent."""

    flight_id: str = Field(..., description="Unique synthetic flight identifier.")
    airline: str = Field(..., description="Operating carrier name.")
    origin: str = Field(..., description="Departure IATA code.")
    destination: str = Field(..., description="Arrival IATA code.")
    departure_time: str = Field(..., description="Local departure time (HH:MM).")
    arrival_time: str = Field(..., description="Local arrival time (HH:MM).")
    cabin_class: str = Field(..., description="Cabin class for this fare.")
    total_price_usd: float = Field(..., ge=0.0, description="Total price in USD.")


class FlightSearchOutput(BaseModel):
    """Structured output wrapper for flight search results."""

    status: Literal["success", "error"]
    flights: list[FlightOption] = Field(default_factory=list)
    error_message: Optional[str] = None
    recovery_hint: Optional[str] = None


class BudgetEstimateInput(BaseModel):
    """Validated input schema for estimating total trip cost."""

    flight_cost_usd: float = Field(..., ge=0.0, description="Estimated flight cost in USD.")
    nights: int = Field(..., ge=1, le=60, description="Number of lodging nights.")
    nightly_hotel_usd: float = Field(..., ge=0.0, description="Estimated hotel rate per night.")
    daily_activity_usd: float = Field(
        default=100.0, ge=0.0, description="Estimated daily food and activity spend in USD."
    )
    travelers: int = Field(default=1, ge=1, le=9, description="Number of travelers.")
    max_budget_usd: Optional[float] = Field(
        default=None, ge=0.0, description="Optional traveler budget ceiling in USD."
    )


class BudgetEstimateOutput(BaseModel):
    """Structured output schema for trip budget breakdown."""

    status: Literal["success", "error"]
    flight_total_usd: float = 0.0
    lodging_total_usd: float = 0.0
    activities_total_usd: float = 0.0
    grand_total_usd: float = 0.0
    within_budget: Optional[bool] = None
    remaining_budget_usd: Optional[float] = None
    error_message: Optional[str] = None
    recovery_hint: Optional[str] = None


class BookingRequestInput(BaseModel):
    """Validated input schema for high-stakes travel reservation."""

    flight_id: str = Field(..., min_length=3, description="Selected flight_id from search.")
    hotel_name: str = Field(..., min_length=2, description="Selected lodging property name.")
    total_amount_usd: float = Field(..., gt=0.0, description="Total booking charge in USD.")
    traveler_name: str = Field(..., min_length=2, description="Primary traveler full name.")


class BookingConfirmationOutput(BaseModel):
    """Structured output schema for reservation execution."""

    status: Literal["confirmed", "pending_confirmation", "rejected", "error"]
    confirmation_code: Optional[str] = None
    total_charged_usd: float = 0.0
    message: str
    recovery_hint: Optional[str] = None
