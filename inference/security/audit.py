"""Audit logging for security event tracking."""

import json
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from pathlib import Path


class AuditLogger:
    """Log security-relevant events for audit trail.

    Provides structured logging of tool executions, file accesses,
    and security events for compliance and forensic analysis.
    """

    # Event severity levels
    SEVERITY_INFO = 'info'
    SEVERITY_WARNING = 'warning'
    SEVERITY_ERROR = 'error'
    SEVERITY_CRITICAL = 'critical'

    def __init__(
        self,
        log_file: Optional[str] = None,
        log_to_stdout: bool = False,
        max_preview_length: int = 500
    ):
        """Initialize audit logger.

        Args:
            log_file: Path to audit log file. If None, uses default location.
            log_to_stdout: Also log to stdout (for development)
            max_preview_length: Maximum length for content previews
        """
        self.max_preview_length = max_preview_length

        # Set up logger
        self.logger = logging.getLogger('deepresearch.audit')
        self.logger.setLevel(logging.INFO)

        # Prevent duplicate handlers
        if self.logger.handlers:
            self.logger.handlers.clear()

        # Determine log file path
        if log_file:
            self.log_file = log_file
        else:
            # Default to project directory
            log_dir = Path('/tmp/deepresearch/logs')
            log_dir.mkdir(parents=True, exist_ok=True)
            self.log_file = str(log_dir / 'audit.log')

        # Create log directory if needed
        log_dir = os.path.dirname(self.log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)

        # File handler
        file_handler = logging.FileHandler(self.log_file)
        file_handler.setFormatter(logging.Formatter('%(message)s'))
        self.logger.addHandler(file_handler)

        # Optional stdout handler
        if log_to_stdout:
            stdout_handler = logging.StreamHandler(sys.stdout)
            stdout_handler.setFormatter(logging.Formatter('%(message)s'))
            self.logger.addHandler(stdout_handler)

    def log(
        self,
        event_type: str,
        details: Dict[str, Any],
        user_id: str = 'system',
        severity: str = SEVERITY_INFO
    ):
        """Log an audit event.

        Args:
            event_type: Type of event (tool_execution, file_access, etc.)
            details: Event-specific details
            user_id: User who triggered the event
            severity: Event severity level
        """
        event = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'event_type': event_type,
            'user_id': user_id,
            'severity': severity,
            **details
        }

        # Truncate large values
        event = self._truncate_values(event)

        self.logger.info(json.dumps(event))

    def _truncate_values(self, obj: Any, max_length: int = None) -> Any:
        """Truncate string values that exceed max length.

        Args:
            obj: Object to truncate
            max_length: Maximum string length

        Returns:
            Truncated object
        """
        if max_length is None:
            max_length = self.max_preview_length

        if isinstance(obj, str):
            if len(obj) > max_length:
                return obj[:max_length] + f'... [truncated, total {len(obj)} chars]'
            return obj
        elif isinstance(obj, dict):
            return {k: self._truncate_values(v, max_length) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._truncate_values(item, max_length) for item in obj]
        else:
            return obj

    def log_tool_call(
        self,
        tool_name: str,
        args: Dict,
        result_preview: str,
        user_id: str,
        duration_ms: Optional[float] = None,
        success: bool = True
    ):
        """Log a tool execution.

        Args:
            tool_name: Name of the tool
            args: Tool arguments
            result_preview: Preview of the result
            user_id: User who made the call
            duration_ms: Execution time in milliseconds
            success: Whether the call succeeded
        """
        details = {
            'tool': tool_name,
            'arguments': args,
            'result_preview': result_preview,
            'success': success,
        }

        if duration_ms is not None:
            details['duration_ms'] = duration_ms

        self.log(
            'tool_execution',
            details,
            user_id,
            self.SEVERITY_INFO if success else self.SEVERITY_WARNING
        )

    def log_file_access(
        self,
        path: str,
        operation: str,
        user_id: str,
        success: bool = True,
        error: Optional[str] = None
    ):
        """Log a file access.

        Args:
            path: File path accessed
            operation: Operation performed (read, write, delete)
            user_id: User who accessed the file
            success: Whether access succeeded
            error: Error message if failed
        """
        details = {
            'path': path,
            'operation': operation,
            'success': success,
        }

        if error:
            details['error'] = error

        self.log(
            'file_access',
            details,
            user_id,
            self.SEVERITY_INFO if success else self.SEVERITY_WARNING
        )

    def log_url_access(
        self,
        url: str,
        user_id: str,
        allowed: bool = True,
        reason: Optional[str] = None
    ):
        """Log a URL access attempt.

        Args:
            url: URL that was accessed
            user_id: User who made the request
            allowed: Whether access was allowed
            reason: Reason for blocking (if blocked)
        """
        details = {
            'url': url,
            'allowed': allowed,
        }

        if reason:
            details['reason'] = reason

        self.log(
            'url_access',
            details,
            user_id,
            self.SEVERITY_INFO if allowed else self.SEVERITY_WARNING
        )

    def log_security_event(
        self,
        event: str,
        details: str,
        severity: str = SEVERITY_WARNING,
        user_id: str = 'system'
    ):
        """Log a security event.

        Args:
            event: Event name/type
            details: Event details
            severity: Event severity
            user_id: Associated user
        """
        self.log(
            'security_event',
            {
                'event': event,
                'details': details,
            },
            user_id,
            severity
        )

    def log_rate_limit(
        self,
        key: str,
        action: str,
        user_id: str = 'system'
    ):
        """Log a rate limiting event.

        Args:
            key: Rate limit key
            action: Action taken (allowed, blocked, reset)
            user_id: Associated user
        """
        self.log(
            'rate_limit',
            {
                'key': key,
                'action': action,
            },
            user_id,
            self.SEVERITY_INFO if action != 'blocked' else self.SEVERITY_WARNING
        )

    def log_authentication(
        self,
        action: str,
        user_id: str,
        success: bool = True,
        details: Optional[Dict] = None
    ):
        """Log an authentication event.

        Args:
            action: Auth action (login, logout, token_refresh)
            user_id: User involved
            success: Whether auth succeeded
            details: Additional details
        """
        event_details = {
            'action': action,
            'success': success,
        }

        if details:
            event_details.update(details)

        self.log(
            'authentication',
            event_details,
            user_id,
            self.SEVERITY_INFO if success else self.SEVERITY_WARNING
        )

    def log_sanitization(
        self,
        content_type: str,
        patterns_found: list,
        user_id: str = 'system'
    ):
        """Log content sanitization.

        Args:
            content_type: Type of content sanitized
            patterns_found: Dangerous patterns that were found
            user_id: Associated user
        """
        self.log(
            'content_sanitization',
            {
                'content_type': content_type,
                'patterns_found': patterns_found,
                'patterns_count': len(patterns_found),
            },
            user_id,
            self.SEVERITY_WARNING if patterns_found else self.SEVERITY_INFO
        )

    def get_log_file(self) -> str:
        """Get the path to the audit log file.

        Returns:
            Path to audit log file
        """
        return self.log_file
