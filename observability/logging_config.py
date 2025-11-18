"""
Structured logging configuration for DeepResearch.

Provides JSON-formatted logging with context support for correlation
across requests and easy parsing by log aggregation systems.
"""

import logging
import json
import sys
import os
from datetime import datetime
from typing import Any, Dict, Optional


class JSONFormatter(logging.Formatter):
    """Format logs as JSON for easy parsing by log aggregation systems."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }

        # Add extra fields from the record
        if hasattr(record, 'extra_data'):
            log_data.update(record.extra_data)

        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_data)


class TextFormatter(logging.Formatter):
    """Human-readable text formatter with context fields."""

    def format(self, record: logging.LogRecord) -> str:
        # Base format
        base_msg = f"{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} - " \
                   f"{record.name} - {record.levelname} - {record.getMessage()}"

        # Add extra fields if present
        if hasattr(record, 'extra_data') and record.extra_data:
            extra_str = ', '.join(f"{k}={v}" for k, v in record.extra_data.items())
            base_msg += f" [{extra_str}]"

        # Add exception info if present
        if record.exc_info:
            base_msg += '\n' + self.formatException(record.exc_info)

        return base_msg


def setup_logging(
    level: str = 'INFO',
    json_format: bool = True,
    log_file: Optional[str] = None
) -> None:
    """
    Configure logging for the application.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        json_format: If True, use JSON format; otherwise use human-readable text
        log_file: Optional file path to write logs to
    """
    # Support environment variable override
    level = os.getenv('DEEPRESEARCH_LOG_LEVEL', level).upper()
    json_format = os.getenv('DEEPRESEARCH_LOG_JSON', str(json_format)).lower() == 'true'

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level))

    # Remove existing handlers
    root_logger.handlers = []

    # Create formatter
    if json_format:
        formatter = JSONFormatter()
    else:
        formatter = TextFormatter()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler (optional)
    if log_file:
        # Ensure directory exists
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)

        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Reduce noise from common libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('httpcore').setLevel(logging.WARNING)
    logging.getLogger('openai').setLevel(logging.WARNING)
    logging.getLogger('transformers').setLevel(logging.WARNING)


class ContextLogger:
    """
    Logger with context support for correlating logs across a request.

    Context fields are automatically added to all log messages,
    enabling easy filtering and correlation in log aggregation systems.
    """

    def __init__(self, name: str):
        """
        Initialize a context logger.

        Args:
            name: Logger name (typically module path, e.g., 'deepresearch.agent')
        """
        self.logger = logging.getLogger(name)
        self.context: Dict[str, Any] = {}

    def set_context(self, **kwargs) -> None:
        """
        Set context fields for all subsequent logs.

        Args:
            **kwargs: Key-value pairs to add to the context
        """
        self.context.update(kwargs)

    def clear_context(self) -> None:
        """Clear all context fields."""
        self.context = {}

    def with_context(self, **kwargs) -> 'ContextLogger':
        """
        Return a new logger with additional context fields.

        This is useful for creating child loggers with inherited context.

        Args:
            **kwargs: Additional context fields

        Returns:
            A new ContextLogger with combined context
        """
        new_logger = ContextLogger(self.logger.name)
        new_logger.context = {**self.context, **kwargs}
        return new_logger

    def _log(self, level: int, message: str, **kwargs) -> None:
        """
        Internal logging method with context support.

        Args:
            level: Logging level
            message: Log message
            **kwargs: Additional fields to include in this log entry
        """
        extra_data = {**self.context, **kwargs}

        # Create a log record with extra data
        record = self.logger.makeRecord(
            self.logger.name,
            level,
            '',  # filename (not used with our formatter)
            0,   # lineno (not used with our formatter)
            message,
            (),  # args
            None  # exc_info
        )
        record.extra_data = extra_data
        self.logger.handle(record)

    def debug(self, message: str, **kwargs) -> None:
        """Log a debug message."""
        self._log(logging.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs) -> None:
        """Log an info message."""
        self._log(logging.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs) -> None:
        """Log a warning message."""
        self._log(logging.WARNING, message, **kwargs)

    def error(self, message: str, **kwargs) -> None:
        """Log an error message."""
        self._log(logging.ERROR, message, **kwargs)

    def exception(self, message: str, **kwargs) -> None:
        """Log an error message with exception info."""
        # Capture exception info
        import sys
        exc_info = sys.exc_info()
        extra_data = {**self.context, **kwargs}

        record = self.logger.makeRecord(
            self.logger.name,
            logging.ERROR,
            '',
            0,
            message,
            (),
            exc_info
        )
        record.extra_data = extra_data
        self.logger.handle(record)


def get_logger(name: str) -> ContextLogger:
    """
    Get a context logger by name.

    This is the recommended way to get a logger for a module.

    Args:
        name: Logger name (typically __name__)

    Returns:
        A ContextLogger instance
    """
    return ContextLogger(name)
