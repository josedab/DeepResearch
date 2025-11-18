# Extending and Integrating DeepResearch

**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## What You'll Learn

- How to create custom tools for DeepResearch
- Integration with external services
- API design and extension points
- Common use cases and solutions

## Introduction

One of DeepResearch's strengths is its extensible tool system. In this post, we'll explore how to add new capabilities to the agent by creating custom tools and integrating with external services.

Whether you want to add database queries, API integrations, or specialized processing, understanding the extension points will help you adapt DeepResearch to your needs.

## Creating a Custom Tool

Let's walk through creating a new tool step by step.

### Step 1: Define Your Tool Class

Create a new file `tool_custom.py` in the inference directory:

```python
import os
from typing import Optional, Union
from qwen_agent.tools.base import BaseTool, register_tool

@register_tool('custom_api', allow_overwrite=True)
class CustomAPI(BaseTool):
    """Tool for calling a custom API service."""

    name = 'custom_api'
    description = 'Calls a custom API to retrieve specific data. Use this when you need information from our internal systems.'
    parameters = {
        "type": "object",
        "properties": {
            "endpoint": {
                "type": "string",
                "description": "The API endpoint to call (e.g., '/users', '/products')"
            },
            "query_params": {
                "type": "object",
                "description": "Query parameters as key-value pairs"
            }
        },
        "required": ["endpoint"]
    }

    def __init__(self, cfg: Optional[dict] = None):
        super().__init__(cfg)
        self.api_base = os.environ.get('CUSTOM_API_BASE', 'https://api.example.com')
        self.api_key = os.environ.get('CUSTOM_API_KEY', '')

    def call(self, params: Union[str, dict], **kwargs) -> str:
        import requests

        try:
            endpoint = params.get('endpoint', '')
            query_params = params.get('query_params', {})

            response = requests.get(
                f"{self.api_base}{endpoint}",
                params=query_params,
                headers={'Authorization': f'Bearer {self.api_key}'},
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                return f"API Response:\n{self._format_response(data)}"
            else:
                return f"[CustomAPI] Error: {response.status_code} - {response.text}"

        except Exception as e:
            return f"[CustomAPI] Error: {str(e)}"

    def _format_response(self, data: dict) -> str:
        """Format the API response for the LLM."""
        import json
        return json.dumps(data, indent=2)
```

### Step 2: Register the Tool

Add your tool to the imports in `react_agent.py`:

```python
from tool_custom import CustomAPI  # Add this import

TOOL_CLASS = [
    FileParser(),
    Scholar(),
    Visit(),
    Search(),
    PythonInterpreter(),
    CustomAPI(),  # Add your tool
]
```

### Step 3: Update the System Prompt

Add your tool's JSON schema to `prompt.py`:

```python
SYSTEM_PROMPT = """You are a deep research assistant...

<tools>
{"type": "function", "function": {"name": "custom_api", "description": "Calls a custom API to retrieve specific data.", "parameters": {"type": "object", "properties": {"endpoint": {"type": "string", "description": "The API endpoint to call"}, "query_params": {"type": "object", "description": "Query parameters"}}, "required": ["endpoint"]}}}
...
</tools>
"""
```

### Step 4: Configure Environment

Add to `.env`:

```bash
CUSTOM_API_BASE=https://api.example.com
CUSTOM_API_KEY=your_api_key
```

## Real-World Example: Database Query Tool

Here's a more practical example—a tool for querying a PostgreSQL database:

```python
import os
from typing import Optional, Union
from qwen_agent.tools.base import BaseTool, register_tool

@register_tool('database_query', allow_overwrite=True)
class DatabaseQuery(BaseTool):
    """Tool for querying a database with natural language."""

    name = 'database_query'
    description = '''Query the company database to retrieve information.
    Available tables:
    - customers (id, name, email, created_at)
    - orders (id, customer_id, total, status, created_at)
    - products (id, name, price, inventory)

    Use SQL syntax. Results are limited to 100 rows.'''

    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "SQL SELECT query to execute"
            }
        },
        "required": ["query"]
    }

    def __init__(self, cfg: Optional[dict] = None):
        super().__init__(cfg)
        self.connection_string = os.environ.get('DATABASE_URL', '')

    def call(self, params: Union[str, dict], **kwargs) -> str:
        import psycopg2
        from psycopg2.extras import RealDictCursor

        query = params.get('query', '')

        # Security: Only allow SELECT queries
        if not query.strip().upper().startswith('SELECT'):
            return "[DatabaseQuery] Error: Only SELECT queries are allowed"

        # Security: Limit results
        if 'LIMIT' not in query.upper():
            query = f"{query} LIMIT 100"

        try:
            conn = psycopg2.connect(self.connection_string)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute(query)
            results = cursor.fetchall()
            cursor.close()
            conn.close()

            if not results:
                return "Query returned no results."

            # Format as markdown table
            return self._format_as_table(results)

        except psycopg2.Error as e:
            return f"[DatabaseQuery] Database error: {e.pgerror}"
        except Exception as e:
            return f"[DatabaseQuery] Error: {str(e)}"

    def _format_as_table(self, results: list) -> str:
        if not results:
            return "No results"

        headers = list(results[0].keys())
        header_row = "| " + " | ".join(headers) + " |"
        separator = "| " + " | ".join(["---"] * len(headers)) + " |"

        rows = []
        for row in results:
            row_str = "| " + " | ".join(str(v) for v in row.values()) + " |"
            rows.append(row_str)

        return f"{header_row}\n{separator}\n" + "\n".join(rows)
```

## Integration Patterns

### Pattern 1: API Gateway Integration

For systems behind an API gateway:

```python
class APIGatewayTool(BaseTool):
    def call(self, params, **kwargs):
        # Handle authentication
        token = self._get_auth_token()

        # Make request through gateway
        response = requests.get(
            f"{self.gateway_url}/api/v1/{params['endpoint']}",
            headers={
                'Authorization': f'Bearer {token}',
                'X-Request-ID': str(uuid.uuid4())
            }
        )

        return self._process_response(response)

    def _get_auth_token(self):
        # Implement token refresh logic
        if self._token_expired():
            self._refresh_token()
        return self._token
```

### Pattern 2: Message Queue Integration

For async processing:

```python
class MessageQueueTool(BaseTool):
    def call(self, params, **kwargs):
        import pika

        connection = pika.BlockingConnection(
            pika.URLParameters(os.environ['RABBITMQ_URL'])
        )
        channel = connection.channel()

        # Send message
        channel.basic_publish(
            exchange='',
            routing_key=params['queue'],
            body=json.dumps(params['message'])
        )

        return f"Message sent to queue '{params['queue']}'"
```

### Pattern 3: External LLM Integration

For calling other LLMs:

```python
class ExternalLLMTool(BaseTool):
    """Use a specialized LLM for specific tasks."""

    def call(self, params, **kwargs):
        from openai import OpenAI

        client = OpenAI(api_key=os.environ['OPENAI_API_KEY'])

        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": params['system_prompt']},
                {"role": "user", "content": params['query']}
            ]
        )

        return response.choices[0].message.content
```

## Common Use Cases

### Use Case 1: Document Repository Search

```python
@register_tool('doc_search', allow_overwrite=True)
class DocumentSearch(BaseTool):
    """Search internal document repository."""

    name = 'doc_search'
    description = 'Search internal documents by keyword or semantic similarity'

    def call(self, params, **kwargs):
        # Using Elasticsearch
        from elasticsearch import Elasticsearch

        es = Elasticsearch([os.environ['ELASTICSEARCH_URL']])

        results = es.search(
            index="documents",
            body={
                "query": {
                    "multi_match": {
                        "query": params['query'],
                        "fields": ["title^2", "content"]
                    }
                }
            }
        )

        return self._format_results(results['hits']['hits'])
```

### Use Case 2: Knowledge Graph Query

```python
@register_tool('knowledge_graph', allow_overwrite=True)
class KnowledgeGraph(BaseTool):
    """Query the knowledge graph for entity relationships."""

    def call(self, params, **kwargs):
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(
            os.environ['NEO4J_URL'],
            auth=(os.environ['NEO4J_USER'], os.environ['NEO4J_PASSWORD'])
        )

        with driver.session() as session:
            result = session.run(params['cypher_query'])
            return self._format_graph_results(result)
```

### Use Case 3: Real-time Data Stream

```python
@register_tool('stream_data', allow_overwrite=True)
class StreamData(BaseTool):
    """Get latest data from real-time stream."""

    def call(self, params, **kwargs):
        from kafka import KafkaConsumer

        consumer = KafkaConsumer(
            params['topic'],
            bootstrap_servers=os.environ['KAFKA_BROKERS'],
            auto_offset_reset='latest',
            consumer_timeout_ms=5000
        )

        messages = []
        for message in consumer:
            messages.append(message.value.decode())
            if len(messages) >= params.get('limit', 10):
                break

        return "\n".join(messages)
```

## Best Practices for Custom Tools

### 1. Clear Error Messages

```python
def call(self, params, **kwargs):
    if 'required_field' not in params:
        return "[ToolName] Error: 'required_field' is required"

    try:
        # ... operation
    except SpecificException as e:
        return f"[ToolName] {type(e).__name__}: {str(e)}"
```

### 2. Response Formatting

Format responses to be easily parsed by the LLM:

```python
def _format_response(self, data):
    """Format response for LLM consumption."""
    sections = []

    sections.append(f"## Summary\nFound {len(data)} results\n")

    for i, item in enumerate(data[:10], 1):
        sections.append(f"### Result {i}\n- Title: {item['title']}\n- URL: {item['url']}\n")

    return "\n".join(sections)
```

### 3. Resource Cleanup

```python
def call(self, params, **kwargs):
    conn = None
    try:
        conn = self._get_connection()
        result = conn.execute(params['query'])
        return self._format_result(result)
    finally:
        if conn:
            conn.close()
```

### 4. Rate Limiting

```python
import time
from functools import wraps

def rate_limit(calls_per_second=1):
    min_interval = 1.0 / calls_per_second
    last_call = [0.0]

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            elapsed = time.time() - last_call[0]
            if elapsed < min_interval:
                time.sleep(min_interval - elapsed)
            result = func(*args, **kwargs)
            last_call[0] = time.time()
            return result
        return wrapper
    return decorator
```

## Modifying the Agent

### Adding Tool-Specific Logic

If your tool needs special handling in the agent:

```python
# In react_agent.py
def custom_call_tool(self, tool_name: str, tool_args: dict, **kwargs):
    if tool_name == 'custom_tool':
        # Special pre-processing
        tool_args = self._preprocess_custom_args(tool_args)

    result = TOOL_MAP[tool_name].call(tool_args, **kwargs)

    if tool_name == 'custom_tool':
        # Special post-processing
        result = self._postprocess_custom_result(result)

    return result
```

### Conditional Tool Loading

```python
TOOL_CLASS = [
    FileParser(),
    Scholar(),
    Visit(),
    Search(),
    PythonInterpreter(),
]

# Add optional tools based on configuration
if os.environ.get('ENABLE_DATABASE_TOOL'):
    from tool_database import DatabaseQuery
    TOOL_CLASS.append(DatabaseQuery())

if os.environ.get('ENABLE_CUSTOM_API'):
    from tool_custom import CustomAPI
    TOOL_CLASS.append(CustomAPI())
```

## Key Takeaways

1. **Tools are simple to add**: Just implement `BaseTool` and register
2. **Follow the interface**: `name`, `description`, `parameters`, `call()`
3. **Return strings**: All tool results are strings for the LLM
4. **Handle errors gracefully**: Return error messages, don't raise
5. **Format for clarity**: Help the LLM understand your output

## Next Steps

Now that you know how to extend DeepResearch, let's analyze its performance characteristics and identify optimization opportunities.

---

*Continue to [Blog 5: Performance Analysis and Optimization](05-performance-analysis.md)*
