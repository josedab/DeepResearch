"""
Integration tests for agent workflow - testing end-to-end scenarios.
"""
import pytest
from unittest.mock import patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'inference'))


class TestAgentWorkflow:
    """Integration tests for complete agent workflows."""

    def test_simple_question_flow(self, sample_agent, mock_openai_client):
        """Test complete workflow for a simple question."""
        # Mock LLM to return search, then answer
        responses = [
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>searching</think><tool_call>{"name": "search", "arguments": {"query": ["test"]}}</tool_call>'
            ))]),
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>found it</think><answer>42</answer>'
            ))])
        ]
        mock_openai_client.chat.completions.create.side_effect = responses

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_search.Search.call', return_value="Search results: 42"):
                with patch.object(sample_agent, 'count_tokens', return_value=1000):
                    data = {
                        'item': {'question': 'What is the answer?', 'answer': '42'},
                        'planning_port': 6001
                    }

                    result = sample_agent._run(data, 'test_model')

                    assert result['termination'] == 'answer'
                    assert '42' in result['prediction']

    def test_multi_step_workflow(self, sample_agent, mock_openai_client):
        """Test workflow with multiple tool calls before answer."""
        # Simulate: search -> visit -> answer
        responses = [
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>searching first</think><tool_call>{"name": "search", "arguments": {"query": ["topic"]}}</tool_call>'
            ))]),
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>visiting url</think><tool_call>{"name": "visit", "arguments": {"url": "https://example.com", "goal": "get details"}}</tool_call>'
            ))]),
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>now I know</think><answer>The detailed answer</answer>'
            ))])
        ]
        mock_openai_client.chat.completions.create.side_effect = responses

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_search.Search.call', return_value="Search results"):
                with patch('tool_visit.Visit.call', return_value="Page content"):
                    with patch.object(sample_agent, 'count_tokens', return_value=1000):
                        data = {
                            'item': {'question': 'Explain the topic', 'answer': 'explanation'},
                            'planning_port': 6001
                        }

                        result = sample_agent._run(data, 'test_model')

                        assert result['termination'] == 'answer'
                        assert 'detailed answer' in result['prediction'].lower()

    def test_python_code_execution_workflow(self, sample_agent, mock_openai_client):
        """Test workflow with Python code execution."""
        responses = [
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>calculating</think><tool_call>{"name": "PythonInterpreter", "arguments": {"code": "<code>print(100 + 200)</code>"}}</tool_call>'
            ))]),
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>got result</think><answer>300</answer>'
            ))])
        ]
        mock_openai_client.chat.completions.create.side_effect = responses

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_python.PythonInterpreter.call', return_value="300\n"):
                with patch.object(sample_agent, 'count_tokens', return_value=1000):
                    data = {
                        'item': {'question': 'What is 100 + 200?', 'answer': '300'},
                        'planning_port': 6001
                    }

                    result = sample_agent._run(data, 'test_model')

                    assert result['termination'] == 'answer'
                    assert '300' in result['prediction']

    def test_max_calls_exceeded(self, sample_agent, mock_openai_client):
        """Test behavior when max LLM calls exceeded."""
        # Mock LLM to always return tool calls (never answer)
        mock_openai_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(message=MagicMock(
                content='<think>searching</think><tool_call>{"name": "search", "arguments": {"query": ["test"]}}</tool_call>'
            ))]
        )

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_search.Search.call', return_value="Results"):
                with patch.object(sample_agent, 'count_tokens', return_value=1000):
                    data = {
                        'item': {'question': 'test', 'answer': 'expected'},
                        'planning_port': 6001
                    }

                    # Set low max calls for test
                    with patch.dict(os.environ, {'MAX_LLM_CALL_PER_RUN': '3'}):
                        result = sample_agent._run(data, 'test_model')

                        # Should terminate due to exceeding calls
                        assert 'exceed' in result['termination'].lower() or result['prediction'] != ''

    def test_direct_answer_workflow(self, sample_agent, mock_openai_client):
        """Test workflow where agent provides direct answer without tools."""
        mock_openai_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(message=MagicMock(
                content='<think>I know this</think><answer>Paris is the capital of France</answer>'
            ))]
        )

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch.object(sample_agent, 'count_tokens', return_value=1000):
                data = {
                    'item': {'question': 'What is the capital of France?', 'answer': 'Paris'},
                    'planning_port': 6001
                }

                result = sample_agent._run(data, 'test_model')

                assert result['termination'] == 'answer'
                assert 'Paris' in result['prediction']

    def test_scholar_search_workflow(self, sample_agent, mock_openai_client):
        """Test workflow using Google Scholar tool."""
        responses = [
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>need academic sources</think><tool_call>{"name": "google_scholar", "arguments": {"query": ["machine learning survey"]}}</tool_call>'
            ))]),
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>found papers</think><answer>Based on the survey papers...</answer>'
            ))])
        ]
        mock_openai_client.chat.completions.create.side_effect = responses

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_scholar.Scholar.call', return_value="Academic results"):
                with patch.object(sample_agent, 'count_tokens', return_value=1000):
                    data = {
                        'item': {'question': 'Review ML literature', 'answer': 'survey'},
                        'planning_port': 6001
                    }

                    result = sample_agent._run(data, 'test_model')

                    assert result['termination'] == 'answer'


class TestAgentErrorHandling:
    """Integration tests for error handling in workflows."""

    def test_tool_error_recovery(self, sample_agent, mock_openai_client):
        """Test agent recovers from tool errors."""
        responses = [
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>searching</think><tool_call>{"name": "search", "arguments": {"query": ["test"]}}</tool_call>'
            ))]),
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>search failed, trying different approach</think><answer>Alternative answer</answer>'
            ))])
        ]
        mock_openai_client.chat.completions.create.side_effect = responses

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_search.Search.call', return_value="Error: Search failed"):
                with patch.object(sample_agent, 'count_tokens', return_value=1000):
                    data = {
                        'item': {'question': 'test', 'answer': 'expected'},
                        'planning_port': 6001
                    }

                    result = sample_agent._run(data, 'test_model')

                    # Agent should still produce a result
                    assert result['termination'] == 'answer'

    def test_malformed_tool_response(self, sample_agent, mock_openai_client):
        """Test handling of malformed tool call responses."""
        responses = [
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>test</think><tool_call>invalid json here</tool_call>'
            ))]),
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>retry</think><answer>Fallback answer</answer>'
            ))])
        ]
        mock_openai_client.chat.completions.create.side_effect = responses

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch.object(sample_agent, 'count_tokens', return_value=1000):
                data = {
                    'item': {'question': 'test', 'answer': 'expected'},
                    'planning_port': 6001
                }

                result = sample_agent._run(data, 'test_model')

                # Should handle error and continue
                assert result is not None


class TestAgentMessageHistory:
    """Integration tests for message history management."""

    def test_message_history_accumulates(self, sample_agent, mock_openai_client):
        """Test that message history grows with each interaction."""
        responses = [
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>step 1</think><tool_call>{"name": "search", "arguments": {"query": ["query1"]}}</tool_call>'
            ))]),
            MagicMock(choices=[MagicMock(message=MagicMock(
                content='<think>step 2</think><answer>Final</answer>'
            ))])
        ]
        mock_openai_client.chat.completions.create.side_effect = responses

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_search.Search.call', return_value="Results"):
                with patch.object(sample_agent, 'count_tokens', return_value=1000):
                    data = {
                        'item': {'question': 'test', 'answer': 'expected'},
                        'planning_port': 6001
                    }

                    result = sample_agent._run(data, 'test_model')

                    # Messages should include history
                    assert len(result['messages']) > 2

    def test_system_prompt_included(self, sample_agent, mock_openai_client):
        """Test that system prompt is included in messages."""
        mock_openai_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(message=MagicMock(
                content='<think>test</think><answer>Answer</answer>'
            ))]
        )

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch.object(sample_agent, 'count_tokens', return_value=1000):
                data = {
                    'item': {'question': 'test', 'answer': 'expected'},
                    'planning_port': 6001
                }

                result = sample_agent._run(data, 'test_model')

                # First message should be system prompt
                messages = result['messages']
                assert len(messages) > 0
                assert messages[0]['role'] == 'system'


class TestAgentResourceLimits:
    """Integration tests for resource limit handling."""

    @pytest.mark.slow
    def test_token_limit_handling(self, sample_agent, mock_openai_client):
        """Test behavior when approaching token limits."""
        mock_openai_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(message=MagicMock(
                content='<think>test</think><tool_call>{"name": "search", "arguments": {"query": ["test"]}}</tool_call>'
            ))]
        )

        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('tool_search.Search.call', return_value="Results"):
                # Simulate high token count
                with patch.object(sample_agent, 'count_tokens', return_value=100000):
                    data = {
                        'item': {'question': 'test', 'answer': 'expected'},
                        'planning_port': 6001
                    }

                    result = sample_agent._run(data, 'test_model')

                    # Should handle token limit
                    assert result is not None
                    assert 'termination' in result
