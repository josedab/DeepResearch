"""Tests for the logging configuration module."""

import json
import logging
import sys
import io
import pytest

sys.path.insert(0, '/home/user/DeepResearch')

from observability.logging_config import (
    JSONFormatter,
    TextFormatter,
    setup_logging,
    ContextLogger,
    get_logger,
)


class TestJSONFormatter:
    """Tests for JSONFormatter class."""

    def test_format_basic_log(self):
        """Test basic log formatting to JSON."""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name='test.logger',
            level=logging.INFO,
            pathname='test.py',
            lineno=10,
            msg='Test message',
            args=(),
            exc_info=None
        )

        result = formatter.format(record)
        log_data = json.loads(result)

        assert log_data['level'] == 'INFO'
        assert log_data['logger'] == 'test.logger'
        assert log_data['message'] == 'Test message'
        assert 'timestamp' in log_data

    def test_format_with_extra_data(self):
        """Test formatting with extra data fields."""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name='test.logger',
            level=logging.INFO,
            pathname='test.py',
            lineno=10,
            msg='Test message',
            args=(),
            exc_info=None
        )
        record.extra_data = {'query_id': 'abc-123', 'duration': 5.5}

        result = formatter.format(record)
        log_data = json.loads(result)

        assert log_data['query_id'] == 'abc-123'
        assert log_data['duration'] == 5.5

    def test_format_with_exception(self):
        """Test formatting with exception info."""
        formatter = JSONFormatter()

        try:
            raise ValueError("Test error")
        except ValueError:
            exc_info = sys.exc_info()

        record = logging.LogRecord(
            name='test.logger',
            level=logging.ERROR,
            pathname='test.py',
            lineno=10,
            msg='Error occurred',
            args=(),
            exc_info=exc_info
        )

        result = formatter.format(record)
        log_data = json.loads(result)

        assert 'exception' in log_data
        assert 'ValueError' in log_data['exception']


class TestTextFormatter:
    """Tests for TextFormatter class."""

    def test_format_basic_log(self):
        """Test basic text formatting."""
        formatter = TextFormatter()
        record = logging.LogRecord(
            name='test.logger',
            level=logging.INFO,
            pathname='test.py',
            lineno=10,
            msg='Test message',
            args=(),
            exc_info=None
        )

        result = formatter.format(record)

        assert 'test.logger' in result
        assert 'INFO' in result
        assert 'Test message' in result

    def test_format_with_extra_data(self):
        """Test text formatting with extra data."""
        formatter = TextFormatter()
        record = logging.LogRecord(
            name='test.logger',
            level=logging.INFO,
            pathname='test.py',
            lineno=10,
            msg='Test message',
            args=(),
            exc_info=None
        )
        record.extra_data = {'query_id': 'abc-123'}

        result = formatter.format(record)

        assert 'query_id=abc-123' in result


class TestContextLogger:
    """Tests for ContextLogger class."""

    def setup_method(self):
        """Set up test fixtures."""
        # Capture log output
        self.log_capture = io.StringIO()
        handler = logging.StreamHandler(self.log_capture)
        handler.setFormatter(JSONFormatter())

        # Configure root logger
        root = logging.getLogger()
        root.handlers = [handler]
        root.setLevel(logging.DEBUG)

    def test_set_context(self):
        """Test setting context fields."""
        logger = ContextLogger('test')
        logger.set_context(query_id='abc-123', model='test-model')

        assert logger.context['query_id'] == 'abc-123'
        assert logger.context['model'] == 'test-model'

    def test_clear_context(self):
        """Test clearing context fields."""
        logger = ContextLogger('test')
        logger.set_context(query_id='abc-123')
        logger.clear_context()

        assert logger.context == {}

    def test_with_context(self):
        """Test creating a new logger with additional context."""
        logger = ContextLogger('test')
        logger.set_context(query_id='abc-123')

        child_logger = logger.with_context(round=5)

        assert child_logger.context['query_id'] == 'abc-123'
        assert child_logger.context['round'] == 5
        # Original logger should not be affected
        assert 'round' not in logger.context

    def test_log_with_context(self):
        """Test that context is included in log output."""
        logger = ContextLogger('test.context')
        logger.set_context(query_id='abc-123')

        logger.info("Test message", extra_field="value")

        output = self.log_capture.getvalue()
        log_data = json.loads(output.strip())

        assert log_data['message'] == 'Test message'
        assert log_data['query_id'] == 'abc-123'
        assert log_data['extra_field'] == 'value'

    def test_log_levels(self):
        """Test different log levels."""
        logger = ContextLogger('test.levels')

        # Test each log level
        logger.debug("Debug message")
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")

        output = self.log_capture.getvalue()
        lines = output.strip().split('\n')

        assert len(lines) == 4

        levels = []
        for line in lines:
            log_data = json.loads(line)
            levels.append(log_data['level'])

        assert levels == ['DEBUG', 'INFO', 'WARNING', 'ERROR']


class TestSetupLogging:
    """Tests for setup_logging function."""

    def teardown_method(self):
        """Clean up after tests."""
        # Reset root logger
        root = logging.getLogger()
        root.handlers = []
        root.setLevel(logging.WARNING)

    def test_setup_with_json_format(self):
        """Test setting up JSON format logging."""
        setup_logging(level='INFO', json_format=True)

        root = logging.getLogger()
        assert len(root.handlers) == 1
        assert isinstance(root.handlers[0].formatter, JSONFormatter)

    def test_setup_with_text_format(self):
        """Test setting up text format logging."""
        setup_logging(level='INFO', json_format=False)

        root = logging.getLogger()
        assert len(root.handlers) == 1
        # TextFormatter inherits from logging.Formatter
        assert root.handlers[0].formatter is not None

    def test_setup_with_debug_level(self):
        """Test setting debug log level."""
        setup_logging(level='DEBUG')

        root = logging.getLogger()
        assert root.level == logging.DEBUG


class TestGetLogger:
    """Tests for get_logger function."""

    def test_get_logger_returns_context_logger(self):
        """Test that get_logger returns a ContextLogger."""
        logger = get_logger('test.module')

        assert isinstance(logger, ContextLogger)
        assert logger.logger.name == 'test.module'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
