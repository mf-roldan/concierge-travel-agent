"""Concierge agent: captures traveler preferences and preloads long-term memory."""

from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini
from google.adk.tools.preload_memory_tool import PreloadMemoryTool

from app.prompts import TRAVEL_CONSTITUTION
from app.retry_config import retry_config
from app.tools.travel_tools import save_traveler_preference

concierge_agent = Agent(
    name="ConciergeAgent",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=retry_config,
    ),
    instruction=f"""{TRAVEL_CONSTITUTION}

## Role: Traveler Profile & Preference Specialist
Extract the traveler's profile, constraints, budget ceiling, dietary/accessibility
needs, and pace preferences. Always persist newly discovered preferences using
`save_traveler_preference` so future turns and trips remember them.
Keep your summary concise (under 100 words).""",
    tools=[PreloadMemoryTool(), save_traveler_preference],
    output_key="concierge_output",
)
