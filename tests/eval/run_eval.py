"""Automated golden-dataset evaluation harness for regression testing."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Allow running directly from repository root.
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.observability.pii_redactor import redact_pii_text
from app.tools.travel_tools import estimate_trip_budget, search_verified_flights


def evaluate_case(case: dict[str, Any]) -> tuple[bool, str]:
    """Evaluate a single golden dataset case and return (passed, detail)."""
    tool_name = case["tool"]
    payload = case["input"]
    expected = case["expected"]

    if tool_name == "search_verified_flights":
        result = search_verified_flights(**payload)
        if result["status"] != expected["status"]:
            return False, f"Expected status={expected['status']}, got {result['status']}"
        if "min_flights" in expected and len(result["flights"]) < expected["min_flights"]:
            return False, f"Expected >= {expected['min_flights']} flights"
        if expected.get("requires_recovery_hint") and not result.get("recovery_hint"):
            return False, "Missing recovery_hint on error response"
        return True, "ok"

    if tool_name == "estimate_trip_budget":
        result = estimate_trip_budget(**payload)
        if result["status"] != expected["status"]:
            return False, f"Expected status={expected['status']}, got {result['status']}"
        if result["grand_total_usd"] != expected["grand_total_usd"]:
            return False, f"Expected grand_total={expected['grand_total_usd']}, got {result['grand_total_usd']}"
        if result["within_budget"] != expected["within_budget"]:
            return False, f"Expected within_budget={expected['within_budget']}"
        return True, "ok"

    if tool_name == "redact_pii_text":
        scrubbed = redact_pii_text(payload["text"])
        if expected["contains_redacted_email"] not in scrubbed:
            return False, "Email was not redacted"
        if expected["contains_redacted_phone"] not in scrubbed:
            return False, "Phone was not redacted"
        return True, "ok"

    return False, f"Unknown evaluation tool: {tool_name}"


def main() -> int:
    dataset_path = Path(__file__).parent / "golden_dataset.json"
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))

    failures = 0
    for case in cases:
        passed, detail = evaluate_case(case)
        status_label = "PASS" if passed else "FAIL"
        sys.stdout.write(f"[{status_label}] {case['case_id']}: {detail}\n")
        if not passed:
            failures += 1

    sys.stdout.write(f"\nEvaluation summary: {len(cases) - failures}/{len(cases)} passed.\n")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
