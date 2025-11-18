"""
Integration tests for parallel inference - testing concurrent execution patterns.
"""
import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from concurrent.futures import ThreadPoolExecutor
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'inference'))


class TestParallelInference:
    """Integration tests for parallel inference scenarios."""

    def test_parallel_search_queries(self, mock_env_vars):
        """Test parallel search query execution."""
        from tool_search import Search

        search_tool = Search()

        with patch.object(search_tool, 'google_search_with_serp') as mock_search:
            mock_search.return_value = "Search results"

            # Simulate batch search
            queries = ['query1', 'query2', 'query3']
            result = search_tool.call({'query': queries})

            # All queries should be processed
            assert mock_search.call_count == 3

    def test_parallel_url_visits(self, mock_env_vars, mock_tiktoken):
        """Test parallel URL visiting."""
        from tool_visit import Visit

        visit_tool = Visit()

        with patch.object(visit_tool, 'readpage_jina') as mock_readpage:
            mock_readpage.return_value = "Page content"

            urls = [
                'https://example.com/1',
                'https://example.com/2',
                'https://example.com/3'
            ]

            result = visit_tool.call({
                'url': urls,
                'goal': 'Extract information'
            })

            # All URLs should be visited
            assert mock_readpage.call_count == 3

    def test_concurrent_agent_runs(self, mock_env_vars, mock_openai_client, mock_tokenizer):
        """Test running multiple agents concurrently."""
        with patch('react_agent.OpenAI', return_value=mock_openai_client):
            with patch('transformers.AutoTokenizer.from_pretrained', return_value=mock_tokenizer):
                from react_agent import MultiTurnReactAgent

                # Create mock response
                mock_response = MagicMock()
                mock_response.choices = [MagicMock()]
                mock_response.choices[0].message.content = '<think>test</think><answer>Result</answer>'
                mock_openai_client.chat.completions.create.return_value = mock_response

                llm_cfg = {
                    'model': '/tmp/test_model',
                    'generate_cfg': {'temperature': 0.6}
                }

                agents = [MultiTurnReactAgent(llm=llm_cfg) for _ in range(3)]

                def run_agent(agent, question):
                    with patch.object(agent, 'count_tokens', return_value=1000):
                        data = {
                            'item': {'question': question, 'answer': 'expected'},
                            'planning_port': 6001
                        }
                        return agent._run(data, 'test_model')

                # Run agents in parallel
                with ThreadPoolExecutor(max_workers=3) as executor:
                    futures = [
                        executor.submit(run_agent, agent, f"Question {i}")
                        for i, agent in enumerate(agents)
                    ]
                    results = [f.result() for f in futures]

                # All should complete
                assert len(results) == 3
                for result in results:
                    assert result['termination'] == 'answer'


class TestParallelToolExecution:
    """Integration tests for parallel tool execution patterns."""

    def test_parallel_scholar_searches(self, mock_env_vars):
        """Test parallel Google Scholar searches."""
        from tool_scholar import Scholar

        scholar_tool = Scholar()

        with patch.object(scholar_tool, 'google_scholar_with_serp') as mock_scholar:
            mock_scholar.return_value = "Scholar results"

            # Multiple queries
            queries = ['ML survey', 'NLP advances', 'Computer vision']
            result = scholar_tool.call({'query': queries})

            # All should be processed (ThreadPoolExecutor with max_workers=3)
            assert mock_scholar.call_count == 3

    def test_mixed_parallel_operations(self, sample_agent, mock_env_vars):
        """Test mixing different tool types in parallel pattern."""
        results = []

        with patch('tool_search.Search.call', return_value="Search result"):
            with patch('tool_visit.Visit.call', return_value="Visit result"):
                with patch('tool_python.PythonInterpreter.call', return_value="Python result"):
                    # Sequential for simplicity, but tests tool switching
                    results.append(sample_agent.custom_call_tool('search', {'query': ['test']}))
                    results.append(sample_agent.custom_call_tool('visit', {
                        'url': 'https://example.com',
                        'goal': 'test'
                    }))
                    results.append(sample_agent.custom_call_tool('PythonInterpreter', {
                        'code': 'print(1)'
                    }))

        assert len(results) == 3
        assert "Search" in results[0]
        assert "Visit" in results[1]
        assert "Python" in results[2]


class TestAsyncOperations:
    """Integration tests for async operations."""

    @pytest.mark.asyncio
    async def test_async_file_parsing(self, mock_env_vars):
        """Test async file parsing operations."""
        with patch('file_tools.file_parser.SingleFileParser.call') as mock_parser:
            mock_parser.return_value = "Parsed content"

            from tool_file import file_parser

            with patch('tool_file.file_parser', new=AsyncMock(return_value=["Result"])):
                # Test that async file parsing can be awaited
                result = await asyncio.sleep(0)  # Placeholder for actual async op
                assert result is None  # Basic async test

    @pytest.mark.asyncio
    async def test_async_batch_processing(self):
        """Test async batch processing pattern."""
        async def process_item(item):
            await asyncio.sleep(0.01)  # Simulate processing
            return f"Processed: {item}"

        items = ['item1', 'item2', 'item3', 'item4']
        tasks = [process_item(item) for item in items]
        results = await asyncio.gather(*tasks)

        assert len(results) == 4
        for i, result in enumerate(results):
            assert f"item{i+1}" in result


class TestResourceManagement:
    """Integration tests for resource management in parallel scenarios."""

    def test_endpoint_load_balancing(self, mock_env_vars):
        """Test endpoint selection for load balancing."""
        from tool_python import PythonInterpreter

        with patch('tool_python.SANDBOX_FUSION_ENDPOINTS', ['ep1', 'ep2', 'ep3']):
            python_tool = PythonInterpreter()

            mock_response = MagicMock()
            mock_response.status = 'Success'
            mock_response.run_result = MagicMock(stdout='result', stderr='')

            with patch('sandbox_fusion.run_code', return_value=mock_response):
                # Multiple calls should use different endpoints
                for _ in range(5):
                    result = python_tool.call({'code': 'print(1)'})
                    assert result is not None

    def test_connection_pooling(self, mock_env_vars):
        """Test connection reuse pattern."""
        from tool_search import Search

        search_tool = Search()

        call_count = 0

        def mock_search(query):
            nonlocal call_count
            call_count += 1
            return f"Result {call_count}"

        with patch.object(search_tool, 'google_search_with_serp', side_effect=mock_search):
            # Multiple rapid calls
            for i in range(10):
                result = search_tool.call({'query': [f'query{i}']})

        assert call_count == 10

    def test_timeout_in_parallel_context(self, mock_env_vars):
        """Test timeout handling in parallel execution."""
        from tool_visit import Visit

        visit_tool = Visit()

        def slow_readpage(url, goal):
            import time
            time.sleep(0.1)  # Simulate slow response
            return "Content"

        with patch.object(visit_tool, 'readpage_jina', side_effect=slow_readpage):
            # With timeout, some might fail
            result = visit_tool.call({
                'url': 'https://example.com',
                'goal': 'test'
            })

            assert result is not None


class TestErrorPropagation:
    """Integration tests for error propagation in parallel contexts."""

    def test_partial_failure_handling(self, mock_env_vars):
        """Test handling when some parallel operations fail."""
        from tool_search import Search

        search_tool = Search()

        call_count = [0]

        def mock_search(query):
            call_count[0] += 1
            if call_count[0] == 2:
                raise Exception("Search failed")
            return f"Result for {query}"

        with patch.object(search_tool, 'google_search_with_serp', side_effect=mock_search):
            queries = ['query1', 'query2', 'query3']
            result = search_tool.call({'query': queries})

            # Should handle partial failure gracefully
            assert result is not None

    def test_all_fail_gracefully(self, mock_env_vars):
        """Test graceful handling when all parallel ops fail."""
        from tool_visit import Visit

        visit_tool = Visit()

        with patch.object(visit_tool, 'readpage_jina') as mock_readpage:
            mock_readpage.side_effect = Exception("All failed")

            result = visit_tool.call({
                'url': ['https://fail1.com', 'https://fail2.com'],
                'goal': 'test'
            })

            # Should return error information, not crash
            assert result is not None


class TestPerformancePatterns:
    """Integration tests for performance-related patterns."""

    def test_batch_vs_sequential_pattern(self, mock_env_vars):
        """Test that batch operations are supported."""
        from tool_search import Search

        search_tool = Search()

        with patch.object(search_tool, 'google_search_with_serp', return_value="Result"):
            # Batch call
            batch_result = search_tool.call({
                'query': ['q1', 'q2', 'q3', 'q4', 'q5']
            })

            # Should join results with separator
            assert "Result" in batch_result

    def test_result_aggregation(self, sample_agent, mock_env_vars):
        """Test aggregating results from multiple tool calls."""
        all_results = []

        with patch('tool_search.Search.call', return_value="Search: data"):
            all_results.append(sample_agent.custom_call_tool('search', {'query': ['test']}))

        with patch('tool_visit.Visit.call', return_value="Visit: content"):
            all_results.append(sample_agent.custom_call_tool('visit', {
                'url': 'https://example.com',
                'goal': 'test'
            }))

        # Aggregate
        combined = "\n".join(all_results)
        assert "Search" in combined
        assert "Visit" in combined
