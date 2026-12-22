"""Persistent session management and async background memory consolidation.

Provides:
- `DatabaseSessionService` (SQLite/PostgreSQL) or `VertexAiSessionService` for
  persistent multi-turn session state.
- `VertexAiMemoryBankService` or `InMemoryMemoryService` for long-term recall.
- Non-blocking `asyncio.create_task` memory ingestion with PII redaction.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any, Optional

from google.adk.memory import InMemoryMemoryService
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService

from app.observability.pii_redactor import redact_pii_text
from app.plugins.agentops_plugin import AgentOpsGuardrailPlugin

logger = logging.getLogger("concierge_travel.memory")

_BACKGROUND_TASKS: set[asyncio.Task[Any]] = set()


def create_session_service(db_url: Optional[str] = None) -> Any:
    """Create a persistent ADK SessionService.

    Uses `VertexAiSessionService` when `AGENT_ENGINE_ID` and `GCP_PROJECT_ID`
    are configured; otherwise defaults to `DatabaseSessionService` backed by
    SQLite (`sqlite+aiosqlite:///./travel_sessions.db`) or `SESSION_DB_URL`.
    """
    project_id = os.getenv("GCP_PROJECT_ID")
    location = os.getenv("GCP_LOCATION", "us-central1")
    agent_engine_id = os.getenv("AGENT_ENGINE_ID")

    if project_id and agent_engine_id:
        from google.adk.sessions import VertexAiSessionService

        return VertexAiSessionService(
            project=project_id,
            location=location,
            agent_engine_id=agent_engine_id,
        )

    resolved_url = db_url or os.getenv(
        "SESSION_DB_URL", "sqlite+aiosqlite:///./travel_sessions.db"
    )
    return DatabaseSessionService(db_url=resolved_url)


def create_memory_service() -> Any:
    """Create an ADK MemoryService (Vertex AI Memory Bank or InMemory)."""
    project_id = os.getenv("GCP_PROJECT_ID")
    location = os.getenv("GCP_LOCATION", "us-central1")
    agent_engine_id = os.getenv("AGENT_ENGINE_ID")

    if project_id and agent_engine_id:
        from google.adk.memory import VertexAiMemoryBankService

        return VertexAiMemoryBankService(
            project=project_id,
            location=location,
            agent_engine_id=agent_engine_id,
        )
    return InMemoryMemoryService()


async def _consolidate_session_async(memory_service: Any, session: Any) -> None:
    """Scrub PII from session events and persist to long-term memory."""
    try:
        for event in getattr(session, "events", []) or []:
            content = getattr(event, "content", None)
            for part in getattr(content, "parts", []) or []:
                if getattr(part, "text", None):
                    part.text = redact_pii_text(part.text)

        await memory_service.add_session_to_memory(session)
        logger.info(
            "Async memory consolidation completed",
            extra={
                "event": "memory_consolidation_complete",
                "session_id": getattr(session, "id", "unknown"),
            },
        )
    except Exception as exc:  # noqa: BLE001
        logger.error(
            "Async memory consolidation failed",
            extra={
                "event": "memory_consolidation_error",
                "error_type": type(exc).__name__,
            },
        )


def schedule_async_memory_consolidation(
    memory_service: Any, session: Any
) -> asyncio.Task[Any]:
    """Schedule non-blocking background memory consolidation for a session."""
    task = asyncio.create_task(_consolidate_session_async(memory_service, session))
    _BACKGROUND_TASKS.add(task)
    task.add_done_callback(_BACKGROUND_TASKS.discard)
    return task


def build_runner(app: Any) -> Runner:
    """Construct an ADK `Runner` wired with persistent sessions, memory, and plugins."""
    session_service = create_session_service()
    memory_service = create_memory_service()
    return Runner(
        app=app,
        session_service=session_service,
        memory_service=memory_service,
        plugins=[AgentOpsGuardrailPlugin()],
    )
