import os
from pathlib import Path
from dotenv import load_dotenv
import certifi

# Fix macOS Python SSL certificate verification
os.environ["SSL_CERT_FILE"] = certifi.where()

# Ensure environment variables from app/.env are loaded
load_dotenv(Path(__file__).parent / ".env")

from google.adk.agents import Agent, SequentialAgent, ParallelAgent
from google.adk.models.google_llm import Gemini
from google.adk.runners import InMemoryRunner
from google.adk.tools import AgentTool, FunctionTool, google_search
from google.genai import types
from app.agents.activity_agent import activity_agent
from app.agents.concierge_agent import concierge_agent
from app.agents.destination_agent import destination_agent
from app.agents.travel_agent import travel_agent
from app.agents.weather_agent import weather_agent
from app.agents.aggregator_agent import aggregator_agent

# The ParallelAgent runs all its sub-agents simultaneously.
parallel_research_team = ParallelAgent(
    name="ParallelResearchTeam",
    sub_agents=[activity_agent, concierge_agent,destination_agent, travel_agent, weather_agent],
)

# This SequentialAgent defines the high-level workflow: run the parallel team first, then run the aggregator.
root_agent = SequentialAgent(
    name="ResearchSystem",
    sub_agents=[parallel_research_team, aggregator_agent],
)