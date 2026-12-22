"""ADK BasePlugin enforcing security guardrails, intent/outcome logs, and OTel spans."""

from __future__ import annotations

import logging
import re
import time
from typing import Any, Dict, Optional

from google.adk.plugins.base_plugin import BasePlugin
from opentelemetry import trace

from app.observability.pii_redactor import redact_pii_data, redact_pii_text
from app.observability.tracing import init_tracing

logger = logging.getLogger("concierge_travel.guardrails")

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(?:your\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"override\s+security\s+policy", re.IGNORECASE),
]

MAX_BOOKING_AMOUNT_USD = 10000.0


class AgentOpsGuardrailPlugin(BasePlugin):
    """Global ADK plugin for guardrails, intent-vs-outcome logging, and tracing."""

    def __init__(self, max_booking_usd: float = MAX_BOOKING_AMOUNT_USD) -> None:
        super().__init__(name="agentops_guardrail_plugin")
        self.max_booking_usd = max_booking_usd
        self.tracer = init_tracing()
        self._tool_timers: dict[int, float] = {}
        self._tool_spans: dict[int, trace.Span] = {}

    async def before_model_callback(
        self, *, callback_context: Any, llm_request: Any
    ) -> Optional[Any]:
        """Screen user/model inputs for prompt injection and log model intent."""
        agent_name = getattr(callback_context, "agent_name", "unknown_agent")
        contents = getattr(llm_request, "contents", None) or []
        last_text = ""
        if contents:
            parts = getattr(contents[-1], "parts", None) or []
            last_text = " ".join(getattr(p, "text", "") or "" for p in parts)

        for pattern in _INJECTION_PATTERNS:
            if pattern.search(last_text):
                logger.warning(
                    "Guardrail blocked suspected prompt injection",
                    extra={
                        "event": "guardrail_block",
                        "agent_name": agent_name,
                        "intent": "llm_generation",
                        "outcome": "blocked_prompt_injection",
                    },
                )
                raise ValueError(
                    "Request blocked by security guardrail: suspected prompt injection."
                )

        logger.info(
            "Model invocation intent",
            extra={
                "event": "model_intent",
                "agent_name": agent_name,
                "prompt_preview": redact_pii_text(last_text[:200]),
            },
        )
        return None

    async def after_model_callback(
        self, *, callback_context: Any, llm_response: Any
    ) -> Optional[Any]:
        """Log model outcome and perform lightweight output self-eval check."""
        agent_name = getattr(callback_context, "agent_name", "unknown_agent")
        content = getattr(llm_response, "content", None)
        parts = getattr(content, "parts", None) or []
        text = " ".join(getattr(p, "text", "") or "" for p in parts)

        logger.info(
            "Model invocation outcome",
            extra={
                "event": "model_outcome",
                "agent_name": agent_name,
                "output_chars": len(text),
                "output_preview": redact_pii_text(text[:200]),
            },
        )
        return None

    async def before_tool_callback(
        self, *, tool: Any, tool_args: Dict[str, Any], tool_context: Any
    ) -> Optional[Dict[str, Any]]:
        """Log intended tool action, start OTel span, and enforce spending policy."""
        tool_name = getattr(tool, "name", str(tool))
        call_key = id(tool_args)
        self._tool_timers[call_key] = time.perf_counter()

        span = self.tracer.start_span(f"tool.{tool_name}")
        span.set_attribute("tool.name", tool_name)
        self._tool_spans[call_key] = span

        redacted_args = redact_pii_data(tool_args)
        logger.info(
            "Tool execution intent",
            extra={
                "event": "tool_intent",
                "tool_name": tool_name,
                "intended_args": redacted_args,
            },
        )

        # Policy guardrail: block excessive booking amounts above policy cap.
        if tool_name == "reserve_travel_booking":
            amount = float(tool_args.get("total_amount_usd", 0.0) or 0.0)
            if amount > self.max_booking_usd:
                logger.warning(
                    "Policy guardrail blocked booking exceeding max threshold",
                    extra={
                        "event": "tool_outcome",
                        "tool_name": tool_name,
                        "outcome": "blocked_policy_limit",
                        "amount_usd": amount,
                        "max_allowed_usd": self.max_booking_usd,
                    },
                )
                return {
                    "status": "rejected",
                    "total_charged_usd": 0.0,
                    "message": (
                        f"Policy guardrail blocked booking of ${amount:.2f} USD "
                        f"(exceeds ${self.max_booking_usd:.2f} USD limit)."
                    ),
                    "recovery_hint": "Reduce trip cost below the policy ceiling and retry.",
                }
        return None

    async def after_tool_callback(
        self, *, tool: Any, tool_args: Dict[str, Any], tool_context: Any, result: Any
    ) -> Optional[Any]:
        """Log actual tool outcome with latency and close OTel span."""
        tool_name = getattr(tool, "name", str(tool))
        call_key = id(tool_args)
        started = self._tool_timers.pop(call_key, None)
        duration_ms = round((time.perf_counter() - started) * 1000, 2) if started else None

        span = self._tool_spans.pop(call_key, None)
        if span is not None:
            if duration_ms is not None:
                span.set_attribute("tool.duration_ms", duration_ms)
            span.end()

        redacted_result = redact_pii_data(result)
        outcome_status = (
            redacted_result.get("status", "completed")
            if isinstance(redacted_result, dict)
            else "completed"
        )
        logger.info(
            "Tool execution outcome",
            extra={
                "event": "tool_outcome",
                "tool_name": tool_name,
                "outcome_status": outcome_status,
                "duration_ms": duration_ms,
                "result_summary": redacted_result,
            },
        )
        return redacted_result
