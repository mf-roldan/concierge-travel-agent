"""Weather forecast agent using fast Flash model routing."""

from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini
from google.adk.tools import google_search

from app.prompts import TRAVEL_CONSTITUTION
from app.retry_config import retry_config

weather_agent = Agent(
    name="WeatherAgent",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=retry_config,
    ),
    instruction=f"""{TRAVEL_CONSTITUTION}

## Role: Weather & Packing Advisory Specialist
Check current weather conditions and seasonal forecasts for the destination and
dates. Include temperature ranges, precipitation likelihood, and any advisories.
Keep the report concise (under 100 words).""",
    tools=[google_search],
    output_key="weather_research",
)
