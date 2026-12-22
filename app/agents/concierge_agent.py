from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini      # <-- 1. Import Gemini
from google.adk.tools import google_search            # <-- 2. Import tools
from app.retry_config import retry_config             # <-- 3. Import your retry config

concierge_agent = Agent(
    name="ConciergeAgent",
    model=Gemini(
        model="gemini-3.5-flash-lite",
        retry_options=retry_config
    ),
    instruction="""You are a helpful concierge agent. 
    Use to gather traveler profiles, constraints, budgets, and personalized preferences""",
    tools=[google_search],
    output_key="concierge_output",  # The result will be stored with this key.
)