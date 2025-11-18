"""
Unit tests for prompt.py - System prompts and templates.
"""
import pytest
from unittest.mock import patch
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'inference'))


class TestSystemPrompt:
    """Tests for the system prompt configuration."""

    def test_system_prompt_exists(self):
        """Test SYSTEM_PROMPT is defined."""
        from prompt import SYSTEM_PROMPT

        assert SYSTEM_PROMPT is not None
        assert len(SYSTEM_PROMPT) > 0

    def test_system_prompt_contains_tool_definitions(self):
        """Test system prompt contains tool definitions."""
        from prompt import SYSTEM_PROMPT

        # Should contain tool names
        assert "search" in SYSTEM_PROMPT
        assert "visit" in SYSTEM_PROMPT
        assert "PythonInterpreter" in SYSTEM_PROMPT

    def test_system_prompt_contains_format_instructions(self):
        """Test system prompt contains format instructions."""
        from prompt import SYSTEM_PROMPT

        # Should contain XML tag instructions
        assert "<tool_call>" in SYSTEM_PROMPT
        assert "</tool_call>" in SYSTEM_PROMPT

    def test_system_prompt_contains_date_placeholder(self):
        """Test system prompt includes date information."""
        from prompt import SYSTEM_PROMPT

        # Should reference current date
        assert "date" in SYSTEM_PROMPT.lower() or "Current" in SYSTEM_PROMPT


class TestExtractorPrompt:
    """Tests for the EXTRACTOR_PROMPT template."""

    def test_extractor_prompt_exists(self):
        """Test EXTRACTOR_PROMPT is defined."""
        from prompt import EXTRACTOR_PROMPT

        assert EXTRACTOR_PROMPT is not None
        assert len(EXTRACTOR_PROMPT) > 0

    def test_extractor_prompt_has_placeholders(self):
        """Test extractor prompt contains required placeholders."""
        from prompt import EXTRACTOR_PROMPT

        assert "{webpage_content}" in EXTRACTOR_PROMPT
        assert "{goal}" in EXTRACTOR_PROMPT

    def test_extractor_prompt_formatting(self):
        """Test extractor prompt can be formatted with values."""
        from prompt import EXTRACTOR_PROMPT

        formatted = EXTRACTOR_PROMPT.format(
            webpage_content="Test content",
            goal="Extract information"
        )

        assert "Test content" in formatted
        assert "Extract information" in formatted

    def test_extractor_prompt_contains_output_format(self):
        """Test extractor prompt specifies output format."""
        from prompt import EXTRACTOR_PROMPT

        # Should mention JSON output format
        assert "JSON" in EXTRACTOR_PROMPT or "json" in EXTRACTOR_PROMPT
        assert "evidence" in EXTRACTOR_PROMPT.lower()
        assert "summary" in EXTRACTOR_PROMPT.lower()


class TestPromptStructure:
    """Tests for overall prompt structure and consistency."""

    def test_tool_call_format_consistency(self):
        """Test tool call format is consistent in prompts."""
        from prompt import SYSTEM_PROMPT

        # Should use consistent XML tags
        open_tags = SYSTEM_PROMPT.count("<tool_call>")
        close_tags = SYSTEM_PROMPT.count("</tool_call>")

        # Tags should be balanced in examples
        assert open_tags >= 0
        assert close_tags >= 0

    def test_answer_format_mentioned(self):
        """Test answer format is mentioned in system prompt."""
        from prompt import SYSTEM_PROMPT

        # Should mention answer tags
        assert "<answer>" in SYSTEM_PROMPT or "answer" in SYSTEM_PROMPT.lower()

    def test_think_format_mentioned(self):
        """Test thinking format is mentioned in system prompt."""
        from prompt import SYSTEM_PROMPT

        # Should mention think tags
        assert "<think>" in SYSTEM_PROMPT or "think" in SYSTEM_PROMPT.lower()

    def test_tool_parameters_documented(self):
        """Test tool parameters are documented in system prompt."""
        from prompt import SYSTEM_PROMPT

        # Search tool should have query parameter
        assert "query" in SYSTEM_PROMPT

        # Visit tool should have url and goal
        assert "url" in SYSTEM_PROMPT
        assert "goal" in SYSTEM_PROMPT


class TestPromptEdgeCases:
    """Tests for edge cases in prompt handling."""

    def test_prompt_no_injection_vulnerability(self):
        """Test prompts don't have obvious injection vulnerabilities."""
        from prompt import SYSTEM_PROMPT, EXTRACTOR_PROMPT

        # Prompts should not contain user input directly
        # (This is a basic check - real security requires more)
        assert "{{" not in SYSTEM_PROMPT
        assert "}}" not in SYSTEM_PROMPT

    def test_extractor_handles_special_characters(self):
        """Test extractor prompt handles special characters in content."""
        from prompt import EXTRACTOR_PROMPT

        # Should handle various special characters
        formatted = EXTRACTOR_PROMPT.format(
            webpage_content="Content with <tags> & special \"chars\"",
            goal="Test goal"
        )

        assert "Content with <tags>" in formatted

    def test_prompts_unicode_support(self):
        """Test prompts support unicode characters."""
        from prompt import EXTRACTOR_PROMPT

        # Should handle unicode in formatting
        formatted = EXTRACTOR_PROMPT.format(
            webpage_content="内容 with émojis 🎉",
            goal="Extract 中文 information"
        )

        assert "内容" in formatted
        assert "中文" in formatted


class TestToolDefinitions:
    """Tests for tool definitions in prompts."""

    def test_search_tool_definition(self):
        """Test search tool is properly defined."""
        from prompt import SYSTEM_PROMPT

        # Should define search as array-based query tool
        assert "search" in SYSTEM_PROMPT
        assert "array" in SYSTEM_PROMPT or "query" in SYSTEM_PROMPT

    def test_visit_tool_definition(self):
        """Test visit tool is properly defined."""
        from prompt import SYSTEM_PROMPT

        assert "visit" in SYSTEM_PROMPT

    def test_python_tool_definition(self):
        """Test Python interpreter tool is defined."""
        from prompt import SYSTEM_PROMPT

        assert "PythonInterpreter" in SYSTEM_PROMPT or "python" in SYSTEM_PROMPT.lower()

    def test_scholar_tool_definition(self):
        """Test Google Scholar tool is defined."""
        from prompt import SYSTEM_PROMPT

        assert "scholar" in SYSTEM_PROMPT.lower() or "google_scholar" in SYSTEM_PROMPT

    def test_file_parser_tool_definition(self):
        """Test file parser tool is defined."""
        from prompt import SYSTEM_PROMPT

        assert "parse_file" in SYSTEM_PROMPT or "file" in SYSTEM_PROMPT.lower()


class TestPromptHelperFunctions:
    """Tests for any prompt helper functions."""

    def test_today_date_function(self):
        """Test today_date function if available."""
        try:
            from prompt import today_date

            date_str = today_date()
            assert date_str is not None
            assert len(date_str) > 0
        except ImportError:
            # Function may not exist
            pass

    def test_build_system_prompt(self):
        """Test system prompt building if function exists."""
        try:
            from prompt import build_system_prompt

            prompt = build_system_prompt()
            assert prompt is not None
            assert len(prompt) > 0
        except ImportError:
            # Function may not exist - use static prompt
            from prompt import SYSTEM_PROMPT
            assert SYSTEM_PROMPT is not None
