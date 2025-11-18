"""
Tests for parallel tool execution functionality.

Run with: pytest test_parallel_execution.py -v
"""

import pytest
import time
from unittest.mock import Mock, MagicMock, patch
from typing import Dict, Any

from tool_parser import (
    parse_tool_calls,
    has_tool_calls,
    format_tool_responses,
    extract_python_code,
    ToolCallParser
)
from parallel_executor import ToolExecutor, execute_tools_parallel


# =============================================================================
# Tool Parser Tests
# =============================================================================

class TestToolParser:
    """Tests for the tool_parser module."""

    def test_parse_single_tool_call(self):
        """Test parsing a single tool call."""
        content = '''
        <think>I need to search for information</think>
        <tool_call>
        {"name": "search", "arguments": {"query": ["Python history"]}}
        </tool_call>
        '''
        tool_calls = parse_tool_calls(content)
        assert len(tool_calls) == 1
        assert tool_calls[0]['name'] == 'search'
        assert tool_calls[0]['arguments']['query'] == ['Python history']

    def test_parse_multiple_tool_calls(self):
        """Test parsing multiple tool calls."""
        content = '''
        <think>I need to search from multiple sources</think>
        <tool_call>
        {"name": "search", "arguments": {"query": ["Python history"]}}
        </tool_call>
        <tool_call>
        {"name": "search", "arguments": {"query": ["Python creator"]}}
        </tool_call>
        <tool_call>
        {"name": "google_scholar", "arguments": {"query": ["Python programming"]}}
        </tool_call>
        '''
        tool_calls = parse_tool_calls(content)
        assert len(tool_calls) == 3
        assert tool_calls[0]['name'] == 'search'
        assert tool_calls[1]['name'] == 'search'
        assert tool_calls[2]['name'] == 'google_scholar'

    def test_parse_python_tool_call(self):
        """Test parsing Python interpreter tool call with code tags."""
        content = '''
        <tool_call>
        {"name": "PythonInterpreter", "arguments": {}}
        <code>
        print("Hello, World!")
        </code>
        </tool_call>
        '''
        tool_calls = parse_tool_calls(content)
        assert len(tool_calls) == 1
        assert tool_calls[0]['name'] == 'PythonInterpreter'
        assert 'print("Hello, World!")' in tool_calls[0]['arguments']['code']

    def test_extract_python_code(self):
        """Test extracting Python code from content."""
        content = '''
        {"name": "PythonInterpreter", "arguments": {}}
        <code>
        import numpy as np
        result = np.mean([1, 2, 3])
        print(result)
        </code>
        '''
        code = extract_python_code(content)
        assert 'import numpy as np' in code
        assert 'print(result)' in code

    def test_has_tool_calls_true(self):
        """Test has_tool_calls returns True when tool calls exist."""
        content = '<tool_call>{"name": "search"}</tool_call>'
        assert has_tool_calls(content) is True

    def test_has_tool_calls_false(self):
        """Test has_tool_calls returns False when no tool calls exist."""
        content = 'This is just regular text without any tool calls.'
        assert has_tool_calls(content) is False

    def test_has_tool_calls_incomplete(self):
        """Test has_tool_calls returns False for incomplete tags."""
        content = '<tool_call>{"name": "search"}'  # Missing closing tag
        assert has_tool_calls(content) is False

    def test_format_tool_responses_success(self):
        """Test formatting successful tool responses."""
        results = [
            {'success': True, 'result': 'Search result 1', 'tool_name': 'search'},
            {'success': True, 'result': 'Search result 2', 'tool_name': 'search'}
        ]
        formatted = format_tool_responses(results)
        assert '<tool_response name="search">' in formatted
        assert 'Search result 1' in formatted
        assert 'Search result 2' in formatted

    def test_format_tool_responses_error(self):
        """Test formatting error tool responses."""
        results = [
            {'success': False, 'error': 'Tool not found', 'tool_name': 'unknown'}
        ]
        formatted = format_tool_responses(results)
        assert '<tool_response name="unknown">' in formatted
        assert '[Error] Tool not found' in formatted

    def test_format_tool_responses_mixed(self):
        """Test formatting mixed success/error responses."""
        results = [
            {'success': True, 'result': 'Success', 'tool_name': 'search'},
            {'success': False, 'error': 'Failed', 'tool_name': 'visit'}
        ]
        formatted = format_tool_responses(results)
        assert 'Success' in formatted
        assert '[Error] Failed' in formatted

    def test_parse_invalid_json(self):
        """Test parsing invalid JSON tool calls."""
        content = '''
        <tool_call>
        {invalid json}
        </tool_call>
        '''
        tool_calls = parse_tool_calls(content)
        # Should return empty list without crashing
        assert len(tool_calls) == 0

    def test_tool_call_parser_class(self):
        """Test ToolCallParser class functionality."""
        parser = ToolCallParser()
        content = '''
        <tool_call>{"name": "search", "arguments": {}}</tool_call>
        <tool_call>{"name": "visit", "arguments": {}}</tool_call>
        '''
        tool_calls = parser.parse(content)
        assert len(tool_calls) == 2
        assert parser.last_parse_count == 2
        assert parser.is_multi_tool_call(content) is True

    def test_get_tool_names(self):
        """Test getting tool names from content."""
        parser = ToolCallParser()
        content = '''
        <tool_call>{"name": "search", "arguments": {}}</tool_call>
        <tool_call>{"name": "google_scholar", "arguments": {}}</tool_call>
        '''
        names = parser.get_tool_names(content)
        assert names == ['search', 'google_scholar']


# =============================================================================
# Parallel Executor Tests
# =============================================================================

class TestParallelExecutor:
    """Tests for the parallel_executor module."""

    def create_mock_tool(self, name: str, result: str, delay: float = 0, thread_safe: bool = True):
        """Create a mock tool for testing."""
        mock_tool = Mock()
        mock_tool.name = name
        mock_tool.thread_safe = thread_safe

        def call_func(params, **kwargs):
            if delay > 0:
                time.sleep(delay)
            return result

        mock_tool.call = call_func
        return mock_tool

    def test_single_tool_execution(self):
        """Test executing a single tool."""
        mock_tool = self.create_mock_tool('search', 'Search results')
        tool_map = {'search': mock_tool}
        executor = ToolExecutor(tool_map)

        tool_calls = [{'name': 'search', 'arguments': {'query': ['test']}}]
        results = executor.execute(tool_calls)

        assert len(results) == 1
        assert results[0]['success'] is True
        assert results[0]['result'] == 'Search results'
        assert results[0]['tool_name'] == 'search'

    def test_multiple_tool_execution(self):
        """Test executing multiple tools."""
        tool_map = {
            'search': self.create_mock_tool('search', 'Search results'),
            'visit': self.create_mock_tool('visit', 'Visit results')
        }
        executor = ToolExecutor(tool_map)

        tool_calls = [
            {'name': 'search', 'arguments': {'query': ['test']}},
            {'name': 'visit', 'arguments': {'url': ['http://test.com']}}
        ]
        results = executor.execute(tool_calls)

        assert len(results) == 2
        assert results[0]['success'] is True
        assert results[1]['success'] is True

    def test_parallel_execution_performance(self):
        """Test that parallel execution is faster than sequential."""
        delay = 0.1  # 100ms per tool
        tool_map = {
            'search': self.create_mock_tool('search', 'Result 1', delay),
            'visit': self.create_mock_tool('visit', 'Result 2', delay),
            'scholar': self.create_mock_tool('scholar', 'Result 3', delay)
        }
        executor = ToolExecutor(tool_map, max_workers=3)

        tool_calls = [
            {'name': 'search', 'arguments': {}},
            {'name': 'visit', 'arguments': {}},
            {'name': 'scholar', 'arguments': {}}
        ]

        start_time = time.time()
        results = executor.execute(tool_calls)
        execution_time = time.time() - start_time

        # Parallel execution should take ~0.1s, not ~0.3s
        # Allow some margin for overhead
        assert execution_time < 0.25, f"Execution took {execution_time}s, expected < 0.25s"
        assert all(r['success'] for r in results)

    def test_unknown_tool_error(self):
        """Test error handling for unknown tools."""
        tool_map = {'search': self.create_mock_tool('search', 'Results')}
        executor = ToolExecutor(tool_map)

        tool_calls = [{'name': 'unknown_tool', 'arguments': {}}]
        results = executor.execute(tool_calls)

        assert len(results) == 1
        assert results[0]['success'] is False
        assert "not found" in results[0]['error']

    def test_tool_execution_error(self):
        """Test error handling when tool execution fails."""
        mock_tool = Mock()
        mock_tool.name = 'failing_tool'
        mock_tool.thread_safe = True
        mock_tool.call = Mock(side_effect=Exception("Tool failed"))

        tool_map = {'failing_tool': mock_tool}
        executor = ToolExecutor(tool_map)

        tool_calls = [{'name': 'failing_tool', 'arguments': {}}]
        results = executor.execute(tool_calls)

        assert len(results) == 1
        assert results[0]['success'] is False
        assert "Tool failed" in results[0]['error']

    def test_thread_unsafe_sequential_execution(self):
        """Test that non-thread-safe tools execute sequentially."""
        call_times = []

        def record_call(params, **kwargs):
            call_times.append(time.time())
            time.sleep(0.05)
            return 'Result'

        unsafe_tool = Mock()
        unsafe_tool.name = 'unsafe'
        unsafe_tool.thread_safe = False
        unsafe_tool.call = record_call

        tool_map = {'unsafe': unsafe_tool}
        executor = ToolExecutor(tool_map)

        tool_calls = [
            {'name': 'unsafe', 'arguments': {}},
            {'name': 'unsafe', 'arguments': {}}
        ]
        results = executor.execute(tool_calls)

        assert len(results) == 2
        # Sequential execution means second call starts after first ends
        if len(call_times) == 2:
            time_diff = call_times[1] - call_times[0]
            assert time_diff >= 0.04, "Calls should be sequential"

    def test_mixed_thread_safety(self):
        """Test execution with both thread-safe and unsafe tools."""
        tool_map = {
            'safe1': self.create_mock_tool('safe1', 'Result 1', thread_safe=True),
            'safe2': self.create_mock_tool('safe2', 'Result 2', thread_safe=True),
            'unsafe': self.create_mock_tool('unsafe', 'Result 3', thread_safe=False)
        }
        executor = ToolExecutor(tool_map)

        tool_calls = [
            {'name': 'safe1', 'arguments': {}},
            {'name': 'unsafe', 'arguments': {}},
            {'name': 'safe2', 'arguments': {}}
        ]
        results = executor.execute(tool_calls)

        assert len(results) == 3
        assert all(r['success'] for r in results)
        # Results should be in original order
        assert results[0]['tool_name'] == 'safe1'
        assert results[1]['tool_name'] == 'unsafe'
        assert results[2]['tool_name'] == 'safe2'

    def test_result_ordering(self):
        """Test that results are returned in the same order as inputs."""
        tool_map = {
            'tool1': self.create_mock_tool('tool1', 'Result 1', delay=0.1),
            'tool2': self.create_mock_tool('tool2', 'Result 2', delay=0.01),
            'tool3': self.create_mock_tool('tool3', 'Result 3', delay=0.05)
        }
        executor = ToolExecutor(tool_map, max_workers=3)

        tool_calls = [
            {'name': 'tool1', 'arguments': {}},  # Slowest
            {'name': 'tool2', 'arguments': {}},  # Fastest
            {'name': 'tool3', 'arguments': {}}   # Medium
        ]
        results = executor.execute(tool_calls)

        # Despite different completion times, results should be in order
        assert results[0]['tool_name'] == 'tool1'
        assert results[1]['tool_name'] == 'tool2'
        assert results[2]['tool_name'] == 'tool3'

    def test_empty_tool_calls(self):
        """Test execution with empty tool calls list."""
        tool_map = {'search': self.create_mock_tool('search', 'Results')}
        executor = ToolExecutor(tool_map)

        results = executor.execute([])
        assert results == []

    def test_convenience_function(self):
        """Test the execute_tools_parallel convenience function."""
        tool_map = {
            'search': self.create_mock_tool('search', 'Search results')
        }
        tool_calls = [{'name': 'search', 'arguments': {}}]

        results = execute_tools_parallel(tool_calls, tool_map)

        assert len(results) == 1
        assert results[0]['success'] is True


# =============================================================================
# Integration Tests
# =============================================================================

class TestIntegration:
    """Integration tests for parallel tool execution."""

    def test_parse_and_execute_flow(self):
        """Test the full flow of parsing and executing tool calls."""
        # Sample LLM output with multiple tool calls
        content = '''
        <think>I need to search multiple sources</think>
        <tool_call>
        {"name": "search", "arguments": {"query": ["Python history"]}}
        </tool_call>
        <tool_call>
        {"name": "google_scholar", "arguments": {"query": ["Python programming"]}}
        </tool_call>
        '''

        # Parse tool calls
        tool_calls = parse_tool_calls(content)
        assert len(tool_calls) == 2

        # Create mock tools
        mock_search = Mock()
        mock_search.name = 'search'
        mock_search.thread_safe = True
        mock_search.call = Mock(return_value='Web search results')

        mock_scholar = Mock()
        mock_scholar.name = 'google_scholar'
        mock_scholar.thread_safe = True
        mock_scholar.call = Mock(return_value='Scholar results')

        tool_map = {
            'search': mock_search,
            'google_scholar': mock_scholar
        }

        # Execute tools
        executor = ToolExecutor(tool_map)
        results = executor.execute(tool_calls)

        # Format results
        formatted = format_tool_responses(results)

        assert len(results) == 2
        assert all(r['success'] for r in results)
        assert 'Web search results' in formatted or 'search' in formatted
        assert 'Scholar results' in formatted or 'google_scholar' in formatted

    def test_backwards_compatibility(self):
        """Test that single tool calls work the same as before."""
        content = '''
        <tool_call>
        {"name": "search", "arguments": {"query": ["single query"]}}
        </tool_call>
        '''

        tool_calls = parse_tool_calls(content)
        assert len(tool_calls) == 1

        mock_tool = Mock()
        mock_tool.name = 'search'
        mock_tool.thread_safe = True
        mock_tool.call = Mock(return_value='Single result')

        tool_map = {'search': mock_tool}
        executor = ToolExecutor(tool_map)
        results = executor.execute(tool_calls)

        assert len(results) == 1
        assert results[0]['success'] is True
        assert results[0]['result'] == 'Single result'


# =============================================================================
# Performance Benchmark Tests
# =============================================================================

class TestPerformanceBenchmarks:
    """Performance benchmark tests for parallel execution."""

    def test_speedup_measurement(self):
        """Measure actual speedup from parallel execution."""
        num_tools = 5
        delay_per_tool = 0.05  # 50ms per tool

        # Create mock tools
        tool_map = {}
        for i in range(num_tools):
            mock = Mock()
            mock.name = f'tool{i}'
            mock.thread_safe = True

            def make_call(d):
                def call_func(params, **kwargs):
                    time.sleep(d)
                    return f'Result {d}'
                return call_func

            mock.call = make_call(delay_per_tool)
            tool_map[f'tool{i}'] = mock

        tool_calls = [{'name': f'tool{i}', 'arguments': {}} for i in range(num_tools)]

        # Measure parallel execution time
        executor = ToolExecutor(tool_map, max_workers=num_tools)
        start = time.time()
        results = executor.execute(tool_calls)
        parallel_time = time.time() - start

        # Expected sequential time
        sequential_time = num_tools * delay_per_tool

        # Calculate speedup
        speedup = sequential_time / parallel_time

        print(f"\nParallel execution time: {parallel_time:.3f}s")
        print(f"Expected sequential time: {sequential_time:.3f}s")
        print(f"Speedup: {speedup:.2f}x")

        # We expect at least 2x speedup with 5 parallel tools
        # (accounting for some overhead)
        assert speedup > 2.0, f"Expected > 2x speedup, got {speedup:.2f}x"
        assert all(r['success'] for r in results)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
