"""Structured JSON logging with automatic PII redaction and OTel trace context."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

from opentelemetry import trace

from app.observability.pii_redactor import redact_pii_data, redact_pii_text


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON with trace correlation and PII scrubbing."""

    _RESERVED = {
        "name",
        "msg",
        "args",
        "levelname",
        "levelno",
        "pathname",
        "filename",
        "module",
        "exc_info",
        "exc_text",
        "stack_info",
        "lineno",
        "funcName",
        "created",
        "msecs",
        "relativeCreated",
        "thread",
        "threadName",
        "processName",
        "process",
        "message",
    }

    def format(self, record: logging.LogRecord) -> str:
        span = trace.get_current_span()
        span_ctx = span.get_span_context() if span else None
        trace_id = (
            format(span_ctx.trace_id, "032x")
            if span_ctx and span_ctx.is_valid
            else None
        )
        span_id = (
            format(span_ctx.span_id, "016x")
            if span_ctx and span_ctx.is_valid
            else None
        )

        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_pii_text(record.getMessage()),
        }
        if trace_id:
            payload["trace_id"] = trace_id
            payload["span_id"] = span_id

        extra_fields = {
            key: redact_pii_data(val)
            for key, val in record.__dict__.items()
            if key not in self._RESERVED and not key.startswith("_")
        }
        if extra_fields:
            payload["metadata"] = extra_fields

        if record.exc_info:
            payload["exception"] = redact_pii_text(self.formatException(record.exc_info))

        return json.dumps(payload, default=str)


def configure_structured_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure root application logger with `StructuredJsonFormatter`."""
    root_logger = logging.getLogger("concierge_travel")
    root_logger.setLevel(level)
    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(StructuredJsonFormatter())
        root_logger.addHandler(handler)
    root_logger.propagate = False
    return root_logger
