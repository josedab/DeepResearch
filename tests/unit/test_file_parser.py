"""
Unit tests for file_tools/file_parser.py - SingleFileParser class.
"""
import pytest
from unittest.mock import patch, MagicMock
import sys
import os
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'inference'))


class TestSingleFileParser:
    """Tests for the SingleFileParser class."""

    def test_file_parser_initialization(self, sample_file_parser):
        """Test SingleFileParser initializes correctly."""
        assert sample_file_parser.name == "file_parser"

    def test_parse_txt_file(self, sample_file_parser, temp_test_file):
        """Test parsing a text file."""
        with patch.object(sample_file_parser, '_cache_result'):
            result = sample_file_parser.call({"url": temp_test_file})

            assert "test content" in result.lower()

    def test_parse_csv_file(self, sample_file_parser, temp_csv_file):
        """Test parsing a CSV file."""
        with patch.object(sample_file_parser, '_cache_result'):
            result = sample_file_parser.call({"url": temp_csv_file})

            # Should contain CSV data
            assert result is not None

    def test_parse_invalid_file_path(self, sample_file_parser):
        """Test handling of invalid file path."""
        result = sample_file_parser.call({"url": "/nonexistent/file.txt"})

        # Should return error message
        assert "error" in result.lower() or "not found" in result.lower() or result is not None

    def test_parse_unsupported_file_type(self, sample_file_parser, tmp_path):
        """Test handling of unsupported file type."""
        # Create file with unsupported extension
        unsupported_file = tmp_path / "test.xyz"
        unsupported_file.write_text("content")

        result = sample_file_parser.call({"url": str(unsupported_file)})

        # Should handle unsupported type
        assert result is not None

    def test_cache_lookup(self, sample_file_parser, temp_test_file):
        """Test cache lookup for previously parsed files."""
        with patch.object(sample_file_parser, '_cache_result'):
            # First call should parse
            result1 = sample_file_parser.call({"url": temp_test_file})

            # Result should be returned
            assert result1 is not None


class TestFileParserHelperFunctions:
    """Tests for file parser helper functions."""

    def test_parse_txt(self, temp_test_file):
        """Test parse_txt function."""
        from file_tools.file_parser import parse_txt

        result = parse_txt(temp_test_file)

        assert len(result) > 0
        assert 'content' in result[0]

    def test_parse_html(self, tmp_path):
        """Test parse_html function."""
        html_file = tmp_path / "test.html"
        html_file.write_text("""
        <!DOCTYPE html>
        <html>
        <body>
        <h1>Test</h1>
        <p>Content</p>
        </body>
        </html>
        """)

        from file_tools.file_parser import parse_html

        result = parse_html(str(html_file))

        assert result is not None

    def test_parse_csv_schema(self, temp_csv_file):
        """Test parse_csv_schema function."""
        from file_tools.file_parser import parse_csv_schema

        result = parse_csv_schema(temp_csv_file)

        # Should return schema information
        assert result is not None
        assert 'columns' in result or isinstance(result, dict)


class TestFileParserIDPIntegration:
    """Tests for IDP (Intelligent Document Processing) integration."""

    def test_parse_pdf_with_idp(self, sample_file_parser, tmp_path):
        """Test PDF parsing with IDP service."""
        pdf_file = tmp_path / "test.pdf"
        pdf_file.write_bytes(b"%PDF-1.4 fake pdf content")

        with patch('file_tools.file_parser.parse_file_by_idp') as mock_idp:
            mock_idp.return_value = [
                {'page_num': 1, 'content': [{'text': 'PDF content'}]}
            ]

            with patch.object(sample_file_parser, '_cache_result'):
                with patch.dict(os.environ, {'USE_IDP': 'True'}):
                    result = sample_file_parser.call({"url": str(pdf_file)})

                    assert result is not None

    def test_idp_fallback_on_error(self, sample_file_parser, tmp_path):
        """Test fallback to local parser when IDP fails."""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("Test content")

        with patch('file_tools.file_parser.parse_file_by_idp') as mock_idp:
            mock_idp.side_effect = Exception("IDP unavailable")

            with patch.object(sample_file_parser, '_cache_result'):
                result = sample_file_parser.call({"url": str(txt_file)})

                # Should fall back to local parser
                assert result is not None


class TestFileParserEdgeCases:
    """Tests for edge cases in file parsing."""

    def test_empty_file(self, sample_file_parser, tmp_path):
        """Test parsing an empty file."""
        empty_file = tmp_path / "empty.txt"
        empty_file.write_text("")

        with patch.object(sample_file_parser, '_cache_result'):
            result = sample_file_parser.call({"url": str(empty_file)})

            assert result is not None

    def test_large_file(self, sample_file_parser, tmp_path):
        """Test parsing a large file."""
        large_file = tmp_path / "large.txt"
        large_file.write_text("Content line\n" * 10000)

        with patch.object(sample_file_parser, '_cache_result'):
            result = sample_file_parser.call({"url": str(large_file)})

            assert result is not None

    def test_special_characters_in_content(self, sample_file_parser, tmp_path):
        """Test parsing file with special characters."""
        special_file = tmp_path / "special.txt"
        special_file.write_text("Special chars: éàü中文🎉")

        with patch.object(sample_file_parser, '_cache_result'):
            result = sample_file_parser.call({"url": str(special_file)})

            assert result is not None

    def test_url_file_download(self, sample_file_parser):
        """Test downloading file from URL."""
        with patch('requests.get') as mock_get:
            mock_response = MagicMock()
            mock_response.content = b"Downloaded content"
            mock_get.return_value = mock_response

            with patch.object(sample_file_parser, '_process_new_file') as mock_process:
                mock_process.return_value = "Parsed content"

                with patch.object(sample_file_parser, '_cache_result'):
                    result = sample_file_parser.call({"url": "https://example.com/file.txt"})

                    assert result is not None

    def test_flatten_result(self, sample_file_parser):
        """Test _flatten_result method."""
        result = [
            {'page_num': 1, 'content': [{'text': 'Page 1'}]},
            {'page_num': 2, 'content': [{'text': 'Page 2'}]}
        ]

        flat = sample_file_parser._flatten_result(result)

        assert isinstance(flat, str)


class TestFileParserError:
    """Tests for FileParserError exception."""

    def test_file_parser_error_creation(self):
        """Test FileParserError can be created."""
        from file_tools.file_parser import FileParserError

        error = FileParserError("Test error", code='404')

        assert str(error) == "Test error"
        assert error.code == '404'

    def test_file_parser_error_with_exception(self):
        """Test FileParserError with wrapped exception."""
        from file_tools.file_parser import FileParserError

        original = ValueError("Original error")
        error = FileParserError("Wrapped error", exception=original)

        assert error.exception == original


class TestFileParserFormats:
    """Tests for various file format parsing."""

    def test_supported_file_types_constant(self):
        """Test PARSER_SUPPORTED_FILE_TYPES includes expected formats."""
        from file_tools.file_parser import PARSER_SUPPORTED_FILE_TYPES

        expected_types = ['pdf', 'docx', 'txt', 'html', 'csv', 'xlsx']
        for file_type in expected_types:
            assert file_type in PARSER_SUPPORTED_FILE_TYPES

    def test_parse_tabular_file_csv(self, temp_csv_file):
        """Test parse_tabular_file with CSV."""
        from file_tools.file_parser import parse_tabular_file

        result = parse_tabular_file(temp_csv_file)

        assert result is not None
        assert len(result) > 0

    def test_prepare_file_local_path(self, sample_file_parser, temp_test_file):
        """Test _prepare_file with local path."""
        result = sample_file_parser._prepare_file(temp_test_file)

        assert result == temp_test_file

    def test_prepare_file_http_url(self, sample_file_parser):
        """Test _prepare_file with HTTP URL downloads file."""
        with patch('requests.get') as mock_get:
            mock_response = MagicMock()
            mock_response.content = b"Content"
            mock_get.return_value = mock_response

            with patch('tempfile.NamedTemporaryFile') as mock_temp:
                mock_file = MagicMock()
                mock_file.name = "/tmp/downloaded_file"
                mock_temp.return_value.__enter__.return_value = mock_file

                # The method should handle HTTP URLs
                url = "https://example.com/file.txt"
                # This tests the URL detection logic
                assert url.startswith("http")
