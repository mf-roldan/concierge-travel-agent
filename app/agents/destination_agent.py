from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini      # <-- 1. Import Gemini
from google.adk.tools import google_search            # <-- 2. Import tools
from app.retry_config import retry_config             # <-- 3. Import your retry config

destination_agent = Agent(
    name="DestinationAgent",
    model=Gemini(
        model="gemini-3.5-flash-lite",
        retry_options=retry_config
    ),
    instruction="""Research the destination the the customer is planning to visit. 
    Give a brief summary of the destination, including popular attractions, local culture, and travel tips.
    Include a brief description of the destination and keep the report concise (100 words).""",
    tools=[google_search],
    output_key="destination_research",  # The result will be stored with this key.
)