"""Destination research agent using fast Flash model routing."""

from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini
from google.adk.tools import google_search

from app.prompts import TRAVEL_CONSTITUTION
from app.retry_config import retry_config

destination_agent = Agent(
    name="DestinationAgent",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=retry_config,
    ),
    instruction=f"""{TRAVEL_CONSTITUTION}

## Role: Destination & Cultural Specialist
Research the customer's destination. Provide a concise summary (under 100 words)
covering top attractions, local etiquette/culture, and practical transit tips.""",
    tools=[google_search],
    output_key="destination_research",
)
