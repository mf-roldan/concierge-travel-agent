from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini      # <-- 1. Import Gemini
from google.adk.tools import google_search            # <-- 2. Import tools
from app.retry_config import retry_config             # <-- 3. Import your retry config

weather_agent = Agent(
    name="WeatherAgent",
    model=Gemini(
        model="gemini-3.5-flash-lite",
        retry_options=retry_config
    ),
    instruction="""
    Research for current weather conditions or forecasts for a specific travel destination based on the duration of the visit. Include temperature, precipitation, and any relevant weather warnings or advisories. Keep the report concise (100 words).""",
    tools=[google_search],
    output_key="weather_research",  # The result will be stored with this key.
)