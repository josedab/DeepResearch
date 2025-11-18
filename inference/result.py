"""
Result type for DeepResearch.

This module provides a Result type that encapsulates either a success value
or a failure with an error. This enables functional error handling patterns.
"""

from dataclasses import dataclass
from typing import TypeVar, Generic, Union

from .exceptions import DeepResearchError

T = TypeVar('T')


@dataclass
class Success(Generic[T]):
    """Represents a successful result containing a value."""
    value: T


@dataclass
class Failure:
    """Represents a failed result containing an error."""
    error: DeepResearchError


Result = Union[Success[T], Failure]


def is_success(result: Result) -> bool:
    """Check if the result is a success."""
    return isinstance(result, Success)


def is_failure(result: Result) -> bool:
    """Check if the result is a failure."""
    return isinstance(result, Failure)


def unwrap(result: Result[T]) -> T:
    """
    Unwrap a result, returning the value if successful or raising the error if failed.

    Args:
        result: The result to unwrap

    Returns:
        The success value

    Raises:
        DeepResearchError: If the result is a failure
    """
    if isinstance(result, Success):
        return result.value
    else:
        raise result.error


def unwrap_or(result: Result[T], default: T) -> T:
    """
    Unwrap a result, returning the value if successful or the default if failed.

    Args:
        result: The result to unwrap
        default: The default value to return on failure

    Returns:
        The success value or the default
    """
    if isinstance(result, Success):
        return result.value
    else:
        return default


def map_result(result: Result[T], func) -> Result:
    """
    Apply a function to the success value if present.

    Args:
        result: The result to map over
        func: The function to apply to the success value

    Returns:
        A new Result with the mapped value or the original failure
    """
    if isinstance(result, Success):
        try:
            return Success(func(result.value))
        except DeepResearchError as e:
            return Failure(e)
    else:
        return result
