# Parallel Tool Execution

This document describes the parallel tool execution feature implemented in the DeepResearch inference module.

## Overview

The parallel execution feature enables multiple tool calls to be executed concurrently when the LLM requests them in a single response. This reduces total query time by 40-60% for multi-tool calls.

### Before (Sequential Execution)
```
Search 1: 2s → Search 2: 2s → Search 3: 2s = 6s total
```

### After (Parallel Execution)
```
Search 1: 2s ┐
Search 2: 2s ├→ 2s total
Search 3: 2s ┘
```

## Components

### 1. Tool Parser (`tool_parser.py`)

Parses multiple tool calls from LLM responses.

```python
from tool_parser import parse_tool_calls, has_tool_calls, format_tool_responses

# Check if content has tool calls
if has_tool_calls(content):
    # Parse all tool calls
    tool_calls = parse_tool_calls(content)
    # [{'name': 'search', 'arguments': {...}}, ...]
```

Key functions:
- `parse_tool_calls(content)` - Extract all tool calls from LLM output
- `has_tool_calls(content)` - Check if content contains tool calls
- `format_tool_responses(results)` - Format multiple results into response
- `extract_python_code(content)` - Extract code from Python tool calls

### 2. Parallel Executor (`parallel_executor.py`)

Executes multiple tools concurrently using ThreadPoolExecutor.

```python
from parallel_executor import ToolExecutor

executor = ToolExecutor(TOOL_MAP, max_workers=10)
results = executor.execute(tool_calls)
```

Features:
- Automatic parallelization of thread-safe tools
- Sequential execution for non-thread-safe tools
- Result ordering preservation
- Error isolation per tool

### 3. Thread Safety Flags

Each tool has a `thread_safe` attribute:

| Tool | Thread Safe | Notes |
|------|-------------|-------|
| Search | True | HTTP connections per query |
| Visit | True | HTTP/Jina API calls |
| Scholar | True | HTTP connections per query |
| PythonInterpreter | True | External sandbox service |
| FileParser | False | Uses asyncio, file I/O |

## Usage

### LLM Output Format

The LLM can now make multiple tool calls in a single response:

```xml
<think>I need to search multiple sources.</think>
<tool_call>
{"name": "search", "arguments": {"query": ["Python history"]}}
</tool_call>
<tool_call>
{"name": "search", "arguments": {"query": ["Python creator"]}}
</tool_call>
<tool_call>
{"name": "google_scholar", "arguments": {"query": ["Python programming"]}}
</tool_call>
```

### Response Format

Multiple tool results are returned in a combined format:

```xml
<tool_response name="search">
Search results for Python history...
</tool_response>
<tool_response name="search">
Search results for Python creator...
</tool_response>
<tool_response name="google_scholar">
Scholar results for Python programming...
</tool_response>
```

## Configuration

### Max Workers

Adjust the maximum number of concurrent workers:

```python
# In react_agent.py
TOOL_EXECUTOR = ToolExecutor(TOOL_MAP, max_workers=10)
```

### Adding Thread Safety Flag to New Tools

When creating new tools, add the `thread_safe` attribute:

```python
@register_tool("my_tool", allow_overwrite=True)
class MyTool(BaseTool):
    name = "my_tool"
    description = "My tool description"
    thread_safe = True  # or False if not thread-safe
```

## Testing

Run tests with pytest:

```bash
cd inference
pytest test_parallel_execution.py -v
```

Test categories:
- Tool parser tests
- Parallel executor tests
- Integration tests
- Performance benchmarks

## Performance

Expected performance improvements:
- **40-60% reduction** in multi-tool query time
- **No regression** for single-tool queries
- **Linear scaling** with number of parallel tools

### Benchmark Results

For 5 tools with 50ms delay each:
- Sequential: ~250ms
- Parallel: ~50ms (5x speedup)

## Backwards Compatibility

- Single tool calls work unchanged
- Multiple call syntax is additive
- Existing prompts continue to function

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│  LLM Output │ ──▶ │ Tool Parser  │ ──▶ │ Parallel        │
│             │     │              │     │ Executor        │
└─────────────┘     └──────────────┘     └────────┬────────┘
                                                  │
                    ┌─────────────────────────────┼─────────────────────────────┐
                    │                             │                             │
                    ▼                             ▼                             ▼
            ┌───────────────┐           ┌───────────────┐           ┌───────────────┐
            │ Tool Thread 1 │           │ Tool Thread 2 │           │ Tool Thread N │
            │ (search)      │           │ (scholar)     │           │ (visit)       │
            └───────┬───────┘           └───────┬───────┘           └───────┬───────┘
                    │                           │                           │
                    └───────────────────────────┼───────────────────────────┘
                                                │
                                                ▼
                                    ┌───────────────────┐
                                    │ Combined Results  │
                                    └───────────────────┘
```

## Error Handling

- Each tool error is isolated
- Failures don't affect other tools
- Error messages are returned per tool

Example error response:
```xml
<tool_response name="search">
Search results...
</tool_response>
<tool_response name="unknown_tool">
[Error] Tool 'unknown_tool' not found
</tool_response>
```

## Files Modified/Created

### New Files
- `inference/tool_parser.py` - Tool call parsing
- `inference/parallel_executor.py` - Parallel execution
- `inference/test_parallel_execution.py` - Tests

### Modified Files
- `inference/react_agent.py` - Uses parallel executor
- `inference/prompt.py` - Multiple tool call support
- `inference/tool_*.py` - Thread safety flags

## Future Improvements

1. **Async Execution** - Full async/await support for better I/O handling
2. **Dependency Graph** - Automatic detection of tool dependencies
3. **Rate Limiting** - Built-in rate limiting per tool type
4. **Caching** - Result caching for duplicate calls
5. **Metrics** - Performance metrics and monitoring

## References

- RFC-0006: Parallel Tool Execution
- ThreadPoolExecutor documentation
- asyncio for async operations
