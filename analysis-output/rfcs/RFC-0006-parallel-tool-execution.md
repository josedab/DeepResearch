# RFC-0006: Parallel Tool Execution

**Status:** Draft
**Author:** Analysis Team
**Created:** 2025-11-18
**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Summary

Enable parallel execution of multiple tools when the LLM requests them in a single response, reducing total query time by 40-60%.

## Motivation

Currently, tools are executed sequentially even when independent:

```python
# Current: Sequential execution
if '<tool_call>' in content and '</tool_call>' in content:
    tool_call = content.split('<tool_call>')[1].split('</tool_call>')[0]
    result = self.custom_call_tool(tool_name, tool_args)
```

When the model calls multiple tools (e.g., 3 search queries), they're processed one at a time:

```
Search 1: 2s → Search 2: 2s → Search 3: 2s = 6s total
```

With parallel execution:

```
Search 1: 2s ┐
Search 2: 2s ├→ 2s total
Search 3: 2s ┘
```

This can reduce query time by 40-60% for multi-tool calls.

## Detailed Design

### Multiple Tool Call Detection

Update prompt to support multiple tool calls:

```python
# prompt.py
SYSTEM_PROMPT = """...
You may call multiple tools in a single response when they can run independently.
For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call>
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call>
..."""
```

### Tool Call Parser

```python
# tool_parser.py
import re
from typing import List, Dict
import json5

def parse_tool_calls(content: str) -> List[Dict]:
    """Extract all tool calls from content.

    Args:
        content: LLM response containing tool_call tags

    Returns:
        List of tool call dictionaries with 'name' and 'arguments'
    """
    tool_calls = []
    pattern = r'<tool_call>(.*?)</tool_call>'

    matches = re.findall(pattern, content, re.DOTALL)

    for match in matches:
        try:
            # Handle Python tool special case
            if 'python' in match.lower() and '<code>' in match:
                code = match.split('<code>')[1].split('</code>')[0].strip()
                tool_calls.append({
                    'name': 'PythonInterpreter',
                    'arguments': {'code': code}
                })
            else:
                tool_call = json5.loads(match.strip())
                tool_calls.append(tool_call)
        except Exception as e:
            # Log error but continue parsing
            logger.warning(f"Failed to parse tool call: {e}")

    return tool_calls
```

### Parallel Executor

```python
# parallel_executor.py
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any
import threading

class ToolExecutor:
    """Execute multiple tools in parallel."""

    def __init__(self, tool_map: Dict, max_workers: int = 10):
        self.tool_map = tool_map
        self.max_workers = max_workers

    def execute(self, tool_calls: List[Dict], **kwargs) -> List[Dict[str, Any]]:
        """Execute multiple tool calls in parallel.

        Args:
            tool_calls: List of tool call dicts with 'name' and 'arguments'

        Returns:
            List of results in same order as input
        """
        if len(tool_calls) == 1:
            # Single call, no parallelism needed
            return [self._execute_single(tool_calls[0], **kwargs)]

        results = [None] * len(tool_calls)

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_idx = {
                executor.submit(
                    self._execute_single, call, **kwargs
                ): idx for idx, call in enumerate(tool_calls)
            }

            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                try:
                    results[idx] = future.result()
                except Exception as e:
                    results[idx] = {
                        'success': False,
                        'error': str(e),
                        'tool_name': tool_calls[idx].get('name', 'unknown')
                    }

        return results

    def _execute_single(self, tool_call: Dict, **kwargs) -> Dict[str, Any]:
        """Execute a single tool call.

        Returns:
            Dict with 'success', 'result', and 'tool_name'
        """
        tool_name = tool_call.get('name', '')
        tool_args = tool_call.get('arguments', {})

        if tool_name not in self.tool_map:
            return {
                'success': False,
                'error': f"Tool '{tool_name}' not found",
                'tool_name': tool_name
            }

        try:
            tool_args["params"] = tool_args
            result = self.tool_map[tool_name].call(tool_args, **kwargs)
            return {
                'success': True,
                'result': result,
                'tool_name': tool_name
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'tool_name': tool_name
            }
```

### Updated Agent

```python
# react_agent.py
from tool_parser import parse_tool_calls
from parallel_executor import ToolExecutor

class MultiTurnReactAgent(FnCallAgent):
    def __init__(self, ...):
        ...
        self.tool_executor = ToolExecutor(TOOL_MAP, max_workers=10)

    def _run(self, data, model, **kwargs):
        ...
        while num_llm_calls_available > 0:
            content = self.call_server(messages, planning_port)
            messages.append({"role": "assistant", "content": content.strip()})

            # Parse all tool calls
            tool_calls = parse_tool_calls(content)

            if tool_calls:
                # Execute in parallel
                results = self.tool_executor.execute(tool_calls, **kwargs)

                # Format combined response
                combined_response = self._format_tool_responses(results)
                messages.append({"role": "user", "content": combined_response})

            if '<answer>' in content:
                break

    def _format_tool_responses(self, results: List[Dict]) -> str:
        """Format multiple tool results into a single response."""
        responses = []
        for result in results:
            if result['success']:
                responses.append(
                    f"<tool_response name=\"{result['tool_name']}\">\n"
                    f"{result['result']}\n"
                    f"</tool_response>"
                )
            else:
                responses.append(
                    f"<tool_response name=\"{result['tool_name']}\">\n"
                    f"[Error] {result['error']}\n"
                    f"</tool_response>"
                )

        return "\n".join(responses)
```

### Thread Safety Considerations

Some tools may not be thread-safe. Add a flag:

```python
class BaseTool:
    thread_safe = True  # Override if not thread-safe

class PythonInterpreter(BaseTool):
    thread_safe = True  # Uses external sandbox

class FileParser(BaseTool):
    thread_safe = False  # Uses shared cache
```

Executor handles this:

```python
def execute(self, tool_calls: List[Dict], **kwargs) -> List[Dict[str, Any]]:
    # Separate thread-safe from not
    safe_calls = [(i, c) for i, c in enumerate(tool_calls)
                  if self.tool_map[c['name']].thread_safe]
    unsafe_calls = [(i, c) for i, c in enumerate(tool_calls)
                    if not self.tool_map[c['name']].thread_safe]

    results = [None] * len(tool_calls)

    # Execute safe calls in parallel
    if safe_calls:
        with ThreadPoolExecutor(...) as executor:
            ...

    # Execute unsafe calls sequentially
    for idx, call in unsafe_calls:
        results[idx] = self._execute_single(call, **kwargs)

    return results
```

## Example Usage

### LLM Output

```xml
<think>I need to search for information from multiple sources.</think>
<tool_call>
{"name": "search", "arguments": {"query": ["Python history"]}}
</tool_call>
<tool_call>
{"name": "search", "arguments": {"query": ["Python creator"]}}
</tool_call>
<tool_call>
{"name": "google_scholar", "arguments": {"query": ["Python programming language"]}}
</tool_call>
```

### Agent Processing

```python
tool_calls = parse_tool_calls(content)
# [{'name': 'search', 'arguments': ...}, ...]

results = tool_executor.execute(tool_calls)
# All three execute simultaneously

response = format_tool_responses(results)
# Combined response for LLM
```

## Implementation Plan

### Week 1
- [ ] Create tool_parser.py
- [ ] Create parallel_executor.py
- [ ] Update prompt for multiple calls

### Week 2
- [ ] Integrate with react_agent.py
- [ ] Add thread safety flags
- [ ] Comprehensive testing
- [ ] Performance benchmarking

## Backwards Compatibility

Single tool calls continue to work unchanged. Multiple call syntax is additive.

## Alternatives Considered

1. **Async/await**: More complex, tools are sync
2. **Process pool**: Higher overhead
3. **No parallelism**: Status quo, slower

## Risks

1. **Race conditions**: Mitigated by careful design
2. **Resource exhaustion**: Limited by max_workers
3. **Error propagation**: Each tool error is isolated

## Success Criteria

- [ ] Multiple tool calls detected and executed
- [ ] 40%+ reduction in multi-tool query time
- [ ] No regressions in single-tool queries
- [ ] Thread safety maintained

## Effort Estimation

**Total: 8 dev-days**
- Parser: 1 day
- Executor: 2 days
- Agent integration: 2 days
- Testing: 2 days
- Benchmarking: 1 day

---

*This RFC provides significant performance improvement for complex queries.*
