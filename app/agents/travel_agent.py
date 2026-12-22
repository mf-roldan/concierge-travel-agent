"""Travel logistics agent: searches verified flights and estimates trip budgets."""

from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini

from app.prompts import TRAVEL_CONSTITUTION
from app.retry_config import retry_config
from app.tools.travel_tools import estimate_trip_budget, search_verified_flights

travel_agent = Agent(
    name="TravelAgent",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=retry_config,
    ),
    instruction=f"""{TRAVEL_CONSTITUTION}

## Role: Flight & Budget Logistics Specialist
Use `search_verified_flights` with 3-letter IATA codes and YYYY-MM-DD dates to
find 3 flight options. Use `estimate_trip_budget` when lodging or budget ceilings
are provided. If a tool returns an error, follow its `recovery_hint`.
Keep your report concise (under 120 words).""",
    tools=[search_verified_flights, estimate_trip_budget],
    output_key="travel_research",
)
