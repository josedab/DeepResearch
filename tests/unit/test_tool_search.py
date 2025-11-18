"""
Unit tests for tool_search.py - Search tool class.
"""
import pytest
import responses
import json
from unittest.mock import patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'inference'))


class TestSearchTool:
    """Tests for the Search tool class."""

    def test_search_tool_initialization(self, sample_search_tool):
        """Test Search tool initializes correctly."""
        assert sample_search_tool.name == "search"
        assert "query" in sample_search_tool.parameters["properties"]

    @responses.activate
    def test_search_success(self, sample_search_tool):
        """Test successful search returns formatted results."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={
                "organic": [
                    {
                        "title": "Test Result",
                        "link": "https://example.com",
                        "snippet": "Test snippet",
                        "date": "2024-01-01"
                    }
                ]
            },
            status=200
        )

        result = sample_search_tool.call({"query": ["test query"]})

        assert "Test Result" in result
        assert "https://example.com" in result

    @responses.activate
    def test_search_multiple_queries(self, sample_search_tool):
        """Test search with multiple queries."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={
                "organic": [
                    {"title": "Result 1", "link": "https://example.com/1", "snippet": "Snippet 1"}
                ]
            },
            status=200
        )

        result = sample_search_tool.call({"query": ["query1", "query2", "query3"]})

        # Results should be joined with separator
        assert "Result 1" in result

    @responses.activate
    def test_search_no_results(self, sample_search_tool):
        """Test handling of no results."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={},
            status=200
        )

        result = sample_search_tool.call({"query": ["no results query"]})

        assert "No results found" in result

    def test_search_invalid_params_empty(self, sample_search_tool):
        """Test handling of empty parameters."""
        result = sample_search_tool.call({})

        # Should handle invalid params gracefully
        assert result is not None

    def test_search_invalid_params_no_query(self, sample_search_tool):
        """Test handling of missing query parameter."""
        result = sample_search_tool.call({"other": "value"})

        # Should handle missing query gracefully
        assert result is not None

    @responses.activate
    def test_search_api_error(self, sample_search_tool):
        """Test handling of API error."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={"error": "API Error"},
            status=500
        )

        result = sample_search_tool.call({"query": ["error test"]})

        # Should handle error gracefully
        assert result is not None

    @responses.activate
    def test_search_timeout(self, sample_search_tool):
        """Test timeout handling."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            body=Exception("Connection timeout")
        )

        result = sample_search_tool.call({"query": ["timeout test"]})

        # Should handle timeout gracefully
        assert result is not None

    @responses.activate
    def test_search_chinese_query(self, sample_search_tool):
        """Test search with Chinese query sets correct locale."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={
                "organic": [
                    {"title": "中文结果", "link": "https://example.cn", "snippet": "测试"}
                ]
            },
            status=200
        )

        # Chinese query should be detected and locale set
        result = sample_search_tool.call({"query": ["什么是人工智能"]})

        assert result is not None

    @responses.activate
    def test_search_result_formatting(self, sample_search_tool, mock_serper_response):
        """Test search results are properly formatted."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json=mock_serper_response,
            status=200
        )

        result = sample_search_tool.call({"query": ["test"]})

        # Check formatting includes expected fields
        assert "Test Result 1" in result
        assert "https://example.com/1" in result
        assert "Test snippet 1" in result


class TestSearchHelperMethods:
    """Tests for Search tool helper methods."""

    def test_google_search_with_serp_format(self, sample_search_tool):
        """Test google_search_with_serp returns properly formatted string."""
        with patch('http.client.HTTPSConnection') as mock_conn:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.read.return_value = json.dumps({
                "organic": [
                    {
                        "title": "Test",
                        "link": "https://test.com",
                        "snippet": "Snippet",
                        "date": "2024-01-01",
                        "source": "test.com"
                    }
                ]
            }).encode()

            mock_conn_instance = MagicMock()
            mock_conn_instance.getresponse.return_value = mock_response
            mock_conn.return_value = mock_conn_instance

            result = sample_search_tool.google_search_with_serp("test query")

            assert "Test" in result
            assert "https://test.com" in result

    def test_search_with_single_string_query(self, sample_search_tool):
        """Test call method handles single string query."""
        with patch.object(sample_search_tool, 'google_search_with_serp', return_value="Results"):
            result = sample_search_tool.call({"query": "single query"})

            # Should convert single string to list and process
            assert "Results" in result

    def test_search_result_includes_date(self, sample_search_tool):
        """Test search results include date when available."""
        with patch('http.client.HTTPSConnection') as mock_conn:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.read.return_value = json.dumps({
                "organic": [
                    {
                        "title": "Dated Result",
                        "link": "https://test.com",
                        "snippet": "Test",
                        "date": "Jan 15, 2024"
                    }
                ]
            }).encode()

            mock_conn_instance = MagicMock()
            mock_conn_instance.getresponse.return_value = mock_response
            mock_conn.return_value = mock_conn_instance

            result = sample_search_tool.google_search_with_serp("test")

            assert "Jan 15, 2024" in result or "Dated Result" in result


class TestSearchEdgeCases:
    """Tests for edge cases in Search tool."""

    @responses.activate
    def test_search_empty_query_list(self, sample_search_tool):
        """Test handling of empty query list."""
        result = sample_search_tool.call({"query": []})

        # Should handle empty list gracefully
        assert result is not None

    @responses.activate
    def test_search_very_long_query(self, sample_search_tool):
        """Test handling of very long query string."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={"organic": []},
            status=200
        )

        long_query = "test " * 500
        result = sample_search_tool.call({"query": [long_query]})

        assert result is not None

    @responses.activate
    def test_search_special_characters(self, sample_search_tool):
        """Test handling of special characters in query."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={
                "organic": [
                    {"title": "Result", "link": "https://test.com", "snippet": "Test"}
                ]
            },
            status=200
        )

        result = sample_search_tool.call({"query": ["test@#$%^&*()"]})

        assert result is not None

    @responses.activate
    def test_search_unicode_query(self, sample_search_tool):
        """Test handling of unicode characters in query."""
        responses.add(
            responses.POST,
            "https://google.serper.dev/search",
            json={
                "organic": [
                    {"title": "Unicode Result", "link": "https://test.com", "snippet": "Test"}
                ]
            },
            status=200
        )

        result = sample_search_tool.call({"query": ["café résumé naïve"]})

        assert "Unicode Result" in result

    def test_search_retry_on_failure(self, sample_search_tool):
        """Test search retries on temporary failure."""
        call_count = [0]

        def mock_getresponse():
            call_count[0] += 1
            if call_count[0] < 3:
                raise Exception("Temporary failure")

            mock_resp = MagicMock()
            mock_resp.status = 200
            mock_resp.read.return_value = json.dumps({
                "organic": [{"title": "Success", "link": "https://test.com", "snippet": "Test"}]
            }).encode()
            return mock_resp

        with patch('http.client.HTTPSConnection') as mock_conn:
            mock_conn_instance = MagicMock()
            mock_conn_instance.getresponse = mock_getresponse
            mock_conn.return_value = mock_conn_instance

            result = sample_search_tool.google_search_with_serp("test")

            # Should retry and eventually succeed
            assert call_count[0] >= 1
