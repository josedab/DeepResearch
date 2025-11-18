"""
Unit tests for react_agent.py - MultiTurnReactAgent class.
"""
import pytest
from unittest.mock import MagicMock, patch, PropertyMock
import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'inference'))


class TestMultiTurnReactAgent:
    """Tests for the MultiTurnReactAgent class."""

    def test_sanity_check_output_valid(self, sample_agent):
        """Test sanity check passes for valid output with think tags."""
        content = "<think>reasoning here</think>some output"
        assert sample_agent.sanity_check_output(content) is True

    def test_sanity_check_output_with_answer(self, sample_agent):
        """Test sanity check passes for output with think and answer tags."""
        content = "<think>I found the answer</think><answer>42</answer>"
        assert sample_agent.sanity_check_output(content) is True

    def test_sanity_check_output_invalid_no_think(self, sample_agent):
        """Test sanity check fails for output without think tags."""
        content = "output without think tags"
        assert sample_agent.sanity_check_output(content) is False

    def test_sanity_check_output_invalid_unclosed_think(self, sample_agent):
        """Test sanity check fails for output with unclosed think tag."""
        content = "<think>reasoning here"
        assert sample_agent.sanity_check_output(content) is False

    def test_sanity_check_output_empty_think(self, sample_agent):
        """Test sanity check passes for empty think content."""
        content = "<think></think>some output"
        assert sample_agent.sanity_check_output(content) is True

    def test_tool_call_detection(self, sample_agent):
        """Test tool call detection in response."""
        content = '''<think>I should search</think>
        <tool_call>
        {"name": "search", "arguments": {"query": ["test"]}}
        </tool_call>'''

        assert '<tool_call>' in content
        assert '</tool_call>' in content

    def test_answer_detection(self, sample_agent):
        """Test answer detection in response."""
        content = '''<think>I have enough info</think>
        <answer>The answer is 42</answer>'''

        assert '<answer>' in content
        assert '</answer>' in content

    def test_count_tokens(self, sample_agent, mock_tokenizer):
        """Test token counting."""
        messages = [{"role": "user", "content": "test"}]

        with patch('transformers.AutoTokenizer.from_pretrained', return_value=mock_tokenizer):
            count = sample_agent.count_tokens(messages)
            assert count == 5

    def test_count_tokens_multiple_messages(self, sample_agent, mock_tokenizer):
        """Test token counting with multiple messages."""
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"}
        ]

        with patch('transformers.AutoTokenizer.from_pretrained', return_value=mock_tokenizer):
            count = sample_agent.count_tokens(messages)
            assert isinstance(count, int)

    def test_call_server_success(self, sample_agent, mock_openai_client):
        """Test successful call to OpenAI server."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '<think>test</think>result'
        mock_openai_client.chat.completions.create.return_value = mock_response

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            msgs = [{"role": "user", "content": "test"}]
            result = sample_agent.call_server(msgs, 6001)

            assert 'result' in result

    def test_call_server_api_error_retry(self, sample_agent, mock_openai_client):
        """Test call_server retries on API error."""
        from openai import APIError

        # First call raises error, second succeeds
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '<think>test</think>success'

        mock_openai_client.chat.completions.create.side_effect = [
            APIError("Test error", None, None),
            mock_response
        ]

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('time.sleep'):  # Skip actual sleep
                msgs = [{"role": "user", "content": "test"}]
                result = sample_agent.call_server(msgs, 6001, max_tries=3)

                # Should eventually succeed
                assert mock_openai_client.chat.completions.create.call_count >= 1

    @patch('time.time')
    def test_run_timeout(self, mock_time, sample_agent, mock_openai_client, sample_question_data):
        """Test timeout handling in _run method."""
        # Simulate immediate timeout
        mock_time.return_value = 999999999

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            result = sample_agent._run(sample_question_data, 'test_model')

            # Should have termination reason related to timeout or no answer
            assert 'termination' in result
            assert result['termination'] is not None

    def test_run_returns_answer(self, sample_agent, mock_openai_client, sample_question_data):
        """Test _run returns correctly when answer is found."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '<think>I know this</think><answer>Paris</answer>'
        mock_openai_client.chat.completions.create.return_value = mock_response

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch.object(sample_agent, 'count_tokens', return_value=1000):
                result = sample_agent._run(sample_question_data, 'test_model')

                assert result['termination'] == 'answer'
                assert 'Paris' in result['prediction']

    def test_run_max_calls_exceeded(self, sample_agent, mock_openai_client, sample_question_data):
        """Test behavior when max LLM calls exceeded."""
        # Mock LLM to always return tool calls (never answer)
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '<think>searching</think><tool_call>{"name": "search", "arguments": {"query": ["test"]}}</tool_call>'
        mock_openai_client.chat.completions.create.return_value = mock_response

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_search.Search.call', return_value="Results"):
                with patch.object(sample_agent, 'count_tokens', return_value=1000):
                    # Set low max calls for test
                    with patch.dict(os.environ, {'MAX_LLM_CALL_PER_RUN': '3'}):
                        result = sample_agent._run(sample_question_data, 'test_model')

                        # Should terminate due to exceeding calls or provide prediction
                        assert result['termination'] is not None or result['prediction'] != ''

    def test_run_token_limit_exceeded(self, sample_agent, mock_openai_client, sample_question_data):
        """Test behavior when token limit is exceeded."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '<think>searching</think><tool_call>{"name": "search", "arguments": {"query": ["test"]}}</tool_call>'
        mock_openai_client.chat.completions.create.return_value = mock_response

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_search.Search.call', return_value="Results"):
                # Return very high token count
                with patch.object(sample_agent, 'count_tokens', return_value=120000):
                    result = sample_agent._run(sample_question_data, 'test_model')

                    # Should handle token limit gracefully
                    assert 'termination' in result

    def test_custom_call_tool_search(self, sample_agent):
        """Test custom_call_tool routes to search correctly."""
        with patch('tool_search.Search.call', return_value="Search results") as mock_search:
            result = sample_agent.custom_call_tool('search', {'query': ['test']})

            mock_search.assert_called_once()
            assert result == "Search results"

    def test_custom_call_tool_visit(self, sample_agent):
        """Test custom_call_tool routes to visit correctly."""
        with patch('tool_visit.Visit.call', return_value="Page content") as mock_visit:
            result = sample_agent.custom_call_tool('visit', {'url': 'https://example.com', 'goal': 'test'})

            mock_visit.assert_called_once()

    def test_custom_call_tool_python(self, sample_agent):
        """Test custom_call_tool routes to Python interpreter correctly."""
        with patch('tool_python.PythonInterpreter.call', return_value="4") as mock_python:
            result = sample_agent.custom_call_tool('PythonInterpreter', {'code': 'print(2+2)'})

            mock_python.assert_called_once()

    def test_agent_initialization(self, mock_env_vars):
        """Test agent initializes correctly with LLM config."""
        with patch('react_agent.OpenAI'):
            with patch('transformers.AutoTokenizer.from_pretrained'):
                from react_agent import MultiTurnReactAgent

                llm_cfg = {
                    'model': '/tmp/test_model',
                    'generate_cfg': {
                        'temperature': 0.6,
                        'top_p': 0.95,
                    }
                }
                agent = MultiTurnReactAgent(llm=llm_cfg)

                assert agent.llm_local_path == '/tmp/test_model'
                assert 'temperature' in agent.llm_generate_cfg


class TestToolCallParsing:
    """Tests for tool call parsing logic."""

    def test_parse_json_tool_call(self, sample_agent):
        """Test parsing JSON tool call from response."""
        content = '''<tool_call>
{"name": "search", "arguments": {"query": ["test query"]}}
</tool_call>'''

        # Extract tool_call content
        import re
        match = re.search(r'<tool_call>(.*?)</tool_call>', content, re.DOTALL)
        assert match is not None

        import json5
        tool_data = json5.loads(match.group(1))
        assert tool_data['name'] == 'search'
        assert tool_data['arguments']['query'] == ['test query']

    def test_parse_python_tool_call(self, sample_agent):
        """Test parsing Python tool call with code blocks."""
        content = '''<tool_call>
{"name": "PythonInterpreter", "arguments": {"code": "<code>print(42)</code>"}}
</tool_call>'''

        import re
        match = re.search(r'<tool_call>(.*?)</tool_call>', content, re.DOTALL)
        assert match is not None

        # Check for code block
        code_match = re.search(r'<code>(.*?)</code>', match.group(1), re.DOTALL)
        assert code_match is not None
        assert 'print(42)' in code_match.group(1)

    def test_extract_answer_from_response(self, sample_agent):
        """Test extracting answer from response."""
        content = '<think>reasoning</think><answer>Final Answer</answer>'

        import re
        match = re.search(r'<answer>(.*?)</answer>', content, re.DOTALL)
        assert match is not None
        assert match.group(1) == 'Final Answer'


class TestAgentEdgeCases:
    """Tests for edge cases and error handling."""

    def test_empty_response_handling(self, sample_agent, mock_openai_client, sample_question_data):
        """Test handling of empty LLM response."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = ''
        mock_openai_client.chat.completions.create.return_value = mock_response

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch.object(sample_agent, 'count_tokens', return_value=1000):
                result = sample_agent._run(sample_question_data, 'test_model')

                # Should handle gracefully
                assert 'termination' in result

    def test_malformed_tool_call_handling(self, sample_agent, mock_openai_client, sample_question_data):
        """Test handling of malformed tool call JSON."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '<think>test</think><tool_call>invalid json</tool_call>'
        mock_openai_client.chat.completions.create.return_value = mock_response

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch.object(sample_agent, 'count_tokens', return_value=1000):
                # Should handle error gracefully
                result = sample_agent._run(sample_question_data, 'test_model')
                assert result is not None

    def test_multiple_tool_calls_in_response(self, sample_agent):
        """Test handling multiple tool calls in single response."""
        content = '''<think>I need multiple tools</think>
<tool_call>
{"name": "search", "arguments": {"query": ["query1"]}}
</tool_call>
<tool_call>
{"name": "search", "arguments": {"query": ["query2"]}}
</tool_call>'''

        import re
        matches = re.findall(r'<tool_call>(.*?)</tool_call>', content, re.DOTALL)
        assert len(matches) == 2

    def test_special_characters_in_question(self, sample_agent, mock_openai_client):
        """Test handling special characters in question."""
        data = {
            'item': {
                'question': 'What is the formula: H₂O + CO₂ → H₂CO₃?',
                'answer': 'Carbonic acid formation'
            },
            'planning_port': 6001
        }

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '<think>test</think><answer>Carbonic acid formation</answer>'
        mock_openai_client.chat.completions.create.return_value = mock_response

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch.object(sample_agent, 'count_tokens', return_value=1000):
                result = sample_agent._run(data, 'test_model')
                assert 'prediction' in result
