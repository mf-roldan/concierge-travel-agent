"""OpenTelemetry distributed tracing setup for ADK agents and tools."""

from __future__ import annotations

import os
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

_TRACING_INITIALIZED = False


def init_tracing(service_name: str = "concierge-travel-agent") -> trace.Tracer:
    """Initialize OpenTelemetry TracerProvider with OTLP or Console exporter.

    If `OTEL_EXPORTER_OTLP_ENDPOINT` is configured, spans are exported via
    OTLP gRPC/HTTP to Cloud Trace or an OpenTelemetry Collector. Otherwise,
    falls back to a lightweight local exporter when `OTEL_CONSOLE_EXPORT=true`.
    """
    global _TRACING_INITIALIZED
    if not _TRACING_INITIALIZED:
        resource = Resource.create({"service.name": service_name, "service.version": "0.2.0"})
        provider = TracerProvider(resource=resource)

        otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
        if otlp_endpoint:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

            provider.add_span_processor(
                BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint))
            )
        elif os.getenv("OTEL_CONSOLE_EXPORT", "false").lower() == "true":
            provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

        trace.set_tracer_provider(provider)
        _TRACING_INITIALIZED = True

    return trace.get_tracer(service_name)
