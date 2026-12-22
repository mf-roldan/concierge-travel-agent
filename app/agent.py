"""Root ADK application entrypoint with compaction, context caching, and plugins."""

from __future__ import annotations

import os
from pathlib import Path

import certifi
from dotenv import load_dotenv

os.environ["SSL_CERT_FILE"] = certifi.where()
load_dotenv(Path(__file__).parent / ".env")

from google.adk.agents import ParallelAgent, SequentialAgent
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps.app import App, EventsCompactionConfig

from app.agents.activity_agent import activity_agent
from app.agents.aggregator_agent import aggregator_agent
from app.agents.concierge_agent import concierge_agent
from app.agents.destination_agent import destination_agent
from app.agents.travel_agent import travel_agent
from app.agents.weather_agent import weather_agent
from app.observability.logging import configure_structured_logging
from app.observability.tracing import init_tracing
from app.plugins.agentops_plugin import AgentOpsGuardrailPlugin

configure_structured_logging()
init_tracing()

parallel_research_team = ParallelAgent(
    name="ParallelResearchTeam",
    sub_agents=[
        activity_agent,
        concierge_agent,
        destination_agent,
        travel_agent,
        weather_agent,
    ],
)

root_agent = SequentialAgent(
    name="ResearchSystem",
    sub_agents=[parallel_research_team, aggregator_agent],
)

app = App(
    name="concierge-travel-agent",
    root_agent=root_agent,
    context_cache_config=ContextCacheConfig(
        min_tokens=2048,
        ttl_seconds=600,
        cache_intervals=5,
    ),
    events_compaction_config=EventsCompactionConfig(
        compaction_interval=4,
        overlap_size=1,
    ),
    plugins=[AgentOpsGuardrailPlugin()],
)
