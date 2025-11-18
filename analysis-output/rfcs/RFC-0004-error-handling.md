# RFC-0004: Consistent Error Handling

**Status:** Draft
**Author:** Analysis Team
**Created:** 2025-11-18
**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Summary

Implement a consistent error handling strategy with typed exceptions, proper exception hierarchies, and structured error responses.

## Motivation

Current error handling has several issues:

```python
# Bare except clauses
except:
    result = 'Error: Tool call is not a valid JSON.'

# Inconsistent error messages
return "[Search] Invalid request format..."
return "[visit] Failed to read page."
return f"[Python Interpreter Error]: {str(e)}"
```

**Problems:**
1. Bare `except` catches too much (SystemExit, KeyboardInterrupt)
2. Inconsistent error message formats
3. No error classification
4. Difficult to handle errors programmatically

## Detailed Design

### Exception Hierarchy

```python
# exceptions.py

class DeepResearchError(Exception):
    """Base exception for DeepResearch."""

    def __init__(self, message: str, code: str = "UNKNOWN"):
        super().__init__(message)
        self.message = message
        self.code = code

    def to_dict(self):
        return {
            "error": self.__class__.__name__,
            "code": self.code,
            "message": self.message
        }


class ConfigurationError(DeepResearchError):
    """Configuration is invalid or missing."""

    def __init__(self, message: str):
        super().__init__(message, code="CONFIG_ERROR")


class ToolError(DeepResearchError):
    """Base class for tool errors."""
    pass


class ToolNotFoundError(ToolError):
    """Requested tool does not exist."""

    def __init__(self, tool_name: str):
        super().__init__(f"Tool '{tool_name}' not found", code="TOOL_NOT_FOUND")
        self.tool_name = tool_name


class ToolExecutionError(ToolError):
    """Tool execution failed."""

    def __init__(self, tool_name: str, message: str):
        super().__init__(f"Tool '{tool_name}' failed: {message}", code="TOOL_EXEC_ERROR")
        self.tool_name = tool_name


class ToolTimeoutError(ToolError):
    """Tool execution timed out."""

    def __init__(self, tool_name: str, timeout: int):
        super().__init__(
            f"Tool '{tool_name}' timed out after {timeout}s",
            code="TOOL_TIMEOUT"
        )
        self.tool_name = tool_name
        self.timeout = timeout


class ToolValidationError(ToolError):
    """Tool input validation failed."""

    def __init__(self, tool_name: str, message: str):
        super().__init__(
            f"Invalid parameters for '{tool_name}': {message}",
            code="TOOL_VALIDATION"
        )
        self.tool_name = tool_name


class LLMError(DeepResearchError):
    """Base class for LLM errors."""
    pass


class LLMConnectionError(LLMError):
    """Failed to connect to LLM service."""

    def __init__(self, endpoint: str):
        super().__init__(f"Failed to connect to LLM at {endpoint}", code="LLM_CONNECTION")
        self.endpoint = endpoint


class LLMTimeoutError(LLMError):
    """LLM request timed out."""

    def __init__(self, timeout: int):
        super().__init__(f"LLM request timed out after {timeout}s", code="LLM_TIMEOUT")
        self.timeout = timeout


class LLMResponseError(LLMError):
    """LLM returned invalid response."""

    def __init__(self, message: str):
        super().__init__(message, code="LLM_RESPONSE")


class QueryError(DeepResearchError):
    """Query processing errors."""
    pass


class QueryTimeoutError(QueryError):
    """Query exceeded time limit."""

    def __init__(self, timeout_minutes: int):
        super().__init__(
            f"Query timed out after {timeout_minutes} minutes",
            code="QUERY_TIMEOUT"
        )
        self.timeout_minutes = timeout_minutes


class QueryCallLimitError(QueryError):
    """Query exceeded LLM call limit."""

    def __init__(self, max_calls: int):
        super().__init__(
            f"Query exceeded {max_calls} LLM calls without answer",
            code="QUERY_CALL_LIMIT"
        )
        self.max_calls = max_calls


class TokenLimitError(QueryError):
    """Context exceeded token limit."""

    def __init__(self, token_count: int, max_tokens: int):
        super().__init__(
            f"Context ({token_count} tokens) exceeded limit ({max_tokens})",
            code="TOKEN_LIMIT"
        )
        self.token_count = token_count
        self.max_tokens = max_tokens
```

### Error Result Type

```python
# result.py
from dataclasses import dataclass
from typing import TypeVar, Generic, Union

T = TypeVar('T')

@dataclass
class Success(Generic[T]):
    value: T

@dataclass
class Failure:
    error: DeepResearchError

Result = Union[Success[T], Failure]

def is_success(result: Result) -> bool:
    return isinstance(result, Success)

def is_failure(result: Result) -> bool:
    return isinstance(result, Failure)
```

### Updated Agent Code

```python
# react_agent.py
from exceptions import (
    ToolNotFoundError, ToolExecutionError, ToolValidationError,
    LLMConnectionError, LLMTimeoutError, QueryTimeoutError
)
import json

class MultiTurnReactAgent(FnCallAgent):
    def call_server(self, msgs, planning_port, max_tries=10):
        for attempt in range(max_tries):
            try:
                chat_response = client.chat.completions.create(...)
                if content and content.strip():
                    return content.strip()
                else:
                    logger.warning("Empty response from LLM", attempt=attempt)

            except APIConnectionError as e:
                logger.error("LLM connection failed", error=str(e), attempt=attempt)
                if attempt == max_tries - 1:
                    raise LLMConnectionError(f"127.0.0.1:{planning_port}")

            except APITimeoutError as e:
                logger.error("LLM timeout", error=str(e), attempt=attempt)
                if attempt == max_tries - 1:
                    raise LLMTimeoutError(600)

            except APIError as e:
                logger.error("LLM API error", error=str(e), attempt=attempt)

            # Exponential backoff
            sleep_time = min(base_sleep_time * (2 ** attempt), 30)
            time.sleep(sleep_time + random.uniform(0, 1))

        raise LLMResponseError("All retry attempts exhausted")

    def custom_call_tool(self, tool_name: str, tool_args: dict, **kwargs):
        if tool_name not in TOOL_MAP:
            raise ToolNotFoundError(tool_name)

        try:
            result = TOOL_MAP[tool_name].call(tool_args, **kwargs)
            return result
        except json.JSONDecodeError as e:
            raise ToolValidationError(tool_name, f"Invalid JSON: {e}")
        except TimeoutError as e:
            raise ToolTimeoutError(tool_name, 60)
        except Exception as e:
            raise ToolExecutionError(tool_name, str(e))
```

### Updated Tool Code

```python
# tool_search.py
from exceptions import ToolValidationError, ToolExecutionError, ToolTimeoutError

class Search(BaseTool):
    def call(self, params: Union[str, dict], **kwargs) -> str:
        # Validate input
        if not isinstance(params, dict) or 'query' not in params:
            raise ToolValidationError(
                self.name,
                "Input must be a dict with 'query' field"
            )

        query = params["query"]
        if not query:
            raise ToolValidationError(self.name, "Query cannot be empty")

        try:
            results = self._execute_search(query)
            return self._format_results(results)
        except TimeoutError:
            raise ToolTimeoutError(self.name, 30)
        except Exception as e:
            raise ToolExecutionError(self.name, str(e))
```

### Error Handler Decorator

```python
# decorators.py
from functools import wraps
from exceptions import DeepResearchError

def handle_errors(tool_name: str):
    """Decorator to handle errors consistently."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except DeepResearchError:
                raise  # Re-raise our errors
            except json.JSONDecodeError as e:
                raise ToolValidationError(tool_name, f"JSON parse error: {e}")
            except TimeoutError as e:
                raise ToolTimeoutError(tool_name, 60)
            except Exception as e:
                raise ToolExecutionError(tool_name, str(e))
        return wrapper
    return decorator

# Usage
class Search(BaseTool):
    @handle_errors('search')
    def call(self, params, **kwargs):
        # Implementation without try/except boilerplate
        ...
```

### Error Response Formatting

```python
# For tool responses to LLM
def format_error_for_llm(error: DeepResearchError) -> str:
    """Format error for LLM to understand and potentially retry."""
    return f"[Error {error.code}] {error.message}"

# For API responses
def format_error_for_api(error: DeepResearchError) -> dict:
    """Format error for API response."""
    return {
        "success": False,
        "error": error.to_dict()
    }
```

## Example Usage

### In Agent

```python
def _run(self, data, model, **kwargs):
    try:
        # ... agent logic
        if '<tool_call>' in content:
            try:
                result = self.custom_call_tool(tool_name, tool_args)
                tool_response = f"<tool_response>\n{result}\n</tool_response>"
            except DeepResearchError as e:
                tool_response = f"<tool_response>\n{format_error_for_llm(e)}\n</tool_response>"

    except QueryTimeoutError as e:
        return {"termination": "timeout", "prediction": "", "error": e.to_dict()}
    except QueryCallLimitError as e:
        return {"termination": "call_limit", "prediction": "", "error": e.to_dict()}
```

## Implementation Plan

### Day 1
- [ ] Create exceptions.py with full hierarchy
- [ ] Create decorators.py

### Day 2
- [ ] Update react_agent.py
- [ ] Update all tool files
- [ ] Remove bare except clauses

## Backwards Compatibility

Error strings returned to LLM will have consistent format. Internal error handling changes don't affect external interfaces.

## Alternatives Considered

1. **Error codes only**: Less informative
2. **String errors**: Not programmatically useful
3. **Result monad**: More functional but complex for this codebase

## Success Criteria

- [ ] Zero bare `except:` clauses
- [ ] All errors have type and code
- [ ] Consistent error message format
- [ ] Errors are logged with context

## Effort Estimation

**Total: 2 dev-days**
- Exception hierarchy: 0.5 days
- Code updates: 1 day
- Testing: 0.5 days

---

*This RFC improves debugging and enables better observability (RFC-0003).*
