# Tools Overview

DeepResearch includes a suite of tools that the agent can use to gather information and execute code.

## Available Tools

| Tool | Name | Description |
|------|------|-------------|
| [Search](search.md) | `search` | Web search via Serper.dev |
| [Visit](visit.md) | `visit` | Webpage reading via Jina.ai |
| [Python](python.md) | `PythonInterpreter` | Sandboxed code execution |
| [File Parser](file-parser.md) | `parse_file` | Document parsing |
| Scholar | `google_scholar` | Academic paper search |

## Tool Architecture

All tools inherit from `BaseTool` and implement:

- `name`: Tool identifier
- `description`: Human-readable description for LLM
- `parameters`: JSON schema for inputs
- `call()`: Main execution method

## Tool Registration

Tools are registered using the `@register_tool` decorator:

```python
from qwen_agent.tools.base import BaseTool, register_tool

@register_tool('my_tool', allow_overwrite=True)
class MyTool(BaseTool):
    name = "my_tool"
    description = "Description for the LLM"
    parameters = {
        "type": "object",
        "properties": {
            "input": {"type": "string"}
        },
        "required": ["input"]
    }

    def call(self, params, **kwargs):
        # Implementation
        return result
```

## Tool Call Format

The agent calls tools using this format:

```xml
<tool_call>
{"name": "search", "arguments": {"query": ["search term"]}}
</tool_call>
```

## Tool Response Format

Tool responses are wrapped in:

```xml
<tool_response>
Result content here
</tool_response>
```

## Common Patterns

### Batch Processing

Most tools support processing multiple items:

```python
# Single query
search.call({"query": ["term"]})

# Multiple queries
search.call({"query": ["term1", "term2", "term3"]})
```

### Error Handling

Tools return error strings instead of raising exceptions:

```python
# Invalid input
result = search.call({"wrong_key": "value"})
# Returns: "[Search] Invalid request format: ..."
```

### Timeout Handling

Tools implement their own timeout handling:

```python
# Visit tool timeout
visit.call({
    "url": "https://slow-site.com",
    "goal": "Get content"
}, timeout=100)
```

## Creating Custom Tools

See the [Creating Custom Tools](../../guides/creating-tools.md) guide for detailed instructions.
