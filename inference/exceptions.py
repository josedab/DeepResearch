"""
Exception hierarchy for DeepResearch.

This module defines a consistent exception hierarchy for all DeepResearch errors.
All exceptions inherit from DeepResearchError and include:
- A human-readable message
- An error code for programmatic handling
- A to_dict() method for serialization
"""

from typing import Optional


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


# Tool Errors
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


# LLM Errors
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


# Query Errors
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


# File Parser Errors (for integration with existing FileParserError)
class FileParserError(ToolError):
    """Document parsing error."""

    def __init__(self, message: str, code: str = "FILE_PARSE_ERROR", exception: Optional[Exception] = None):
        super().__init__(message, code=code)
        self.exception = exception


# Helper functions for error formatting
def format_error_for_llm(error: DeepResearchError) -> str:
    """Format error for LLM to understand and potentially retry."""
    return f"[Error {error.code}] {error.message}"


def format_error_for_api(error: DeepResearchError) -> dict:
    """Format error for API response."""
    return {
        "success": False,
        "error": error.to_dict()
    }
