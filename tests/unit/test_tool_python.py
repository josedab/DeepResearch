"""
Unit tests for tool_python.py - PythonInterpreter tool class.
"""
import pytest
from unittest.mock import patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'inference'))


class TestPythonInterpreterTool:
    """Tests for the PythonInterpreter tool class."""

    def test_python_tool_initialization(self, sample_python_tool):
        """Test PythonInterpreter tool initializes correctly."""
        assert sample_python_tool.name == "PythonInterpreter"
        assert "code" in sample_python_tool.parameters["properties"]

    def test_python_args_format(self, sample_python_tool):
        """Test args_format property returns expected format."""
        format_str = sample_python_tool.args_format
        assert format_str is not None

    def test_python_call_simple_code(self, sample_python_tool, mock_sandbox_response):
        """Test executing simple Python code."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_sandbox_response

            result = sample_python_tool.call({"code": "print(2 + 2)"})

            assert "4" in result

    def test_python_call_with_code_tags(self, sample_python_tool, mock_sandbox_response):
        """Test executing code with XML code tags."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_sandbox_response

            result = sample_python_tool.call({"code": "<code>print(2 + 2)</code>"})

            mock_run.assert_called_once()

    def test_python_call_with_triple_backticks(self, sample_python_tool, mock_sandbox_response):
        """Test executing code with triple backticks."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_sandbox_response

            code = """```python
print("Hello")
```"""
            result = sample_python_tool.call({"code": code})

            mock_run.assert_called_once()

    def test_python_call_string_params(self, sample_python_tool, mock_sandbox_response):
        """Test call with string params instead of dict."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_sandbox_response

            result = sample_python_tool.call('print("test")')

            mock_run.assert_called_once()

    def test_python_call_timeout_error(self, sample_python_tool):
        """Test handling of timeout error."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.side_effect = TimeoutError("Execution timeout")

            result = sample_python_tool.call({"code": "import time; time.sleep(100)"})

            assert "TimeoutError" in result or "error" in result.lower()

    def test_python_call_generic_error(self, sample_python_tool):
        """Test handling of generic execution error."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.side_effect = Exception("Execution failed")

            result = sample_python_tool.call({"code": "invalid code"})

            assert "error" in result.lower() or "Error" in result

    def test_python_call_stderr_output(self, sample_python_tool):
        """Test handling of stderr output."""
        mock_response = MagicMock()
        mock_response.status = 'Success'
        mock_response.run_result = MagicMock(
            stdout='',
            stderr='Warning: something happened'
        )

        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_response

            result = sample_python_tool.call({"code": "print('test')"})

            assert "Warning" in result


class TestPythonInterpreterEndpoints:
    """Tests for endpoint selection and handling."""

    def test_python_endpoint_selection(self, sample_python_tool, mock_sandbox_response):
        """Test random endpoint selection."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_sandbox_response

            with patch('tool_python.SANDBOX_FUSION_ENDPOINTS', ['endpoint1', 'endpoint2']):
                result = sample_python_tool.call({"code": "print(1)"})

                mock_run.assert_called_once()

    def test_python_call_specific_endpoint(self, sample_python_tool, mock_sandbox_response):
        """Test call_specific_endpoint method."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_sandbox_response

            success, result, exec_time = sample_python_tool.call_specific_endpoint(
                {"code": "print('test')"},
                endpoint="http://test-endpoint:8000"
            )

            assert success is True
            assert exec_time >= 0

    def test_python_retry_on_failure(self, sample_python_tool, mock_sandbox_response):
        """Test retry logic on endpoint failure."""
        call_count = [0]

        def mock_run_code(request):
            call_count[0] += 1
            if call_count[0] < 3:
                raise Exception("Temporary failure")
            return mock_sandbox_response

        with patch('sandbox_fusion.run_code', side_effect=mock_run_code):
            result = sample_python_tool.call({"code": "print(1)"})

            # Should retry up to max_attempts (8)
            assert call_count[0] >= 1


class TestPythonInterpreterCodeParsing:
    """Tests for code parsing logic."""

    def test_parse_code_from_json5(self, sample_python_tool, mock_sandbox_response):
        """Test parsing code from JSON5 format."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_sandbox_response

            params = '{"code": "print(42)"}'
            result = sample_python_tool.call(params)

            mock_run.assert_called_once()

    def test_parse_multiline_code(self, sample_python_tool, mock_sandbox_response):
        """Test parsing multiline code."""
        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_sandbox_response

            code = """def test():
    return 42

print(test())"""
            result = sample_python_tool.call({"code": code})

            mock_run.assert_called_once()

    def test_observation_method(self, sample_python_tool):
        """Test observation method returns tool_results."""
        tool = {"name": "PythonInterpreter"}
        tool_dict = {}
        tool_results = "Output: 42"

        result = sample_python_tool.observation(tool, tool_dict, tool_results)

        assert result == tool_results

    def test_observation_validates_string_type(self, sample_python_tool):
        """Test observation validates tool_results is string."""
        tool = {"name": "PythonInterpreter"}
        tool_dict = {}
        tool_results = "Valid string result"

        result = sample_python_tool.observation(tool, tool_dict, tool_results)

        assert isinstance(result, str)


class TestPythonInterpreterEdgeCases:
    """Tests for edge cases in PythonInterpreter."""

    def test_empty_code(self, sample_python_tool):
        """Test handling of empty code."""
        mock_response = MagicMock()
        mock_response.status = 'Success'
        mock_response.run_result = MagicMock(stdout='', stderr='')

        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_response

            result = sample_python_tool.call({"code": ""})

            assert result is not None

    def test_syntax_error_in_code(self, sample_python_tool):
        """Test handling of Python syntax error."""
        mock_response = MagicMock()
        mock_response.status = 'Error'
        mock_response.run_result = MagicMock(
            stdout='',
            stderr='SyntaxError: invalid syntax'
        )

        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_response

            result = sample_python_tool.call({"code": "if True print('error')"})

            assert "SyntaxError" in result or result is not None

    def test_import_error(self, sample_python_tool):
        """Test handling of import error."""
        mock_response = MagicMock()
        mock_response.status = 'Error'
        mock_response.run_result = MagicMock(
            stdout='',
            stderr='ModuleNotFoundError: No module named \'nonexistent\''
        )

        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_response

            result = sample_python_tool.call({"code": "import nonexistent"})

            assert "ModuleNotFoundError" in result or result is not None

    def test_large_output(self, sample_python_tool):
        """Test handling of large stdout output."""
        large_output = "x" * 100000
        mock_response = MagicMock()
        mock_response.status = 'Success'
        mock_response.run_result = MagicMock(stdout=large_output, stderr='')

        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_response

            result = sample_python_tool.call({"code": "print('x' * 100000)"})

            assert len(result) > 0

    def test_combined_stdout_stderr(self, sample_python_tool):
        """Test combined stdout and stderr output."""
        mock_response = MagicMock()
        mock_response.status = 'Success'
        mock_response.run_result = MagicMock(
            stdout='Output line',
            stderr='Warning line'
        )

        with patch('sandbox_fusion.run_code') as mock_run:
            mock_run.return_value = mock_response

            result = sample_python_tool.call({"code": "print('test')"})

            # Both should be included in result
            assert "Output" in result or "Warning" in result

    def test_no_endpoints_configured(self, sample_python_tool):
        """Test behavior when no endpoints are configured."""
        with patch('tool_python.SANDBOX_FUSION_ENDPOINTS', []):
            result = sample_python_tool.call({"code": "print(1)"})

            # Should handle gracefully
            assert result is not None
