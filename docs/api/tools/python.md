# Python Interpreter Tool

Sandboxed Python code execution using SandboxFusion.

## Overview

The PythonInterpreter tool executes Python code in a secure sandbox environment and returns the output.

## API Reference

::: tool_python.PythonInterpreter
    options:
      members:
        - __init__
        - call
        - call_specific_endpoint
        - function
        - args_format
        - observation
      show_root_heading: true
      show_source: true

## Usage Examples

### Basic Execution

```python
from tool_python import PythonInterpreter

interpreter = PythonInterpreter()
result = interpreter.call("""
print("Hello, World!")
""")
print(result)
# Output: stdout:\nHello, World!
```

### Mathematical Computation

```python
result = interpreter.call("""
import math

# Calculate compound interest
principal = 1000
rate = 0.05
years = 10
amount = principal * (1 + rate) ** years

print(f"Final amount: ${amount:.2f}")
""")
```

### Data Analysis

```python
result = interpreter.call("""
import json

data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
mean = sum(data) / len(data)
variance = sum((x - mean) ** 2 for x in data) / len(data)

print(f"Mean: {mean}")
print(f"Variance: {variance}")
print(f"Std Dev: {variance ** 0.5:.2f}")
""")
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `SANDBOX_FUSION_ENDPOINT` | Comma-separated sandbox URLs | Yes |

### Example Configuration

```bash
# Single endpoint
SANDBOX_FUSION_ENDPOINT=http://localhost:8080

# Multiple endpoints for load balancing
SANDBOX_FUSION_ENDPOINT=http://sandbox1:8080,http://sandbox2:8080
```

## Tool Call Format

When called by the agent:

```xml
<tool_call>
{"purpose": "Calculate statistics", "name": "PythonInterpreter", "arguments": {"code": ""}}
<code>
import statistics
data = [1, 2, 3, 4, 5]
print(statistics.mean(data))
</code>
</tool_call>
```

## Response Format

```
stdout:
[standard output]

stderr:
[standard error if any]
```

## Timeout Handling

- Default timeout: 50 seconds
- Timeout message: `[PythonInterpreter Error] TimeoutError: Execution timed out.`

## Available Libraries

The sandbox includes common Python libraries:

- **Data**: `numpy`, `pandas`, `json`
- **Math**: `math`, `statistics`
- **Text**: `re`, `string`
- **Other**: Standard library modules

!!! note
    Available libraries depend on your SandboxFusion configuration.

## Error Handling

| Error | Cause | Solution |
|-------|-------|----------|
| `Empty code` | No code provided | Check code extraction |
| `TimeoutError` | Execution too long | Optimize code or increase timeout |
| `All attempts failed` | Endpoint issues | Check sandbox health |

## Retry Logic

- Retries up to 8 times across different endpoints
- Random endpoint selection for load balancing
- Returns last error after exhausting retries

## Security

- Code runs in isolated sandbox
- No network access (by default)
- No file system persistence
- Resource limits enforced

## Testing Endpoints

```python
# Test a specific endpoint
interpreter = PythonInterpreter()
success, result, time = interpreter.call_specific_endpoint(
    {"code": "print('test')"},
    "http://localhost:8080",
    timeout=10
)
print(f"Success: {success}, Time: {time}s")
```

## See Also

- [Tools Overview](index.md)
- [SandboxFusion](https://github.com/bytedance/SandboxFusion)
