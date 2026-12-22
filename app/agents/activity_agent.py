from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini      # <-- 1. Import Gemini
from google.adk.tools import google_search            # <-- 2. Import tools
from app.retry_config import retry_config             # <-- 3. Import your retry config

activity_agent = Agent(
    name="ActivityAgent",
    model=Gemini(
        model="gemini-3.5-flash-lite",
        retry_options=retry_config
    ),
    instruction="""Research for activities suggested based on the location that the customer is interested in. 
     Include 3 activities, a brief description of each, and keep the report concise (100 words).""",
    tools=[google_search],
    output_key="activity_research",  # The result will be stored with this key.
)
