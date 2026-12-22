"""Custom ADK tools with strict schemas, guided error handling, and HITL hooks.

All tools operate on strictly synthetic catalog data for demonstration purposes.
"""

from __future__ import annotations

import hashlib
from typing import Any, Optional

from google.adk.tools import ToolContext
from pydantic import ValidationError

from app.schemas.travel import (
    BookingConfirmationOutput,
    BookingRequestInput,
    BudgetEstimateInput,
    BudgetEstimateOutput,
    FlightOption,
    FlightSearchInput,
    FlightSearchOutput,
)

# Synthetic flight catalog for deterministic, self-contained evaluation.
_SYNTHETIC_AIRLINES = [
    ("Skyline Air", "08:15", "14:40", 420.0),
    ("Pacific Breeze", "12:30", "19:05", 510.0),
    ("Horizon Express", "17:45", "23:55", 375.0),
]

_CABIN_MULTIPLIERS = {
    "economy": 1.0,
    "premium_economy": 1.45,
    "business": 2.6,
}


def search_verified_flights(
    origin_airport: str,
    destination_airport: str,
    departure_date: str,
    passengers: int = 1,
    cabin_class: str = "economy",
) -> dict[str, Any]:
    """Search synthetic verified flight options between two IATA airports.

    Validates all parameters against `FlightSearchInput` and returns structured
    `FlightSearchOutput` data. If inputs are invalid, returns a descriptive
    `recovery_hint` so the calling agent can self-correct without crashing.

    Args:
        origin_airport: 3-letter IATA departure airport code (e.g., 'SFO').
        destination_airport: 3-letter IATA arrival airport code (e.g., 'NRT').
        departure_date: Departure date formatted as 'YYYY-MM-DD'.
        passengers: Number of travelers (1 to 9). Defaults to 1.
        cabin_class: One of 'economy', 'premium_economy', or 'business'.

    Returns:
        Dictionary matching `FlightSearchOutput` containing `status`, `flights`,
        and optional `error_message` and `recovery_hint`.
    """
    try:
        validated = FlightSearchInput(
            origin_airport=origin_airport,
            destination_airport=destination_airport,
            departure_date=departure_date,
            passengers=passengers,
            cabin_class=cabin_class,  # type: ignore[arg-type]
        )
    except ValidationError as exc:
        return FlightSearchOutput(
            status="error",
            error_message=f"Invalid flight search parameters: {exc.errors()[0]['msg']}",
            recovery_hint=(
                "Provide 3-letter IATA codes (e.g., 'SFO', 'NRT'), date in YYYY-MM-DD "
                "format, passengers between 1 and 9, and cabin_class in "
                "{'economy', 'premium_economy', 'business'}."
            ),
        ).model_dump()

    if validated.origin_airport == validated.destination_airport:
        return FlightSearchOutput(
            status="error",
            error_message="Origin and destination airports cannot be the same.",
            recovery_hint="Ask the traveler for a distinct destination airport code.",
        ).model_dump()

    multiplier = _CABIN_MULTIPLIERS[validated.cabin_class]
    flights = []
    for idx, (airline, dep, arr, base_fare) in enumerate(_SYNTHETIC_AIRLINES, start=1):
        flight_id = f"FL-{validated.origin_airport}-{validated.destination_airport}-{idx:02d}"
        total = round(base_fare * multiplier * validated.passengers, 2)
        flights.append(
            FlightOption(
                flight_id=flight_id,
                airline=airline,
                origin=validated.origin_airport,
                destination=validated.destination_airport,
                departure_time=dep,
                arrival_time=arr,
                cabin_class=validated.cabin_class,
                total_price_usd=total,
            )
        )

    return FlightSearchOutput(status="success", flights=flights).model_dump()


def estimate_trip_budget(
    flight_cost_usd: float,
    nights: int,
    nightly_hotel_usd: float,
    daily_activity_usd: float = 100.0,
    travelers: int = 1,
    max_budget_usd: Optional[float] = None,
) -> dict[str, Any]:
    """Calculate a deterministic trip budget breakdown and check budget ceiling.

    Args:
        flight_cost_usd: Total round-trip flight cost in USD.
        nights: Number of lodging nights (1 to 60).
        nightly_hotel_usd: Nightly lodging rate in USD.
        daily_activity_usd: Daily per-person food and activity allowance in USD.
        travelers: Number of travelers (1 to 9).
        max_budget_usd: Optional maximum budget ceiling in USD.

    Returns:
        Dictionary matching `BudgetEstimateOutput` with itemized costs and
        `within_budget` boolean when `max_budget_usd` is provided.
    """
    try:
        validated = BudgetEstimateInput(
            flight_cost_usd=flight_cost_usd,
            nights=nights,
            nightly_hotel_usd=nightly_hotel_usd,
            daily_activity_usd=daily_activity_usd,
            travelers=travelers,
            max_budget_usd=max_budget_usd,
        )
    except ValidationError as exc:
        return BudgetEstimateOutput(
            status="error",
            error_message=f"Invalid budget inputs: {exc.errors()[0]['msg']}",
            recovery_hint="Ensure nights is 1-60, travelers is 1-9, and all costs are >= 0.",
        ).model_dump()

    lodging_total = round(validated.nights * validated.nightly_hotel_usd, 2)
    activities_total = round(
        validated.nights * validated.daily_activity_usd * validated.travelers, 2
    )
    grand_total = round(validated.flight_cost_usd + lodging_total + activities_total, 2)

    within_budget: Optional[bool] = None
    remaining: Optional[float] = None
    if validated.max_budget_usd is not None:
        remaining = round(validated.max_budget_usd - grand_total, 2)
        within_budget = remaining >= 0.0

    return BudgetEstimateOutput(
        status="success",
        flight_total_usd=round(validated.flight_cost_usd, 2),
        lodging_total_usd=lodging_total,
        activities_total_usd=activities_total,
        grand_total_usd=grand_total,
        within_budget=within_budget,
        remaining_budget_usd=remaining,
    ).model_dump()


def save_traveler_preference(
    preference_key: str,
    preference_value: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Persist a traveler preference into the ADK session state.

    Args:
        preference_key: Category name (e.g., 'dietary', 'seat_preference', 'pace').
        preference_value: Traveler preference value (e.g., 'vegetarian', 'aisle').
        tool_context: ADK ToolContext providing access to persistent session state.

    Returns:
        Confirmation dictionary with the stored key and value.
    """
    cleaned_key = preference_key.strip().lower().replace(" ", "_")
    cleaned_val = preference_value.strip()
    if not cleaned_key or not cleaned_val:
        return {
            "status": "error",
            "error_message": "Both preference_key and preference_value must be non-empty.",
            "recovery_hint": "Ask the user to clarify their preference before saving.",
        }

    prefs = dict(tool_context.state.get("traveler_preferences", {}))
    prefs[cleaned_key] = cleaned_val
    tool_context.state["traveler_preferences"] = prefs
    return {"status": "saved", "preference_key": cleaned_key, "preference_value": cleaned_val}


def reserve_travel_booking(
    flight_id: str,
    hotel_name: str,
    total_amount_usd: float,
    traveler_name: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Execute a high-stakes travel booking with mandatory Human-in-the-Loop approval.

    Uses ADK's `tool_context.request_confirmation(...)` to pause execution and
    require explicit human confirmation before finalizing any financial charge.

    Args:
        flight_id: Selected synthetic flight identifier (e.g., 'FL-SFO-NRT-01').
        hotel_name: Selected hotel or lodging name.
        total_amount_usd: Total booking cost in USD (must be > 0).
        traveler_name: Primary traveler name for the reservation.
        tool_context: ADK ToolContext for HITL confirmation and session state.

    Returns:
        Dictionary matching `BookingConfirmationOutput`.
    """
    try:
        validated = BookingRequestInput(
            flight_id=flight_id,
            hotel_name=hotel_name,
            total_amount_usd=total_amount_usd,
            traveler_name=traveler_name,
        )
    except ValidationError as exc:
        return BookingConfirmationOutput(
            status="error",
            message=f"Invalid booking request: {exc.errors()[0]['msg']}",
            recovery_hint="Verify flight_id, hotel_name, traveler_name, and positive total_amount_usd.",
        ).model_dump()

    confirmation = getattr(tool_context, "tool_confirmation", None)
    if confirmation is None:
        tool_context.request_confirmation(
            hint=(
                f"Confirm travel booking for {validated.traveler_name}: "
                f"flight {validated.flight_id} + {validated.hotel_name} "
                f"for ${validated.total_amount_usd:.2f} USD."
            ),
            payload=validated.model_dump(),
        )
        return BookingConfirmationOutput(
            status="pending_confirmation",
            total_charged_usd=0.0,
            message="Booking paused awaiting explicit human confirmation.",
            recovery_hint="Wait for the user to approve or reject the confirmation prompt.",
        ).model_dump()

    if not getattr(confirmation, "confirmed", False):
        return BookingConfirmationOutput(
            status="rejected",
            total_charged_usd=0.0,
            message="Booking was declined by the user. No charges were made.",
            recovery_hint="Ask the user if they would like to modify the itinerary or budget.",
        ).model_dump()

    digest = hashlib.sha256(
        f"{validated.flight_id}:{validated.hotel_name}:{validated.traveler_name}".encode("utf-8")
    ).hexdigest()[:8].upper()
    confirmation_code = f"TRV-{digest}"

    bookings = list(tool_context.state.get("confirmed_bookings", []))
    bookings.append({"confirmation_code": confirmation_code, **validated.model_dump()})
    tool_context.state["confirmed_bookings"] = bookings

    return BookingConfirmationOutput(
        status="confirmed",
        confirmation_code=confirmation_code,
        total_charged_usd=validated.total_amount_usd,
        message=f"Synthetic reservation {confirmation_code} confirmed.",
    ).model_dump()
