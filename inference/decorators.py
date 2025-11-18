"""
Decorators for consistent error handling in DeepResearch.

This module provides decorators that wrap functions with consistent
error handling, converting various exceptions to the standard
DeepResearch exception hierarchy.
"""

import json
from functools import wraps
from typing import Callable

from .exceptions import (
    DeepResearchError,
    ToolExecutionError,
    ToolTimeoutError,
    ToolValidationError,
)


def handle_errors(tool_name: str) -> Callable:
    """
    Decorator to handle errors consistently for tool functions.

    This decorator catches common exceptions and converts them to the
    appropriate DeepResearch exception type. It re-raises DeepResearchError
    exceptions unchanged.

    Args:
        tool_name: The name of the tool for error context

    Returns:
        A decorated function with consistent error handling

    Example:
        @handle_errors('search')
        def call(self, params, **kwargs):
            # Implementation without try/except boilerplate
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except DeepResearchError:
                raise  # Re-raise our errors unchanged
            except json.JSONDecodeError as e:
                raise ToolValidationError(tool_name, f"JSON parse error: {e}")
            except TimeoutError as e:
                raise ToolTimeoutError(tool_name, 60)
            except ValueError as e:
                raise ToolValidationError(tool_name, str(e))
            except TypeError as e:
                raise ToolValidationError(tool_name, f"Type error: {e}")
            except Exception as e:
                raise ToolExecutionError(tool_name, str(e))
        return wrapper
    return decorator


def handle_llm_errors(func: Callable) -> Callable:
    """
    Decorator to handle LLM-related errors.

    This decorator is designed for functions that interact with LLM services.
    It catches connection and timeout errors and converts them to the
    appropriate LLM exception types.

    Args:
        func: The function to decorate

    Returns:
        A decorated function with LLM error handling
    """
    from .exceptions import LLMConnectionError, LLMTimeoutError, LLMResponseError

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except DeepResearchError:
            raise  # Re-raise our errors unchanged
        except ConnectionError as e:
            raise LLMConnectionError(str(e))
        except TimeoutError as e:
            raise LLMTimeoutError(60)
        except Exception as e:
            raise LLMResponseError(str(e))
    return wrapper


def validate_params(required_params: list) -> Callable:
    """
    Decorator to validate required parameters.

    This decorator checks that the first argument (params) contains
    all required keys before executing the function.

    Args:
        required_params: List of required parameter names

    Returns:
        A decorated function with parameter validation

    Example:
        @validate_params(['query'])
        def call(self, params, **kwargs):
            # params is guaranteed to have 'query' key
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(self, params, *args, **kwargs):
            # Handle string params
            if isinstance(params, str):
                try:
                    params = json.loads(params)
                except json.JSONDecodeError:
                    # For single-param tools, treat string as the first required param
                    if len(required_params) == 1:
                        params = {required_params[0]: params}
                    else:
                        raise ToolValidationError(
                            getattr(self, 'name', 'unknown'),
                            f"Input must be JSON with required fields: {required_params}"
                        )

            # Validate dict type
            if not isinstance(params, dict):
                raise ToolValidationError(
                    getattr(self, 'name', 'unknown'),
                    f"Input must be a dict with required fields: {required_params}"
                )

            # Check required params
            missing = [p for p in required_params if p not in params]
            if missing:
                raise ToolValidationError(
                    getattr(self, 'name', 'unknown'),
                    f"Missing required parameters: {missing}"
                )

            return func(self, params, *args, **kwargs)
        return wrapper
    return decorator
