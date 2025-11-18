# DeepResearch Observability Module

This module provides structured logging, metrics collection, and distributed tracing for monitoring, debugging, and performance analysis of DeepResearch in production.

## Components

### Logging (`logging_config.py`)

Structured JSON logging with context support for correlating logs across requests.

```python
from observability import setup_logging, ContextLogger

# Initialize logging
setup_logging(level='INFO', json_format=True)

# Create a logger with context
logger = ContextLogger('deepresearch.agent')
logger.set_context(query_id='abc-123', model='qwen')
logger.info("Query started", question_length=100)
logger.clear_context()
```

**Sample JSON output:**
```json
{
  "timestamp": "2025-11-18T10:30:45.123Z",
  "level": "INFO",
  "logger": "deepresearch.agent",
  "message": "Query started",
  "query_id": "abc-123",
  "model": "qwen",
  "question_length": 100
}
```

### Metrics (`metrics.py`)

Prometheus metrics for monitoring query performance, tool usage, and system health.

```python
from observability import start_metrics_server, MetricsContext

# Start metrics server (exposes /metrics endpoint)
start_metrics_server(port=8000)

# Track query metrics
with MetricsContext() as ctx:
    # Process query
    ctx.set_rounds(10)
    ctx.set_tokens(50000)
    ctx.set_termination('answer')
```

**Available Metrics:**
- `deepresearch_queries_total` - Total queries (by status)
- `deepresearch_query_duration_seconds` - Query duration histogram
- `deepresearch_rounds_per_query` - Rounds per query histogram
- `deepresearch_tool_calls_total` - Tool calls (by tool and status)
- `deepresearch_tool_duration_seconds` - Tool execution duration
- `deepresearch_token_usage` - Token usage histogram
- `deepresearch_active_queries` - Currently active queries
- `deepresearch_llm_calls_total` - LLM API calls
- `deepresearch_termination_reasons_total` - Query termination reasons

**Prometheus Queries:**
```promql
# Average query duration
avg(deepresearch_query_duration_seconds)

# Tool call rate
rate(deepresearch_tool_calls_total[5m])

# 95th percentile query duration
histogram_quantile(0.95, deepresearch_query_duration_seconds_bucket)
```

### Tracing (`tracing.py`)

OpenTelemetry distributed tracing for debugging and performance analysis.

```python
from observability import setup_tracing, span

# Initialize tracing (connects to OTLP endpoint)
setup_tracing(service_name='deepresearch')

# Create spans
with span('agent.run', query_id='abc-123'):
    with span('agent.round', round=1):
        # Process round
        pass
```

## Configuration

Set these environment variables to configure observability:

```bash
# Logging
DEEPRESEARCH_LOG_LEVEL=INFO          # DEBUG, INFO, WARNING, ERROR, CRITICAL
DEEPRESEARCH_LOG_JSON=true           # true for JSON, false for text

# Metrics
DEEPRESEARCH_METRICS_PORT=8000       # Prometheus metrics port

# Tracing
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
DEEPRESEARCH_VERSION=1.0.0
```

## Usage in Application

```python
# main.py
from observability import setup_logging, start_metrics_server, setup_tracing

def main():
    # Setup observability
    setup_logging(level='INFO', json_format=True)
    start_metrics_server(port=8000)
    setup_tracing(service_name='deepresearch')

    # Run application
    ...
```

## Installation

The core dependencies (prometheus_client) are already included. For distributed tracing, install OpenTelemetry:

```bash
pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp
```

## Grafana Dashboard

Example Grafana dashboard queries:

1. **Query Success Rate**
   ```promql
   sum(rate(deepresearch_queries_total{status="success"}[5m])) /
   sum(rate(deepresearch_queries_total[5m]))
   ```

2. **Average Rounds per Query**
   ```promql
   histogram_quantile(0.5, deepresearch_rounds_per_query_bucket)
   ```

3. **Tool Performance**
   ```promql
   histogram_quantile(0.95, deepresearch_tool_duration_seconds_bucket{tool_name="search"})
   ```

## Testing

Run the observability tests:

```bash
cd /path/to/DeepResearch
pytest tests/test_logging_config.py tests/test_metrics.py tests/test_tracing.py -v
```
