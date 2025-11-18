# Creating Custom Tools

This guide explains how to create custom tools for DeepResearch.

## Overview

Tools extend the agent's capabilities by providing specific functionalities like web search, code execution, or data processing.

## Basic Structure

Every tool must inherit from `BaseTool` and implement required attributes and methods:

```python
from qwen_agent.tools.base import BaseTool, register_tool

@register_tool('my_tool', allow_overwrite=True)
class MyTool(BaseTool):
    """Tool description for documentation."""

    name = "my_tool"
    description = "Description that helps the LLM understand when to use this tool."
    parameters = {
        "type": "object",
        "properties": {
            "input": {
                "type": "string",
                "description": "What this parameter does"
            }
        },
        "required": ["input"]
    }

    def __init__(self, cfg=None):
        super().__init__(cfg)

    def call(self, params, **kwargs):
        """Execute the tool logic."""
        input_value = params.get("input")
        # Your implementation here
        return f"Result: {input_value}"
```

## Step-by-Step Guide

### 1. Define the Tool Class

```python
from qwen_agent.tools.base import BaseTool, register_tool
from typing import Optional, Dict, Union

@register_tool('weather', allow_overwrite=True)
class WeatherTool(BaseTool):
    """Get current weather information for a location."""

    name = "weather"
    description = "Get current weather conditions for a specified city."
```

### 2. Define Parameters

Use JSON Schema format:

```python
    parameters = {
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "City name (e.g., 'New York', 'London')"
            },
            "units": {
                "type": "string",
                "enum": ["celsius", "fahrenheit"],
                "description": "Temperature units"
            }
        },
        "required": ["city"]
    }
```

### 3. Implement the Call Method

```python
    def call(self, params: Union[str, dict], **kwargs) -> str:
        """Get weather for the specified city.

        Args:
            params: Dictionary with 'city' and optional 'units'.

        Returns:
            Formatted weather information string.
        """
        try:
            city = params["city"]
            units = params.get("units", "celsius")
        except:
            return "[Weather] Invalid input: 'city' is required"

        # Your API call here
        result = self._fetch_weather(city, units)
        return result

    def _fetch_weather(self, city: str, units: str) -> str:
        # Implementation
        import requests
        # Make API call...
        return f"Weather in {city}: 20°C, Sunny"
```

### 4. Register the Tool

Add to `TOOL_CLASS` in `react_agent.py`:

```python
from tool_weather import WeatherTool

TOOL_CLASS = [
    FileParser(),
    Scholar(),
    Visit(),
    Search(),
    PythonInterpreter(),
    WeatherTool(),  # Add your tool
]
TOOL_MAP = {tool.name: tool for tool in TOOL_CLASS}
```

## Best Practices

### Error Handling

Always return error strings instead of raising exceptions:

```python
def call(self, params, **kwargs):
    try:
        # Your logic
        return result
    except KeyError as e:
        return f"[{self.name}] Missing parameter: {e}"
    except Exception as e:
        return f"[{self.name}] Error: {str(e)}"
```

### Input Validation

Validate inputs early:

```python
def call(self, params, **kwargs):
    # Validate required fields
    if "query" not in params:
        return "[MyTool] Missing required parameter: query"

    # Validate types
    if not isinstance(params["query"], str):
        return "[MyTool] Invalid type: query must be string"

    # Proceed with logic
    ...
```

### Documentation

Write comprehensive docstrings:

```python
def call(self, params: Union[str, dict], **kwargs) -> str:
    """Execute the tool action.

    Args:
        params: Dictionary containing:
            - query: The search query string
            - limit: Maximum results (optional, default: 10)
        **kwargs: Additional arguments

    Returns:
        Formatted results as markdown string.

    Example:
        >>> tool.call({"query": "test", "limit": 5})
        '5 results found for "test"...'
    """
```

### Retry Logic

Implement retries for external APIs:

```python
def call(self, params, **kwargs):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            result = self._make_api_call(params)
            return result
        except Exception as e:
            if attempt == max_retries - 1:
                return f"[MyTool] Failed after {max_retries} attempts: {e}"
            time.sleep(1)
```

## Advanced Features

### Async Tools

For async operations:

```python
import asyncio

class AsyncTool(BaseTool):
    async def call(self, params, **kwargs):
        result = await self._async_operation(params)
        return result
```

### Batch Processing

Support multiple inputs:

```python
def call(self, params, **kwargs):
    queries = params.get("queries", [])
    if isinstance(queries, str):
        queries = [queries]

    results = []
    for q in queries:
        results.append(self._process(q))

    return "\n=======\n".join(results)
```

### Configuration

Accept custom configuration:

```python
def __init__(self, cfg: Optional[Dict] = None):
    super().__init__(cfg)
    self.api_key = os.environ.get("MY_TOOL_API_KEY")
    self.timeout = cfg.get("timeout", 30) if cfg else 30
```

## Testing Your Tool

```python
# test_my_tool.py
from tool_my_tool import MyTool

def test_basic():
    tool = MyTool()
    result = tool.call({"query": "test"})
    assert "result" in result.lower()

def test_error_handling():
    tool = MyTool()
    result = tool.call({})
    assert "error" in result.lower() or "invalid" in result.lower()

if __name__ == "__main__":
    test_basic()
    test_error_handling()
    print("All tests passed!")
```

## Example: Calculator Tool

Complete example of a calculator tool:

```python
from qwen_agent.tools.base import BaseTool, register_tool
from typing import Optional, Dict, Union
import ast
import operator

@register_tool('calculator', allow_overwrite=True)
class Calculator(BaseTool):
    """Safe mathematical expression evaluator."""

    name = "calculator"
    description = "Evaluate mathematical expressions safely."
    parameters = {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "Mathematical expression (e.g., '2 + 2', '(5 * 3) / 2')"
            }
        },
        "required": ["expression"]
    }

    # Safe operators
    _operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
    }

    def call(self, params: Union[str, dict], **kwargs) -> str:
        try:
            expression = params["expression"]
        except:
            return "[Calculator] Missing required parameter: expression"

        try:
            result = self._safe_eval(expression)
            return f"Result: {expression} = {result}"
        except Exception as e:
            return f"[Calculator] Error evaluating '{expression}': {e}"

    def _safe_eval(self, expression):
        tree = ast.parse(expression, mode='eval')
        return self._eval_node(tree.body)

    def _eval_node(self, node):
        if isinstance(node, ast.Num):
            return node.n
        elif isinstance(node, ast.BinOp):
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            return self._operators[type(node.op)](left, right)
        else:
            raise ValueError(f"Unsupported operation: {type(node)}")
```

## See Also

- [Tools Overview](../api/tools/index.md)
- [API Reference](../api/agent.md)
