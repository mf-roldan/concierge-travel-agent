"""Unit tests for schemas, tools, HITL hooks, PII redaction, and logging.

Includes lightweight stubs when `google.adk` or `opentelemetry` are not installed
in minimal CI environments, while exercising real modules when available.
"""

from __future__ import annotations

import json
import logging
import sys
import types
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _ensure_optional_stubs() -> None:
    """Provide minimal stubs only if third-party SDKs are absent locally."""
    if "google.adk" not in sys.modules:
        google_mod = sys.modules.setdefault("google", types.ModuleType("google"))
        adk_mod = types.ModuleType("google.adk")
        tools_mod = types.ModuleType("google.adk.tools")
        tools_mod.ToolContext = object  # type: ignore[attr-defined]
        plugins_mod = types.ModuleType("google.adk.plugins")
        base_plugin_mod = types.ModuleType("google.adk.plugins.base_plugin")

        class _StubBasePlugin:
            def __init__(self, name: str = "stub") -> None:
                self.name = name

        base_plugin_mod.BasePlugin = _StubBasePlugin  # type: ignore[attr-defined]
        sys.modules["google.adk"] = adk_mod
        sys.modules["google.adk.tools"] = tools_mod
        sys.modules["google.adk.plugins"] = plugins_mod
        sys.modules["google.adk.plugins.base_plugin"] = base_plugin_mod
        setattr(google_mod, "adk", adk_mod)

    if "opentelemetry" not in sys.modules:
        otel_mod = types.ModuleType("opentelemetry")
        trace_mod = types.ModuleType("opentelemetry.trace")
        trace_mod.get_current_span = lambda: None  # type: ignore[attr-defined]
        trace_mod.get_tracer = lambda name: MagicMock()  # type: ignore[attr-defined]
        trace_mod.set_tracer_provider = lambda provider: None  # type: ignore[attr-defined]
        otel_mod.trace = trace_mod  # type: ignore[attr-defined]
        sys.modules["opentelemetry"] = otel_mod
        sys.modules["opentelemetry.trace"] = trace_mod


_ensure_optional_stubs()

from app.observability.logging import StructuredJsonFormatter
from app.observability.pii_redactor import redact_pii_data, redact_pii_text
from app.tools.travel_tools import (
    estimate_trip_budget,
    reserve_travel_booking,
    save_traveler_preference,
    search_verified_flights,
)


class TravelToolsTest(unittest.TestCase):
    """Verify tool schemas, guided error recovery, and HITL confirmation."""

    def test_search_verified_flights_success(self) -> None:
        res = search_verified_flights("sfo", "nrt", "2027-05-01", passengers=2)
        self.assertEqual(res["status"], "success")
        self.assertEqual(len(res["flights"]), 3)
        self.assertEqual(res["flights"][0]["origin"], "SFO")

    def test_search_verified_flights_guided_error(self) -> None:
        res = search_verified_flights("INVALID", "NRT", "2027-05-01")
        self.assertEqual(res["status"], "error")
        self.assertIn("recovery_hint", res)
        self.assertTrue(res["recovery_hint"])

    def test_estimate_trip_budget(self) -> None:
        res = estimate_trip_budget(
            flight_cost_usd=500.0,
            nights=4,
            nightly_hotel_usd=150.0,
            daily_activity_usd=50.0,
            travelers=1,
            max_budget_usd=1500.0,
        )
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["grand_total_usd"], 1300.0)
        self.assertTrue(res["within_budget"])

    def test_save_traveler_preference(self) -> None:
        ctx = MagicMock()
        ctx.state = {}
        res = save_traveler_preference("Dietary Need", "vegetarian", ctx)
        self.assertEqual(res["status"], "saved")
        self.assertEqual(ctx.state["traveler_preferences"]["dietary_need"], "vegetarian")

    def test_reserve_travel_booking_hitl_pause_and_confirm(self) -> None:
        ctx = MagicMock()
        ctx.state = {}
        ctx.tool_confirmation = None

        paused = reserve_travel_booking("FL-SFO-NRT-01", "Sakura Inn", 1250.0, "Alex Doe", ctx)
        self.assertEqual(paused["status"], "pending_confirmation")
        ctx.request_confirmation.assert_called_once()

        ctx.tool_confirmation = types.SimpleNamespace(confirmed=True)
        confirmed = reserve_travel_booking("FL-SFO-NRT-01", "Sakura Inn", 1250.0, "Alex Doe", ctx)
        self.assertEqual(confirmed["status"], "confirmed")
        self.assertTrue(confirmed["confirmation_code"].startswith("TRV-"))


class ObservabilityTest(unittest.TestCase):
    """Verify PII redaction and structured JSON log formatting."""

    def test_pii_redaction_scrubs_sensitive_fields(self) -> None:
        sample = {"email": "traveler@example.com", "phone": "415-555-0199"}
        scrubbed = redact_pii_data(sample)
        self.assertEqual(scrubbed["email"], "[REDACTED_EMAIL]")
        self.assertEqual(scrubbed["phone"], "[REDACTED_PHONE]")
        self.assertEqual(redact_pii_text("ssn 123-45-6789"), "ssn [REDACTED_SSN]")

    def test_structured_json_formatter(self) -> None:
        stream = StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(StructuredJsonFormatter())
        test_logger = logging.getLogger("concierge_travel.test")
        test_logger.handlers = [handler]
        test_logger.setLevel(logging.INFO)
        test_logger.propagate = False

        test_logger.info("User email is user@example.com", extra={"event": "test_event"})
        parsed = json.loads(stream.getvalue().strip())
        self.assertEqual(parsed["level"], "INFO")
        self.assertEqual(parsed["message"], "User email is [REDACTED_EMAIL]")
        self.assertEqual(parsed["metadata"]["event"], "test_event")


if __name__ == "__main__":
    unittest.main()
