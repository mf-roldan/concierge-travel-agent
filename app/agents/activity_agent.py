"""Activity curation agent using fast Flash model routing."""

from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini
from google.adk.tools import google_search

from app.prompts import TRAVEL_CONSTITUTION
from app.retry_config import retry_config

activity_agent = Agent(
    name="ActivityAgent",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=retry_config,
    ),
    instruction=f"""{TRAVEL_CONSTITUTION}

## Role: Experiences & Activity Specialist
Recommend 3 tailored activities for the destination with a brief description of
each. Keep the report concise (under 100 words).""",
    tools=[google_search],
    output_key="activity_research",
)
