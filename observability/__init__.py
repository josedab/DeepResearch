"""
Observability module for DeepResearch.

This module provides structured logging, metrics collection, and distributed tracing
for monitoring, debugging, and performance analysis.
"""

from .logging_config import (
    JSONFormatter,
    setup_logging,
    ContextLogger,
)
from .metrics import (
    QUERIES_TOTAL,
    QUERY_DURATION,
    ROUNDS_PER_QUERY,
    TOOL_CALLS,
    TOOL_DURATION,
    TOKEN_USAGE,
    ACTIVE_QUERIES,
    start_metrics_server,
    MetricsContext,
    ToolMetricsContext,
)
from .tracing import (
    setup_tracing,
    get_tracer,
    span,
    add_span_attribute,
    add_span_event,
)

__all__ = [
    # Logging
    'JSONFormatter',
    'setup_logging',
    'ContextLogger',
    # Metrics
    'QUERIES_TOTAL',
    'QUERY_DURATION',
    'ROUNDS_PER_QUERY',
    'TOOL_CALLS',
    'TOOL_DURATION',
    'TOKEN_USAGE',
    'ACTIVE_QUERIES',
    'start_metrics_server',
    'MetricsContext',
    'ToolMetricsContext',
    # Tracing
    'setup_tracing',
    'get_tracer',
    'span',
    'add_span_attribute',
    'add_span_event',
]
