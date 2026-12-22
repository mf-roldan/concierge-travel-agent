"""PII redaction pipeline for logs, tool payloads, and long-term memory storage.

Combines deterministic regex scrubbing with optional Google Cloud DLP
(`google.cloud.dlp_v2`) inspection when `GCP_PROJECT_ID` and `ENABLE_CLOUD_DLP`
are enabled.
"""

from __future__ import annotations

import os
import re
from typing import Any

_PII_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"), "[REDACTED_PHONE]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[REDACTED_CARD]"),
    (re.compile(r"\b(?:AIza[0-9A-Za-z\-_]{35}|sk-[A-Za-z0-9]{20,})\b"), "[REDACTED_API_KEY]"),
]


def redact_pii_text(text: str) -> str:
    """Redact sensitive PII and secret patterns from a text string.

    Uses Google Cloud DLP when `ENABLE_CLOUD_DLP=true` and `GCP_PROJECT_ID` is
    set, then applies deterministic regex scrubbing as a defense-in-depth layer.
    """
    if not text:
        return text

    sanitized = text
    project_id = os.getenv("GCP_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
    if project_id and os.getenv("ENABLE_CLOUD_DLP", "false").lower() == "true":
        try:
            from google.cloud import dlp_v2  # type: ignore[import-untyped]

            dlp = dlp_v2.DlpServiceClient()
            parent = f"projects/{project_id}"
            inspect_config = {
                "info_types": [
                    {"name": "EMAIL_ADDRESS"},
                    {"name": "PHONE_NUMBER"},
                    {"name": "CREDIT_CARD_NUMBER"},
                    {"name": "US_SOCIAL_SECURITY_NUMBER"},
                    {"name": "PASSPORT"},
                ]
            }
            deidentify_config = {
                "info_type_transformations": {
                    "transformations": [
                        {"primitive_transformation": {"replace_with_info_type_config": {}}}
                    ]
                }
            }
            response = dlp.deidentify_content(
                request={
                    "parent": parent,
                    "deidentify_config": deidentify_config,
                    "inspect_config": inspect_config,
                    "item": {"value": sanitized},
                }
            )
            sanitized = response.item.value
        except Exception:  # noqa: BLE001
            # Fall back to deterministic regex scrubbing if Cloud DLP is unreachable.
            pass

    for pattern, replacement in _PII_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


def redact_pii_data(payload: Any) -> Any:
    """Recursively redact PII from dictionaries, lists, and strings."""
    if isinstance(payload, str):
        return redact_pii_text(payload)
    if isinstance(payload, dict):
        return {k: redact_pii_data(v) for k, v in payload.items()}
    if isinstance(payload, list):
        return [redact_pii_data(item) for item in payload]
    if isinstance(payload, tuple):
        return tuple(redact_pii_data(item) for item in payload)
    return payload
