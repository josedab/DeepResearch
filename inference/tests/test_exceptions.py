"""
Tests for the DeepResearch exception hierarchy and error handling.

This module tests:
- Exception hierarchy and attributes
- Error formatting functions
- Result type operations
- Decorator behavior
"""

import pytest
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from exceptions import (
    DeepResearchError,
    ConfigurationError,
    ToolError,
    ToolNotFoundError,
    ToolExecutionError,
    ToolTimeoutError,
    ToolValidationError,
    LLMError,
    LLMConnectionError,
    LLMTimeoutError,
    LLMResponseError,
    QueryError,
    QueryTimeoutError,
    QueryCallLimitError,
    TokenLimitError,
    FileParserError,
    format_error_for_llm,
    format_error_for_api,
)
from result import Success, Failure, is_success, is_failure, unwrap, unwrap_or, map_result
from decorators import handle_errors, validate_params


class TestExceptionHierarchy:
    """Test the exception class hierarchy and inheritance."""

    def test_base_exception(self):
        """Test DeepResearchError base class."""
        error = DeepResearchError("Test error", "TEST_CODE")
        assert error.message == "Test error"
        assert error.code == "TEST_CODE"
        assert str(error) == "Test error"

    def test_base_exception_default_code(self):
        """Test DeepResearchError default code."""
        error = DeepResearchError("Test error")
        assert error.code == "UNKNOWN"

    def test_configuration_error(self):
        """Test ConfigurationError."""
        error = ConfigurationError("Missing config")
        assert error.code == "CONFIG_ERROR"
        assert isinstance(error, DeepResearchError)

    def test_tool_not_found_error(self):
        """Test ToolNotFoundError."""
        error = ToolNotFoundError("my_tool")
        assert error.tool_name == "my_tool"
        assert error.code == "TOOL_NOT_FOUND"
        assert "my_tool" in error.message
        assert isinstance(error, ToolError)

    def test_tool_execution_error(self):
        """Test ToolExecutionError."""
        error = ToolExecutionError("search", "Connection failed")
        assert error.tool_name == "search"
        assert error.code == "TOOL_EXEC_ERROR"
        assert "search" in error.message
        assert "Connection failed" in error.message

    def test_tool_timeout_error(self):
        """Test ToolTimeoutError."""
        error = ToolTimeoutError("visit", 30)
        assert error.tool_name == "visit"
        assert error.timeout == 30
        assert error.code == "TOOL_TIMEOUT"
        assert "30s" in error.message

    def test_tool_validation_error(self):
        """Test ToolValidationError."""
        error = ToolValidationError("search", "Missing query")
        assert error.tool_name == "search"
        assert error.code == "TOOL_VALIDATION"
        assert "Missing query" in error.message

    def test_llm_connection_error(self):
        """Test LLMConnectionError."""
        error = LLMConnectionError("localhost:8080")
        assert error.endpoint == "localhost:8080"
        assert error.code == "LLM_CONNECTION"
        assert isinstance(error, LLMError)

    def test_llm_timeout_error(self):
        """Test LLMTimeoutError."""
        error = LLMTimeoutError(600)
        assert error.timeout == 600
        assert error.code == "LLM_TIMEOUT"
        assert "600s" in error.message

    def test_llm_response_error(self):
        """Test LLMResponseError."""
        error = LLMResponseError("Invalid JSON")
        assert error.code == "LLM_RESPONSE"

    def test_query_timeout_error(self):
        """Test QueryTimeoutError."""
        error = QueryTimeoutError(30)
        assert error.timeout_minutes == 30
        assert error.code == "QUERY_TIMEOUT"
        assert "30 minutes" in error.message

    def test_query_call_limit_error(self):
        """Test QueryCallLimitError."""
        error = QueryCallLimitError(100)
        assert error.max_calls == 100
        assert error.code == "QUERY_CALL_LIMIT"
        assert "100" in error.message

    def test_token_limit_error(self):
        """Test TokenLimitError."""
        error = TokenLimitError(150000, 128000)
        assert error.token_count == 150000
        assert error.max_tokens == 128000
        assert error.code == "TOKEN_LIMIT"
        assert "150000" in error.message
        assert "128000" in error.message

    def test_file_parser_error(self):
        """Test FileParserError."""
        inner_error = ValueError("Invalid format")
        error = FileParserError("Parse failed", exception=inner_error)
        assert error.exception == inner_error
        assert error.code == "FILE_PARSE_ERROR"
        assert isinstance(error, ToolError)


class TestToDict:
    """Test the to_dict() serialization method."""

    def test_base_to_dict(self):
        """Test base class to_dict."""
        error = DeepResearchError("Test error", "TEST")
        d = error.to_dict()
        assert d["error"] == "DeepResearchError"
        assert d["code"] == "TEST"
        assert d["message"] == "Test error"

    def test_derived_to_dict(self):
        """Test derived class to_dict includes correct class name."""
        error = ToolNotFoundError("search")
        d = error.to_dict()
        assert d["error"] == "ToolNotFoundError"
        assert d["code"] == "TOOL_NOT_FOUND"


class TestErrorFormatting:
    """Test error formatting functions."""

    def test_format_error_for_llm(self):
        """Test formatting error for LLM consumption."""
        error = ToolNotFoundError("search")
        formatted = format_error_for_llm(error)
        assert formatted.startswith("[Error TOOL_NOT_FOUND]")
        assert "search" in formatted

    def test_format_error_for_api(self):
        """Test formatting error for API response."""
        error = ToolExecutionError("visit", "Network error")
        result = format_error_for_api(error)
        assert result["success"] is False
        assert "error" in result
        assert result["error"]["code"] == "TOOL_EXEC_ERROR"


class TestResultType:
    """Test the Result type (Success/Failure)."""

    def test_success_creation(self):
        """Test creating a Success result."""
        result = Success("hello")
        assert result.value == "hello"

    def test_failure_creation(self):
        """Test creating a Failure result."""
        error = DeepResearchError("Test")
        result = Failure(error)
        assert result.error == error

    def test_is_success(self):
        """Test is_success helper."""
        assert is_success(Success(42))
        assert not is_success(Failure(DeepResearchError("Test")))

    def test_is_failure(self):
        """Test is_failure helper."""
        assert is_failure(Failure(DeepResearchError("Test")))
        assert not is_failure(Success(42))

    def test_unwrap_success(self):
        """Test unwrapping a successful result."""
        result = Success("value")
        assert unwrap(result) == "value"

    def test_unwrap_failure(self):
        """Test unwrapping a failed result raises exception."""
        error = DeepResearchError("Test")
        result = Failure(error)
        with pytest.raises(DeepResearchError):
            unwrap(result)

    def test_unwrap_or_success(self):
        """Test unwrap_or with successful result."""
        result = Success("value")
        assert unwrap_or(result, "default") == "value"

    def test_unwrap_or_failure(self):
        """Test unwrap_or with failed result returns default."""
        result = Failure(DeepResearchError("Test"))
        assert unwrap_or(result, "default") == "default"

    def test_map_result_success(self):
        """Test map_result on successful result."""
        result = Success(10)
        mapped = map_result(result, lambda x: x * 2)
        assert is_success(mapped)
        assert mapped.value == 20

    def test_map_result_failure(self):
        """Test map_result on failed result passes through."""
        error = DeepResearchError("Test")
        result = Failure(error)
        mapped = map_result(result, lambda x: x * 2)
        assert is_failure(mapped)
        assert mapped.error == error


class TestHandleErrorsDecorator:
    """Test the handle_errors decorator."""

    def test_decorator_passes_through_success(self):
        """Test decorator passes through successful execution."""
        @handle_errors("test_tool")
        def successful_func():
            return "success"

        assert successful_func() == "success"

    def test_decorator_reraises_deep_research_errors(self):
        """Test decorator re-raises DeepResearchError unchanged."""
        @handle_errors("test_tool")
        def raises_tool_error():
            raise ToolNotFoundError("missing")

        with pytest.raises(ToolNotFoundError):
            raises_tool_error()

    def test_decorator_converts_json_error(self):
        """Test decorator converts JSONDecodeError to ToolValidationError."""
        import json

        @handle_errors("test_tool")
        def raises_json_error():
            raise json.JSONDecodeError("Test", "doc", 0)

        with pytest.raises(ToolValidationError) as exc_info:
            raises_json_error()
        assert exc_info.value.tool_name == "test_tool"

    def test_decorator_converts_timeout(self):
        """Test decorator converts TimeoutError to ToolTimeoutError."""
        @handle_errors("test_tool")
        def raises_timeout():
            raise TimeoutError()

        with pytest.raises(ToolTimeoutError) as exc_info:
            raises_timeout()
        assert exc_info.value.tool_name == "test_tool"

    def test_decorator_converts_value_error(self):
        """Test decorator converts ValueError to ToolValidationError."""
        @handle_errors("test_tool")
        def raises_value_error():
            raise ValueError("bad value")

        with pytest.raises(ToolValidationError) as exc_info:
            raises_value_error()
        assert "bad value" in exc_info.value.message

    def test_decorator_converts_generic_exception(self):
        """Test decorator converts generic Exception to ToolExecutionError."""
        @handle_errors("test_tool")
        def raises_generic():
            raise RuntimeError("something broke")

        with pytest.raises(ToolExecutionError) as exc_info:
            raises_generic()
        assert "something broke" in exc_info.value.message


class TestValidateParamsDecorator:
    """Test the validate_params decorator."""

    def test_validates_required_params(self):
        """Test decorator validates required parameters exist."""
        class MockTool:
            name = "mock_tool"

            @validate_params(["query"])
            def call(self, params):
                return params["query"]

        tool = MockTool()
        result = tool.call({"query": "test"})
        assert result == "test"

    def test_raises_on_missing_params(self):
        """Test decorator raises error on missing parameters."""
        class MockTool:
            name = "mock_tool"

            @validate_params(["query", "limit"])
            def call(self, params):
                return params

        tool = MockTool()
        with pytest.raises(ToolValidationError) as exc_info:
            tool.call({"query": "test"})
        assert "limit" in str(exc_info.value.message)

    def test_handles_string_input(self):
        """Test decorator handles JSON string input."""
        class MockTool:
            name = "mock_tool"

            @validate_params(["query"])
            def call(self, params):
                return params["query"]

        tool = MockTool()
        result = tool.call('{"query": "test"}')
        assert result == "test"

    def test_handles_single_param_string(self):
        """Test decorator handles plain string for single param."""
        class MockTool:
            name = "mock_tool"

            @validate_params(["query"])
            def call(self, params):
                return params["query"]

        tool = MockTool()
        result = tool.call("test query")
        assert result == "test query"


class TestInheritance:
    """Test exception class inheritance."""

    def test_all_errors_inherit_from_base(self):
        """Test all error classes inherit from DeepResearchError."""
        errors = [
            ConfigurationError("test"),
            ToolNotFoundError("test"),
            ToolExecutionError("test", "msg"),
            ToolTimeoutError("test", 30),
            ToolValidationError("test", "msg"),
            LLMConnectionError("endpoint"),
            LLMTimeoutError(600),
            LLMResponseError("msg"),
            QueryTimeoutError(30),
            QueryCallLimitError(100),
            TokenLimitError(1000, 500),
        ]
        for error in errors:
            assert isinstance(error, DeepResearchError)

    def test_tool_errors_inherit_from_tool_error(self):
        """Test tool error classes inherit from ToolError."""
        errors = [
            ToolNotFoundError("test"),
            ToolExecutionError("test", "msg"),
            ToolTimeoutError("test", 30),
            ToolValidationError("test", "msg"),
        ]
        for error in errors:
            assert isinstance(error, ToolError)

    def test_llm_errors_inherit_from_llm_error(self):
        """Test LLM error classes inherit from LLMError."""
        errors = [
            LLMConnectionError("endpoint"),
            LLMTimeoutError(600),
            LLMResponseError("msg"),
        ]
        for error in errors:
            assert isinstance(error, LLMError)

    def test_query_errors_inherit_from_query_error(self):
        """Test query error classes inherit from QueryError."""
        errors = [
            QueryTimeoutError(30),
            QueryCallLimitError(100),
            TokenLimitError(1000, 500),
        ]
        for error in errors:
            assert isinstance(error, QueryError)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
