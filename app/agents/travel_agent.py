from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini      # <-- 1. Import Gemini
from google.adk.tools import google_search            # <-- 2. Import tools
from app.retry_config import retry_config             # <-- 3. Import your retry config

travel_agent = Agent(
    name="TravelAgent",
    model=Gemini(
        model="gemini-3.5-flash-lite",
        retry_options=retry_config
    ),
    instruction="""Research for flights using departure and destination information, including dates and people included. 
    Give 3 options for flights, including airline, departure and arrival times, and price. Keep the report concise (100 words).""",
    tools=[google_search],
    output_key="travel_research",  # The result will be stored with this key.
)