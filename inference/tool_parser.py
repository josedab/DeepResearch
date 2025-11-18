"""
Tool parser module for extracting multiple tool calls from LLM responses.

This module provides functionality to parse tool calls from LLM output,
supporting both single and multiple tool calls in a single response.
"""

import re
import json5
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


def parse_tool_calls(content: str) -> List[Dict[str, Any]]:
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
            # Handle Python tool special case with <code> tags
            if 'python' in match.lower() and '<code>' in match:
                code = extract_python_code(match)
                if code:
                    tool_calls.append({
                        'name': 'PythonInterpreter',
                        'arguments': {'code': code}
                    })
            else:
                # Standard JSON tool call
                tool_call = json5.loads(match.strip())
                tool_calls.append(tool_call)
        except Exception as e:
            logger.warning(f"Failed to parse tool call: {e}")
            # Continue parsing other tool calls

    return tool_calls


def extract_python_code(content: str) -> str:
    """Extract Python code from a tool call content.

    Args:
        content: Tool call content that may contain <code> tags

    Returns:
        Extracted Python code or empty string
    """
    try:
        if '<code>' in content and '</code>' in content:
            code = content.split('<code>')[1].split('</code>')[0].strip()
            return code
    except Exception as e:
        logger.warning(f"Failed to extract Python code: {e}")

    return ""


def has_tool_calls(content: str) -> bool:
    """Check if content contains any tool calls.

    Args:
        content: LLM response content

    Returns:
        True if content contains tool calls, False otherwise
    """
    return '<tool_call>' in content and '</tool_call>' in content


def format_tool_responses(results: List[Dict[str, Any]]) -> str:
    """Format multiple tool results into a single response.

    Args:
        results: List of result dicts with 'success', 'result', and 'tool_name'

    Returns:
        Formatted string containing all tool responses
    """
    responses = []

    for result in results:
        tool_name = result.get('tool_name', 'unknown')

        if result.get('success', False):
            response_content = result.get('result', '')
            responses.append(
                f"<tool_response name=\"{tool_name}\">\n"
                f"{response_content}\n"
                f"</tool_response>"
            )
        else:
            error = result.get('error', 'Unknown error')
            responses.append(
                f"<tool_response name=\"{tool_name}\">\n"
                f"[Error] {error}\n"
                f"</tool_response>"
            )

    return "\n".join(responses)


class ToolCallParser:
    """Class-based parser for tool calls with additional utilities."""

    def __init__(self):
        self.last_parse_count = 0

    def parse(self, content: str) -> List[Dict[str, Any]]:
        """Parse tool calls from content.

        Args:
            content: LLM response content

        Returns:
            List of parsed tool calls
        """
        tool_calls = parse_tool_calls(content)
        self.last_parse_count = len(tool_calls)
        return tool_calls

    def get_tool_names(self, content: str) -> List[str]:
        """Get list of tool names from content.

        Args:
            content: LLM response content

        Returns:
            List of tool names
        """
        tool_calls = parse_tool_calls(content)
        return [tc.get('name', '') for tc in tool_calls]

    def is_multi_tool_call(self, content: str) -> bool:
        """Check if content contains multiple tool calls.

        Args:
            content: LLM response content

        Returns:
            True if multiple tool calls found
        """
        tool_calls = parse_tool_calls(content)
        return len(tool_calls) > 1
