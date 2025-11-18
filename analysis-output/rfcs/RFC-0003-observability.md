# RFC-0003: Observability and Logging

**Status:** Draft
**Author:** Analysis Team
**Created:** 2025-11-18
**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Summary

Implement structured logging, metrics collection, and distributed tracing to enable monitoring, debugging, and performance analysis of DeepResearch in production.

## Motivation

DeepResearch currently uses print statements for logging:

```python
print(f"--- Attempting to call the service, try {attempt + 1}/{max_tries} ---")
print(f"Round {round}: {content}")
print(f"round: {round}, token count: {token_count}")
```

**Problems:**
1. Not machine-parseable
2. No log levels (debug vs error)
3. No correlation across requests
4. No metrics for dashboards
5. Difficult to debug production issues

## Detailed Design

### Logging Framework

```python
# logging_config.py
import logging
import json
import sys
from datetime import datetime
from typing import Any, Dict

class JSONFormatter(logging.Formatter):
    """Format logs as JSON for easy parsing."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }

        # Add extra fields
        if hasattr(record, 'extra_data'):
            log_data.update(record.extra_data)

        # Add exception info
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_data)


def setup_logging(level: str = 'INFO', json_format: bool = True):
    """Configure logging for the application."""
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level))

    # Remove existing handlers
    root_logger.handlers = []

    # Console handler
    handler = logging.StreamHandler(sys.stdout)
    if json_format:
        handler.setFormatter(JSONFormatter())
    else:
        handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))

    root_logger.addHandler(handler)

    # Reduce noise from libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)


class ContextLogger:
    """Logger with context support."""

    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.context: Dict[str, Any] = {}

    def set_context(self, **kwargs):
        """Set context fields for all subsequent logs."""
        self.context.update(kwargs)

    def clear_context(self):
        """Clear context fields."""
        self.context = {}

    def _log(self, level: int, message: str, **kwargs):
        extra_data = {**self.context, **kwargs}
        record = self.logger.makeRecord(
            self.logger.name, level, '', 0, message, (), None
        )
        record.extra_data = extra_data
        self.logger.handle(record)

    def debug(self, message: str, **kwargs):
        self._log(logging.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs):
        self._log(logging.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs):
        self._log(logging.WARNING, message, **kwargs)

    def error(self, message: str, **kwargs):
        self._log(logging.ERROR, message, **kwargs)
```

### Usage in Agent

```python
# react_agent.py
from logging_config import ContextLogger

logger = ContextLogger('deepresearch.agent')

class MultiTurnReactAgent(FnCallAgent):
    def _run(self, data, model, **kwargs):
        question = data['item']['question']
        query_id = str(uuid.uuid4())

        # Set context for all logs in this query
        logger.set_context(query_id=query_id, model=model)

        logger.info("Starting query processing", question_length=len(question))

        round_num = 0
        while num_llm_calls_available > 0:
            round_num += 1

            logger.debug("Starting round", round=round_num, tokens=token_count)

            content = self.call_server(messages, planning_port)

            if '<tool_call>' in content:
                logger.info("Tool call detected",
                    round=round_num,
                    tool=tool_name,
                    args_summary=str(tool_args)[:100]
                )

            if '<answer>' in content:
                logger.info("Answer found",
                    round=round_num,
                    total_rounds=round_num,
                    total_tokens=token_count
                )
                break

        logger.clear_context()
        return result
```

### Metrics Collection

```python
# metrics.py
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import time

# Define metrics
QUERIES_TOTAL = Counter(
    'deepresearch_queries_total',
    'Total number of queries processed',
    ['status']  # success, error, timeout
)

QUERY_DURATION = Histogram(
    'deepresearch_query_duration_seconds',
    'Query processing duration',
    buckets=[10, 30, 60, 120, 300, 600, 1800]
)

ROUNDS_PER_QUERY = Histogram(
    'deepresearch_rounds_per_query',
    'Number of reasoning rounds per query',
    buckets=[1, 3, 5, 10, 20, 50, 100]
)

TOOL_CALLS = Counter(
    'deepresearch_tool_calls_total',
    'Total tool calls',
    ['tool_name', 'status']
)

TOOL_DURATION = Histogram(
    'deepresearch_tool_duration_seconds',
    'Tool execution duration',
    ['tool_name'],
    buckets=[0.1, 0.5, 1, 2, 5, 10, 30, 60]
)

TOKEN_USAGE = Histogram(
    'deepresearch_token_usage',
    'Tokens used per query',
    buckets=[1000, 5000, 10000, 50000, 100000]
)

ACTIVE_QUERIES = Gauge(
    'deepresearch_active_queries',
    'Number of queries currently being processed'
)


def start_metrics_server(port: int = 8000):
    """Start Prometheus metrics server."""
    start_http_server(port)


class MetricsContext:
    """Context manager for tracking metrics."""

    def __init__(self):
        self.start_time = None

    def __enter__(self):
        self.start_time = time.time()
        ACTIVE_QUERIES.inc()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time
        QUERY_DURATION.observe(duration)
        ACTIVE_QUERIES.dec()

        if exc_type is None:
            QUERIES_TOTAL.labels(status='success').inc()
        else:
            QUERIES_TOTAL.labels(status='error').inc()
```

### Distributed Tracing

```python
# tracing.py
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource

def setup_tracing(service_name: str = 'deepresearch'):
    """Configure OpenTelemetry tracing."""
    resource = Resource.create({'service.name': service_name})
    provider = TracerProvider(resource=resource)

    exporter = OTLPSpanExporter(endpoint='http://localhost:4317')
    processor = BatchSpanProcessor(exporter)
    provider.add_span_processor(processor)

    trace.set_tracer_provider(provider)
    return trace.get_tracer(__name__)


# Usage
tracer = setup_tracing()

class MultiTurnReactAgent(FnCallAgent):
    def _run(self, data, model, **kwargs):
        with tracer.start_as_current_span('agent.run') as span:
            span.set_attribute('question.length', len(question))
            span.set_attribute('model', model)

            while num_llm_calls_available > 0:
                with tracer.start_as_current_span('agent.round') as round_span:
                    round_span.set_attribute('round', round_num)

                    with tracer.start_as_current_span('llm.call'):
                        content = self.call_server(messages, planning_port)

                    if '<tool_call>' in content:
                        with tracer.start_as_current_span(f'tool.{tool_name}'):
                            result = self.custom_call_tool(tool_name, tool_args)
```

### Integrated Agent with Observability

```python
# react_agent.py (updated)
from logging_config import ContextLogger, setup_logging
from metrics import (
    QUERIES_TOTAL, QUERY_DURATION, ROUNDS_PER_QUERY,
    TOOL_CALLS, TOOL_DURATION, TOKEN_USAGE, MetricsContext
)
import time
import uuid

logger = ContextLogger('deepresearch.agent')

class MultiTurnReactAgent(FnCallAgent):
    def _run(self, data, model, **kwargs):
        query_id = str(uuid.uuid4())
        question = data['item']['question']

        logger.set_context(query_id=query_id)
        logger.info("Query started", question_preview=question[:100])

        with MetricsContext():
            start_time = time.time()
            round_num = 0

            try:
                while num_llm_calls_available > 0:
                    round_num += 1

                    content = self.call_server(messages, planning_port)

                    if '<tool_call>' in content:
                        tool_start = time.time()
                        result = self.custom_call_tool(tool_name, tool_args)
                        tool_duration = time.time() - tool_start

                        TOOL_CALLS.labels(tool_name=tool_name, status='success').inc()
                        TOOL_DURATION.labels(tool_name=tool_name).observe(tool_duration)

                        logger.info("Tool executed",
                            tool=tool_name,
                            duration_ms=int(tool_duration * 1000)
                        )

                    if '<answer>' in content:
                        break

                ROUNDS_PER_QUERY.observe(round_num)
                TOKEN_USAGE.observe(token_count)

                logger.info("Query completed",
                    rounds=round_num,
                    duration_s=time.time() - start_time,
                    tokens=token_count
                )

            except Exception as e:
                logger.error("Query failed", error=str(e))
                raise

            finally:
                logger.clear_context()

        return result
```

## Example Usage

### Starting with Observability

```python
# main.py
from logging_config import setup_logging
from metrics import start_metrics_server
from tracing import setup_tracing

def main():
    # Setup observability
    setup_logging(level='INFO', json_format=True)
    start_metrics_server(port=8000)
    setup_tracing()

    # Run application
    ...
```

### Sample Log Output

```json
{"timestamp": "2025-11-18T10:30:45.123Z", "level": "INFO", "logger": "deepresearch.agent", "message": "Query started", "query_id": "abc-123", "question_preview": "What year was..."}
{"timestamp": "2025-11-18T10:30:46.456Z", "level": "INFO", "logger": "deepresearch.agent", "message": "Tool executed", "query_id": "abc-123", "tool": "search", "duration_ms": 1234}
{"timestamp": "2025-11-18T10:30:50.789Z", "level": "INFO", "logger": "deepresearch.agent", "message": "Query completed", "query_id": "abc-123", "rounds": 3, "duration_s": 5.666, "tokens": 15000}
```

### Prometheus Queries

```promql
# Average query duration
avg(deepresearch_query_duration_seconds)

# Tool call rate
rate(deepresearch_tool_calls_total[5m])

# 95th percentile query duration
histogram_quantile(0.95, deepresearch_query_duration_seconds_bucket)
```

## Implementation Plan

### Week 1
- [ ] Create logging_config.py
- [ ] Create metrics.py
- [ ] Update react_agent.py with logging

### Week 2
- [ ] Add metrics to all tools
- [ ] Set up Prometheus scraping
- [ ] Create Grafana dashboards

### Week 3
- [ ] Add OpenTelemetry tracing
- [ ] Connect to Jaeger/Zipkin
- [ ] Add alerts

## Backwards Compatibility

Print statements can be kept during transition. New logging is additive.

## Alternatives Considered

1. **ELK Stack**: More complex setup
2. **Cloud-native (CloudWatch, etc.)**: Vendor lock-in
3. **Print + grep**: Not scalable

## Success Criteria

- [ ] All operations logged with correlation IDs
- [ ] Prometheus metrics exposed
- [ ] Grafana dashboard created
- [ ] 95th percentile latency visible
- [ ] Alerts on error rate spike

## Effort Estimation

**Total: 5 dev-days**
- Logging: 2 days
- Metrics: 2 days
- Tracing: 1 day

---

*This RFC enables monitoring and debugging in production environments.*
