"""
Prometheus metrics for DeepResearch.

Provides metrics collection for monitoring query performance,
tool usage, and system health.
"""

import os
import time
from typing import Optional
from prometheus_client import Counter, Histogram, Gauge, start_http_server, REGISTRY


# Query metrics
QUERIES_TOTAL = Counter(
    'deepresearch_queries_total',
    'Total number of queries processed',
    ['status']  # success, error, timeout
)

QUERY_DURATION = Histogram(
    'deepresearch_query_duration_seconds',
    'Query processing duration',
    buckets=[10, 30, 60, 120, 300, 600, 1800, 3600, 7200, 9000]  # Up to 2.5 hours
)

ROUNDS_PER_QUERY = Histogram(
    'deepresearch_rounds_per_query',
    'Number of reasoning rounds per query',
    buckets=[1, 3, 5, 10, 20, 50, 100]
)

# Tool metrics
TOOL_CALLS = Counter(
    'deepresearch_tool_calls_total',
    'Total tool calls',
    ['tool_name', 'status']  # success, error
)

TOOL_DURATION = Histogram(
    'deepresearch_tool_duration_seconds',
    'Tool execution duration',
    ['tool_name'],
    buckets=[0.1, 0.5, 1, 2, 5, 10, 30, 60, 120]
)

# Token metrics
TOKEN_USAGE = Histogram(
    'deepresearch_token_usage',
    'Tokens used per query',
    buckets=[1000, 5000, 10000, 50000, 100000, 200000]
)

TOKEN_USAGE_PER_ROUND = Histogram(
    'deepresearch_token_usage_per_round',
    'Tokens used per round',
    buckets=[100, 500, 1000, 5000, 10000]
)

# Active queries gauge
ACTIVE_QUERIES = Gauge(
    'deepresearch_active_queries',
    'Number of queries currently being processed'
)

# LLM call metrics
LLM_CALLS_TOTAL = Counter(
    'deepresearch_llm_calls_total',
    'Total LLM API calls',
    ['status']  # success, error, retry
)

LLM_CALL_DURATION = Histogram(
    'deepresearch_llm_call_duration_seconds',
    'LLM API call duration',
    buckets=[1, 5, 10, 30, 60, 120, 300, 600]
)

LLM_CALL_RETRIES = Histogram(
    'deepresearch_llm_call_retries',
    'Number of retries per LLM call',
    buckets=[0, 1, 2, 3, 5, 10]
)

# Termination reason counter
TERMINATION_REASONS = Counter(
    'deepresearch_termination_reasons_total',
    'Reasons for query termination',
    ['reason']  # answer, timeout, token_limit, llm_limit, error
)


def start_metrics_server(port: Optional[int] = None) -> None:
    """
    Start Prometheus metrics server.

    Args:
        port: Port to expose metrics on. Defaults to METRICS_PORT env var or 8000.
    """
    if port is None:
        port = int(os.getenv('DEEPRESEARCH_METRICS_PORT', '8000'))

    start_http_server(port)


class MetricsContext:
    """
    Context manager for tracking query metrics.

    Automatically tracks query duration, active queries, and success/failure status.

    Usage:
        with MetricsContext() as ctx:
            # Process query
            ctx.set_rounds(10)
            ctx.set_tokens(50000)
            ctx.set_termination('answer')
    """

    def __init__(self):
        self.start_time: Optional[float] = None
        self.rounds: int = 0
        self.tokens: int = 0
        self.termination: str = 'unknown'

    def __enter__(self):
        self.start_time = time.time()
        ACTIVE_QUERIES.inc()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time
        QUERY_DURATION.observe(duration)
        ACTIVE_QUERIES.dec()

        # Record rounds and tokens
        if self.rounds > 0:
            ROUNDS_PER_QUERY.observe(self.rounds)
        if self.tokens > 0:
            TOKEN_USAGE.observe(self.tokens)

        # Record success/failure
        if exc_type is None:
            QUERIES_TOTAL.labels(status='success').inc()
        else:
            QUERIES_TOTAL.labels(status='error').inc()
            self.termination = 'error'

        # Record termination reason
        TERMINATION_REASONS.labels(reason=self.termination).inc()

    def set_rounds(self, rounds: int) -> None:
        """Set the number of reasoning rounds."""
        self.rounds = rounds

    def set_tokens(self, tokens: int) -> None:
        """Set the total token count."""
        self.tokens = tokens

    def set_termination(self, reason: str) -> None:
        """Set the termination reason."""
        self.termination = reason


class ToolMetricsContext:
    """
    Context manager for tracking tool execution metrics.

    Usage:
        with ToolMetricsContext('search') as ctx:
            result = search_tool.call(args)
    """

    def __init__(self, tool_name: str):
        self.tool_name = tool_name
        self.start_time: Optional[float] = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time
        TOOL_DURATION.labels(tool_name=self.tool_name).observe(duration)

        if exc_type is None:
            TOOL_CALLS.labels(tool_name=self.tool_name, status='success').inc()
        else:
            TOOL_CALLS.labels(tool_name=self.tool_name, status='error').inc()


class LLMCallMetricsContext:
    """
    Context manager for tracking LLM API call metrics.

    Usage:
        with LLMCallMetricsContext() as ctx:
            response = llm.call(messages)
            ctx.set_retries(2)
    """

    def __init__(self):
        self.start_time: Optional[float] = None
        self.retries: int = 0

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time
        LLM_CALL_DURATION.observe(duration)
        LLM_CALL_RETRIES.observe(self.retries)

        if exc_type is None:
            LLM_CALLS_TOTAL.labels(status='success').inc()
        else:
            LLM_CALLS_TOTAL.labels(status='error').inc()

    def set_retries(self, retries: int) -> None:
        """Set the number of retries for this call."""
        self.retries = retries


def record_tool_call(tool_name: str, duration: float, success: bool = True) -> None:
    """
    Record metrics for a tool call.

    Args:
        tool_name: Name of the tool
        duration: Execution duration in seconds
        success: Whether the call was successful
    """
    status = 'success' if success else 'error'
    TOOL_CALLS.labels(tool_name=tool_name, status=status).inc()
    TOOL_DURATION.labels(tool_name=tool_name).observe(duration)


def record_llm_call(duration: float, retries: int = 0, success: bool = True) -> None:
    """
    Record metrics for an LLM API call.

    Args:
        duration: Call duration in seconds
        retries: Number of retries
        success: Whether the call was successful
    """
    status = 'success' if success else 'error'
    LLM_CALLS_TOTAL.labels(status=status).inc()
    LLM_CALL_DURATION.observe(duration)
    LLM_CALL_RETRIES.observe(retries)
