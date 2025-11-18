"""
Distributed tracing for DeepResearch using OpenTelemetry.

Provides distributed tracing capabilities for debugging and performance
analysis across the agent's execution flow.

Note: This module requires optional OpenTelemetry dependencies.
Install with: pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp
"""

import os
from typing import Optional
from contextlib import contextmanager

# Try to import OpenTelemetry, but make it optional
try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
    from opentelemetry.sdk.resources import Resource
    OTEL_AVAILABLE = True
except ImportError:
    OTEL_AVAILABLE = False
    trace = None

# Try to import OTLP exporter (optional)
try:
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    OTLP_AVAILABLE = True
except ImportError:
    OTLP_AVAILABLE = False
    OTLPSpanExporter = None


class NoOpSpan:
    """No-op span for when tracing is disabled."""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass

    def set_attribute(self, key, value):
        pass

    def set_status(self, status):
        pass

    def record_exception(self, exception):
        pass

    def add_event(self, name, attributes=None):
        pass


class NoOpTracer:
    """No-op tracer for when OpenTelemetry is not installed."""

    @contextmanager
    def start_as_current_span(self, name, **kwargs):
        yield NoOpSpan()

    def start_span(self, name, **kwargs):
        return NoOpSpan()


# Global tracer instance
_tracer: Optional[object] = None


def setup_tracing(
    service_name: str = 'deepresearch',
    endpoint: Optional[str] = None,
    console_export: bool = False
) -> object:
    """
    Configure OpenTelemetry tracing.

    Args:
        service_name: Name of the service for tracing
        endpoint: OTLP endpoint (e.g., 'http://localhost:4317')
                 Defaults to OTEL_EXPORTER_OTLP_ENDPOINT env var
        console_export: If True, also export spans to console (for debugging)

    Returns:
        Tracer instance
    """
    global _tracer

    if not OTEL_AVAILABLE:
        _tracer = NoOpTracer()
        return _tracer

    # Get endpoint from env if not specified
    if endpoint is None:
        endpoint = os.getenv('OTEL_EXPORTER_OTLP_ENDPOINT', 'http://localhost:4317')

    # Create resource with service name
    resource = Resource.create({
        'service.name': service_name,
        'service.version': os.getenv('DEEPRESEARCH_VERSION', '1.0.0'),
    })

    # Create tracer provider
    provider = TracerProvider(resource=resource)

    # Add OTLP exporter if available and endpoint is configured
    if OTLP_AVAILABLE and endpoint:
        try:
            exporter = OTLPSpanExporter(endpoint=endpoint)
            processor = BatchSpanProcessor(exporter)
            provider.add_span_processor(processor)
        except Exception:
            # If OTLP connection fails, continue without it
            pass

    # Add console exporter for debugging
    if console_export:
        console_exporter = ConsoleSpanExporter()
        console_processor = BatchSpanProcessor(console_exporter)
        provider.add_span_processor(console_processor)

    # Set the global tracer provider
    trace.set_tracer_provider(provider)

    # Get tracer for this module
    _tracer = trace.get_tracer(__name__)
    return _tracer


def get_tracer() -> object:
    """
    Get the global tracer instance.

    If tracing hasn't been set up, returns a NoOpTracer.

    Returns:
        Tracer instance
    """
    global _tracer
    if _tracer is None:
        _tracer = NoOpTracer() if not OTEL_AVAILABLE else trace.get_tracer(__name__)
    return _tracer


def is_tracing_enabled() -> bool:
    """
    Check if OpenTelemetry tracing is available.

    Returns:
        True if OpenTelemetry is installed and configured
    """
    return OTEL_AVAILABLE


@contextmanager
def span(name: str, **attributes):
    """
    Create a tracing span.

    This is a convenience function that works whether or not
    OpenTelemetry is installed.

    Args:
        name: Span name
        **attributes: Span attributes

    Yields:
        Span context
    """
    tracer = get_tracer()

    if isinstance(tracer, NoOpTracer):
        yield NoOpSpan()
    else:
        with tracer.start_as_current_span(name) as current_span:
            for key, value in attributes.items():
                current_span.set_attribute(key, value)
            yield current_span


def add_span_attribute(key: str, value) -> None:
    """
    Add an attribute to the current span.

    Does nothing if tracing is not enabled.

    Args:
        key: Attribute key
        value: Attribute value
    """
    if OTEL_AVAILABLE:
        current_span = trace.get_current_span()
        if current_span:
            current_span.set_attribute(key, value)


def add_span_event(name: str, attributes: Optional[dict] = None) -> None:
    """
    Add an event to the current span.

    Does nothing if tracing is not enabled.

    Args:
        name: Event name
        attributes: Event attributes
    """
    if OTEL_AVAILABLE:
        current_span = trace.get_current_span()
        if current_span:
            current_span.add_event(name, attributes or {})
