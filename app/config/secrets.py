"""Secure secret injection via Google Cloud Secret Manager.

Never hardcode API keys or credentials in source files. In production, secrets
are fetched from Google Cloud Secret Manager using Workload Identity / ADC.
For local development, non-committed `.env` environment variables are used as
a fallback when `GCP_PROJECT_ID` is not configured.
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import Optional

logger = logging.getLogger("concierge_travel.secrets")


@lru_cache(maxsize=16)
def get_secret(
    secret_id: str,
    *,
    project_id: Optional[str] = None,
    version_id: str = "latest",
    env_fallback: Optional[str] = None,
) -> str:
    """Retrieve a secret value from Google Cloud Secret Manager or environment.

    Args:
        secret_id: The Secret Manager secret identifier (e.g., 'GEMINI_API_KEY').
        project_id: Optional GCP project ID. Defaults to `GCP_PROJECT_ID` or
            `GOOGLE_CLOUD_PROJECT` environment variables.
        version_id: Secret version to access (default: 'latest').
        env_fallback: Optional environment variable name to check when running
            locally without Secret Manager configured.

    Returns:
        The resolved secret string.

    Raises:
        RuntimeError: If the secret cannot be resolved from Secret Manager or
            the local environment.
    """
    resolved_project = (
        project_id
        or os.getenv("GCP_PROJECT_ID")
        or os.getenv("GOOGLE_CLOUD_PROJECT")
    )

    if resolved_project and os.getenv("USE_SECRET_MANAGER", "true").lower() == "true":
        try:
            from google.cloud import secretmanager  # type: ignore[import-untyped]

            client = secretmanager.SecretManagerServiceClient()
            resource_name = (
                f"projects/{resolved_project}/secrets/{secret_id}/versions/{version_id}"
            )
            response = client.access_secret_version(request={"name": resource_name})
            payload = response.payload.data.decode("utf-8").strip()
            if payload:
                return payload
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Secret Manager lookup failed; falling back to environment",
                extra={"secret_id": secret_id, "error_type": type(exc).__name__},
            )

    env_key = env_fallback or secret_id
    value = os.getenv(env_key, "").strip()
    if value:
        return value

    raise RuntimeError(
        f"Secret '{secret_id}' is not available. Configure Google Cloud Secret Manager "
        f"(GCP_PROJECT_ID) or set the '{env_key}' environment variable."
    )
