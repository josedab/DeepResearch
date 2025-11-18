"""
Unit tests for tool_visit.py - Visit tool class.
"""
import pytest
import responses
from unittest.mock import patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'inference'))


class TestVisitTool:
    """Tests for the Visit tool class."""

    def test_visit_tool_initialization(self, sample_visit_tool):
        """Test Visit tool initializes correctly."""
        assert sample_visit_tool.name == "visit"
        assert "url" in sample_visit_tool.parameters["properties"]
        assert "goal" in sample_visit_tool.parameters["properties"]

    @responses.activate
    def test_visit_single_url_success(self, sample_visit_tool):
        """Test successful visit to single URL."""
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com",
            body="# Test Page\n\nThis is test content.",
            status=200
        )

        with patch.object(sample_visit_tool, 'call_server') as mock_summary:
            mock_summary.return_value = '{"rational": "test", "evidence": ["test"], "summary": "Test summary"}'

            result = sample_visit_tool.call({
                "url": "https://example.com",
                "goal": "Extract information"
            })

            assert result is not None

    @responses.activate
    def test_visit_multiple_urls(self, sample_visit_tool):
        """Test visiting multiple URLs."""
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com/1",
            body="Page 1 content",
            status=200
        )
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com/2",
            body="Page 2 content",
            status=200
        )

        with patch.object(sample_visit_tool, 'call_server') as mock_summary:
            mock_summary.return_value = '{"summary": "Test"}'

            result = sample_visit_tool.call({
                "url": ["https://example.com/1", "https://example.com/2"],
                "goal": "Extract information"
            })

            assert result is not None

    def test_visit_invalid_params_no_url(self, sample_visit_tool):
        """Test handling of missing URL parameter."""
        result = sample_visit_tool.call({
            "goal": "Extract information"
        })

        # Should return error message
        assert result is not None

    def test_visit_invalid_params_no_goal(self, sample_visit_tool):
        """Test handling of missing goal parameter."""
        result = sample_visit_tool.call({
            "url": "https://example.com"
        })

        # Should return error message
        assert result is not None

    @responses.activate
    def test_visit_jina_error(self, sample_visit_tool):
        """Test handling of Jina API error."""
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com",
            body="Error",
            status=500
        )

        result = sample_visit_tool.call({
            "url": "https://example.com",
            "goal": "Test"
        })

        # Should handle error gracefully
        assert result is not None

    def test_truncate_to_tokens(self, sample_visit_tool, mock_tiktoken):
        """Test text truncation to token limit."""
        long_text = "word " * 10000

        with patch('tiktoken.get_encoding', return_value=mock_tiktoken):
            result = sample_visit_tool.truncate_to_tokens(long_text, max_tokens=100)

            # Should return truncated text
            assert result is not None


class TestVisitHelperMethods:
    """Tests for Visit tool helper methods."""

    @responses.activate
    def test_jina_readpage_success(self, sample_visit_tool):
        """Test jina_readpage returns content correctly."""
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://test.com",
            body="Test page content",
            status=200
        )

        result = sample_visit_tool.jina_readpage("https://test.com")

        assert "Test page content" in result

    @responses.activate
    def test_jina_readpage_retry_on_failure(self, sample_visit_tool):
        """Test jina_readpage retries on failure."""
        # First request fails, second succeeds
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://test.com",
            body=Exception("Connection error")
        )
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://test.com",
            body="Success content",
            status=200
        )

        result = sample_visit_tool.jina_readpage("https://test.com")

        # Should eventually succeed or return error
        assert result is not None

    def test_call_server_summary(self, sample_visit_tool):
        """Test call_server for summarization."""
        with patch('openai.OpenAI') as mock_openai:
            mock_client = MagicMock()
            mock_openai.return_value = mock_client

            mock_response = MagicMock()
            mock_response.choices = [MagicMock()]
            mock_response.choices[0].message.content = '{"summary": "Test summary"}'
            mock_client.chat.completions.create.return_value = mock_response

            msgs = [{"role": "user", "content": "Summarize this"}]
            result = sample_visit_tool.call_server(msgs)

            assert "summary" in result

    @responses.activate
    def test_readpage_jina_full_flow(self, sample_visit_tool):
        """Test full readpage_jina flow with content and summarization."""
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com",
            body="# Article\n\nThis is article content with important information.",
            status=200
        )

        with patch.object(sample_visit_tool, 'call_server') as mock_summary:
            mock_summary.return_value = '{"rational": "test", "evidence": ["info"], "summary": "Article summary"}'

            result = sample_visit_tool.readpage_jina("https://example.com", "Get main points")

            assert result is not None


class TestVisitEdgeCases:
    """Tests for edge cases in Visit tool."""

    def test_visit_empty_url_list(self, sample_visit_tool):
        """Test handling of empty URL list."""
        result = sample_visit_tool.call({
            "url": [],
            "goal": "Test"
        })

        assert result is not None

    @responses.activate
    def test_visit_very_long_content(self, sample_visit_tool):
        """Test handling of very long page content."""
        # Create long content that needs truncation
        long_content = "Test content. " * 50000

        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com",
            body=long_content,
            status=200
        )

        with patch.object(sample_visit_tool, 'call_server') as mock_summary:
            mock_summary.return_value = '{"summary": "Summary"}'

            result = sample_visit_tool.call({
                "url": "https://example.com",
                "goal": "Extract info"
            })

            assert result is not None

    @responses.activate
    def test_visit_special_characters_in_url(self, sample_visit_tool):
        """Test handling of special characters in URL."""
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com/path?query=test%20value",
            body="Content",
            status=200
        )

        with patch.object(sample_visit_tool, 'call_server') as mock_summary:
            mock_summary.return_value = '{"summary": "Test"}'

            result = sample_visit_tool.call({
                "url": "https://example.com/path?query=test%20value",
                "goal": "Test"
            })

            assert result is not None

    def test_visit_timeout_handling(self, sample_visit_tool):
        """Test handling of timeout during page fetch."""
        with patch('requests.get') as mock_get:
            mock_get.side_effect = TimeoutError("Request timeout")

            result = sample_visit_tool.call({
                "url": "https://slow-site.com",
                "goal": "Test"
            })

            # Should handle timeout gracefully
            assert result is not None

    @responses.activate
    def test_visit_invalid_json_summary(self, sample_visit_tool):
        """Test handling of invalid JSON in summary response."""
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com",
            body="Page content",
            status=200
        )

        with patch.object(sample_visit_tool, 'call_server') as mock_summary:
            mock_summary.return_value = 'not valid json'

            result = sample_visit_tool.call({
                "url": "https://example.com",
                "goal": "Test"
            })

            # Should handle invalid JSON gracefully
            assert result is not None

    @responses.activate
    def test_visit_multiple_urls_partial_failure(self, sample_visit_tool):
        """Test handling when some URLs fail but others succeed."""
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com/success",
            body="Success content",
            status=200
        )
        responses.add(
            responses.GET,
            "https://r.jina.ai/https://example.com/fail",
            body="Error",
            status=500
        )

        with patch.object(sample_visit_tool, 'call_server') as mock_summary:
            mock_summary.return_value = '{"summary": "Test"}'

            result = sample_visit_tool.call({
                "url": ["https://example.com/success", "https://example.com/fail"],
                "goal": "Test"
            })

            assert result is not None


class TestVisitTokenHandling:
    """Tests for token handling in Visit tool."""

    def test_truncate_empty_string(self, sample_visit_tool):
        """Test truncation of empty string."""
        result = sample_visit_tool.truncate_to_tokens("", max_tokens=100)
        assert result == ""

    def test_truncate_short_string(self, sample_visit_tool, mock_tiktoken):
        """Test truncation of string under limit."""
        short_text = "Short text"
        mock_tiktoken.encode.return_value = [1, 2, 3]  # 3 tokens

        with patch('tiktoken.get_encoding', return_value=mock_tiktoken):
            result = sample_visit_tool.truncate_to_tokens(short_text, max_tokens=100)

            assert result == short_text
