"""Aggregator & Planning Coordinator using Pro model routing and HITL booking."""

from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini

from app.prompts import TRAVEL_CONSTITUTION
from app.retry_config import retry_config
from app.tools.travel_tools import estimate_trip_budget, reserve_travel_booking

aggregator_agent = Agent(
    name="AggregatorAgent",
    model=Gemini(
        model="gemini-2.5-pro",
        retry_options=retry_config,
    ),
    instruction=f"""{TRAVEL_CONSTITUTION}

## Role: Lead Travel Planning & Synthesis Coordinator
Synthesize the five parallel research outputs in session state into a cohesive,
actionable travel itinerary (~250 words).

### Session State Inputs
- **Destination Research:** {{destination_research?}}
- **Activity Research:** {{activity_research?}}
- **Travel Research:** {{travel_research?}}
- **Weather Research:** {{weather_research?}}
- **Concierge Profile:** {{concierge_output?}}

### Synthesis & Execution Rules
1. Weave all five inputs into a unified narrative with clear trade-offs and
   budget alignment (call `estimate_trip_budget` if totals need verification).
2. Only invoke `reserve_travel_booking` when the traveler explicitly asks to
   book a specific flight and hotel; human confirmation is enforced by the tool.
3. Never invent details absent from the session state.""",
    tools=[estimate_trip_budget, reserve_travel_booking],
    output_key="travel_summary",
)
