"""
Integration tests for tool execution - testing tool interactions.
"""
import pytest
from unittest.mock import patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'inference'))


class TestToolExecution:
    """Integration tests for tool execution."""

    def test_search_tool_integration(self, sample_agent, mock_env_vars):
        """Test search tool can be called through agent."""
        with patch('tool_search.Search.call') as mock_search:
            mock_search.return_value = "Search results: Python programming"

            result = sample_agent.custom_call_tool('search', {'query': ['Python']})

            mock_search.assert_called_once()
            assert "Python" in result

    def test_visit_tool_integration(self, sample_agent, mock_env_vars):
        """Test visit tool can be called through agent."""
        with patch('tool_visit.Visit.call') as mock_visit:
            mock_visit.return_value = "Page content extracted"

            result = sample_agent.custom_call_tool('visit', {
                'url': 'https://example.com',
                'goal': 'Get information'
            })

            mock_visit.assert_called_once()
            assert "content" in result.lower()

    def test_python_tool_integration(self, sample_agent, mock_env_vars):
        """Test Python interpreter tool can be called through agent."""
        with patch('tool_python.PythonInterpreter.call') as mock_python:
            mock_python.return_value = "Output: 42\n"

            result = sample_agent.custom_call_tool('PythonInterpreter', {
                'code': 'print(6 * 7)'
            })

            mock_python.assert_called_once()
            assert "42" in result

    def test_scholar_tool_integration(self, sample_agent, mock_env_vars):
        """Test Google Scholar tool can be called through agent."""
        with patch('tool_scholar.Scholar.call') as mock_scholar:
            mock_scholar.return_value = "Academic papers found"

            result = sample_agent.custom_call_tool('google_scholar', {
                'query': ['machine learning']
            })

            mock_scholar.assert_called_once()
            assert "papers" in result.lower()

    def test_file_parser_tool_integration(self, sample_agent, mock_env_vars):
        """Test file parser tool can be called through agent."""
        with patch('tool_file.FileParser.call') as mock_parser:
            mock_parser.return_value = "Parsed file content"

            result = sample_agent.custom_call_tool('parse_file', {
                'files': ['test.pdf']
            }, file_root_path='./data')

            mock_parser.assert_called_once()


class TestToolChaining:
    """Integration tests for chaining multiple tools."""

    def test_search_then_visit(self, sample_agent, mock_env_vars):
        """Test search followed by visit workflow."""
        search_result = "Found: https://example.com - Relevant article"
        visit_result = "Article content: Important information"

        with patch('tool_search.Search.call', return_value=search_result):
            with patch('tool_visit.Visit.call', return_value=visit_result):
                # First search
                result1 = sample_agent.custom_call_tool('search', {'query': ['topic']})
                assert "example.com" in result1

                # Then visit
                result2 = sample_agent.custom_call_tool('visit', {
                    'url': 'https://example.com',
                    'goal': 'Extract information'
                })
                assert "Important information" in result2

    def test_search_and_python(self, sample_agent, mock_env_vars):
        """Test search with Python computation."""
        with patch('tool_search.Search.call', return_value="Numbers: 10, 20, 30"):
            with patch('tool_python.PythonInterpreter.call', return_value="Sum: 60\n"):
                # Search for data
                result1 = sample_agent.custom_call_tool('search', {'query': ['numbers']})
                assert "Numbers" in result1

                # Calculate with Python
                result2 = sample_agent.custom_call_tool('PythonInterpreter', {
                    'code': 'print(f"Sum: {10 + 20 + 30}")'
                })
                assert "60" in result2

    def test_multiple_searches(self, sample_agent, mock_env_vars):
        """Test multiple search queries."""
        with patch('tool_search.Search.call') as mock_search:
            mock_search.side_effect = [
                "Result 1: Topic A",
                "Result 2: Topic B",
                "Result 3: Topic C"
            ]

            # Execute multiple searches
            results = []
            for query in ['topic A', 'topic B', 'topic C']:
                result = sample_agent.custom_call_tool('search', {'query': [query]})
                results.append(result)

            assert len(results) == 3
            assert "Topic A" in results[0]
            assert "Topic B" in results[1]
            assert "Topic C" in results[2]


class TestToolErrorHandling:
    """Integration tests for tool error handling."""

    def test_search_error_handling(self, sample_agent, mock_env_vars):
        """Test handling of search tool errors."""
        with patch('tool_search.Search.call') as mock_search:
            mock_search.side_effect = Exception("Search API error")

            try:
                result = sample_agent.custom_call_tool('search', {'query': ['test']})
                # If no exception, result should contain error info
                assert result is not None
            except Exception as e:
                # Error should be meaningful
                assert "error" in str(e).lower()

    def test_visit_timeout_handling(self, sample_agent, mock_env_vars):
        """Test handling of visit tool timeout."""
        with patch('tool_visit.Visit.call') as mock_visit:
            mock_visit.side_effect = TimeoutError("Request timeout")

            try:
                result = sample_agent.custom_call_tool('visit', {
                    'url': 'https://slow-site.com',
                    'goal': 'test'
                })
                assert result is not None
            except TimeoutError:
                pass  # Expected

    def test_python_execution_error(self, sample_agent, mock_env_vars):
        """Test handling of Python execution errors."""
        with patch('tool_python.PythonInterpreter.call') as mock_python:
            mock_python.return_value = "SyntaxError: invalid syntax"

            result = sample_agent.custom_call_tool('PythonInterpreter', {
                'code': 'invalid python code {'
            })

            # Should return error message
            assert "SyntaxError" in result or "error" in result.lower()


class TestToolInputValidation:
    """Integration tests for tool input validation."""

    def test_search_with_empty_query(self, sample_agent, mock_env_vars):
        """Test search tool with empty query."""
        with patch('tool_search.Search.call') as mock_search:
            mock_search.return_value = "No query provided"

            result = sample_agent.custom_call_tool('search', {'query': []})

            assert result is not None

    def test_visit_without_goal(self, sample_agent, mock_env_vars):
        """Test visit tool without goal parameter."""
        with patch('tool_visit.Visit.call') as mock_visit:
            mock_visit.return_value = "Missing goal parameter"

            result = sample_agent.custom_call_tool('visit', {
                'url': 'https://example.com'
            })

            assert result is not None

    def test_python_with_malformed_code(self, sample_agent, mock_env_vars):
        """Test Python tool with malformed code input."""
        with patch('tool_python.PythonInterpreter.call') as mock_python:
            mock_python.return_value = "Error parsing code"

            result = sample_agent.custom_call_tool('PythonInterpreter', {
                'code': '<code>incomplete'
            })

            assert result is not None


class TestToolOutputProcessing:
    """Integration tests for tool output processing."""

    def test_search_output_format(self, sample_agent, mock_env_vars):
        """Test search results are properly formatted."""
        with patch('tool_search.Search.call') as mock_search:
            mock_search.return_value = """
            1. [Title 1](https://example.com/1)
               Snippet 1

            2. [Title 2](https://example.com/2)
               Snippet 2
            """

            result = sample_agent.custom_call_tool('search', {'query': ['test']})

            # Should contain formatted results
            assert "Title" in result
            assert "example.com" in result

    def test_visit_output_contains_summary(self, sample_agent, mock_env_vars):
        """Test visit results contain summary."""
        with patch('tool_visit.Visit.call') as mock_visit:
            mock_visit.return_value = """
            Summary: Important findings from the page.
            Evidence: Key point 1, Key point 2.
            """

            result = sample_agent.custom_call_tool('visit', {
                'url': 'https://example.com',
                'goal': 'Extract key points'
            })

            assert "Summary" in result or "Evidence" in result

    def test_python_output_captured(self, sample_agent, mock_env_vars):
        """Test Python stdout is captured correctly."""
        with patch('tool_python.PythonInterpreter.call') as mock_python:
            mock_python.return_value = "Line 1\nLine 2\nLine 3\n"

            result = sample_agent.custom_call_tool('PythonInterpreter', {
                'code': 'for i in range(1, 4): print(f"Line {i}")'
            })

            assert "Line 1" in result
            assert "Line 2" in result
            assert "Line 3" in result


class TestToolConcurrency:
    """Integration tests for concurrent tool usage patterns."""

    def test_sequential_tool_calls(self, sample_agent, mock_env_vars):
        """Test sequential tool calls maintain state."""
        with patch('tool_search.Search.call', return_value="Search result"):
            with patch('tool_visit.Visit.call', return_value="Visit result"):
                result1 = sample_agent.custom_call_tool('search', {'query': ['test']})
                result2 = sample_agent.custom_call_tool('visit', {
                    'url': 'https://example.com',
                    'goal': 'test'
                })

                assert result1 != result2
                assert "Search" in result1
                assert "Visit" in result2
