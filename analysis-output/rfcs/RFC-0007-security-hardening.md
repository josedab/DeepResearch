# RFC-0007: Security Hardening

**Status:** Draft
**Author:** Analysis Team
**Created:** 2025-11-18
**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Summary

Implement comprehensive security hardening including prompt injection defense, URL validation, file path restrictions, rate limiting, and audit logging.

## Motivation

As an agentic system that executes code, fetches URLs, and accesses files, DeepResearch presents security risks:

1. **Prompt injection**: Malicious content in tool responses
2. **SSRF**: Visit tool accessing internal services
3. **Path traversal**: File parser accessing sensitive files
4. **Resource exhaustion**: No rate limiting
5. **Audit gap**: Actions not logged for review

These must be addressed before production deployment.

## Detailed Design

### 1. Prompt Injection Defense

```python
# security/sanitizer.py
import re

class ResponseSanitizer:
    """Sanitize tool responses to prevent prompt injection."""

    # Patterns that could hijack the agent
    DANGEROUS_PATTERNS = [
        r'<tool_call>.*?</tool_call>',
        r'<answer>.*?</answer>',
        r'</think>.*<think>',  # Premature think closure
        r'ignore.*previous.*instructions',
        r'disregard.*above',
    ]

    @classmethod
    def sanitize(cls, response: str) -> str:
        """Remove potentially dangerous patterns from tool responses.

        Args:
            response: Raw tool response

        Returns:
            Sanitized response safe for agent consumption
        """
        sanitized = response

        for pattern in cls.DANGEROUS_PATTERNS:
            sanitized = re.sub(
                pattern,
                '[CONTENT REMOVED]',
                sanitized,
                flags=re.IGNORECASE | re.DOTALL
            )

        return sanitized
```

### 2. URL Validation

```python
# security/url_validator.py
from urllib.parse import urlparse
import ipaddress
import socket

class URLValidator:
    """Validate URLs to prevent SSRF attacks."""

    BLOCKED_HOSTS = {
        'localhost',
        '127.0.0.1',
        '0.0.0.0',
        'metadata',
        'metadata.google.internal',
        '169.254.169.254',  # Cloud metadata
    }

    BLOCKED_SCHEMES = {'file', 'ftp', 'gopher', 'data'}

    @classmethod
    def validate(cls, url: str) -> bool:
        """Check if URL is safe to access.

        Args:
            url: URL to validate

        Returns:
            True if safe, False otherwise

        Raises:
            SecurityError: If URL is clearly malicious
        """
        try:
            parsed = urlparse(url)
        except Exception:
            return False

        # Check scheme
        if parsed.scheme.lower() in cls.BLOCKED_SCHEMES:
            return False

        if parsed.scheme.lower() not in ['http', 'https']:
            return False

        # Check hostname
        hostname = parsed.hostname or ''

        if hostname.lower() in cls.BLOCKED_HOSTS:
            return False

        # Check for IP addresses
        try:
            ip = ipaddress.ip_address(hostname)
            if ip.is_private or ip.is_loopback or ip.is_reserved:
                return False
        except ValueError:
            # Not an IP, check for internal patterns
            if any(blocked in hostname.lower() for blocked in ['internal', 'local', 'private']):
                return False

        # DNS rebinding protection - resolve and check
        try:
            resolved_ip = socket.gethostbyname(hostname)
            ip = ipaddress.ip_address(resolved_ip)
            if ip.is_private or ip.is_loopback:
                return False
        except socket.gaierror:
            pass  # Can't resolve, let it fail naturally

        return True
```

### 3. File Path Restrictions

```python
# security/path_validator.py
import os
from typing import List

class PathValidator:
    """Validate file paths to prevent directory traversal."""

    def __init__(self, allowed_dirs: List[str]):
        """Initialize with allowed directories.

        Args:
            allowed_dirs: List of absolute paths that can be accessed
        """
        self.allowed_dirs = [os.path.abspath(d) for d in allowed_dirs]

    def validate(self, path: str) -> bool:
        """Check if path is within allowed directories.

        Args:
            path: File path to validate

        Returns:
            True if path is allowed

        Raises:
            SecurityError: If path attempts traversal
        """
        # Resolve to absolute path, following symlinks
        try:
            abs_path = os.path.realpath(path)
        except Exception:
            return False

        # Check against allowed directories
        for allowed in self.allowed_dirs:
            if abs_path.startswith(allowed):
                return True

        return False

    def sanitize(self, path: str) -> str:
        """Remove traversal sequences from path.

        Args:
            path: Raw path

        Returns:
            Sanitized path
        """
        # Remove common traversal patterns
        sanitized = path.replace('..', '').replace('//', '/')
        sanitized = os.path.normpath(sanitized)

        return sanitized
```

### 4. Rate Limiting

```python
# security/rate_limiter.py
from collections import defaultdict
import time
import threading

class RateLimiter:
    """Rate limit requests by key (user, IP, etc.)."""

    def __init__(self, requests_per_minute: int = 60, burst: int = 10):
        """Initialize rate limiter.

        Args:
            requests_per_minute: Sustained rate limit
            burst: Maximum burst allowance
        """
        self.rate = requests_per_minute / 60  # Per second
        self.burst = burst
        self.tokens = defaultdict(lambda: burst)
        self.last_update = defaultdict(time.time)
        self.lock = threading.Lock()

    def allow(self, key: str) -> bool:
        """Check if request is allowed.

        Args:
            key: Identifier for rate limiting (user ID, IP, etc.)

        Returns:
            True if request is allowed
        """
        with self.lock:
            now = time.time()
            elapsed = now - self.last_update[key]

            # Replenish tokens
            self.tokens[key] = min(
                self.burst,
                self.tokens[key] + elapsed * self.rate
            )
            self.last_update[key] = now

            if self.tokens[key] >= 1:
                self.tokens[key] -= 1
                return True

            return False

    def reset(self, key: str):
        """Reset rate limit for a key."""
        with self.lock:
            self.tokens[key] = self.burst
            self.last_update[key] = time.time()
```

### 5. Audit Logging

```python
# security/audit.py
import json
import logging
from datetime import datetime
from typing import Any, Dict

class AuditLogger:
    """Log security-relevant events for audit trail."""

    def __init__(self, log_file: str = '/var/log/deepresearch/audit.log'):
        self.logger = logging.getLogger('audit')
        self.logger.setLevel(logging.INFO)

        handler = logging.FileHandler(log_file)
        handler.setFormatter(logging.Formatter('%(message)s'))
        self.logger.addHandler(handler)

    def log(self, event_type: str, details: Dict[str, Any], user_id: str = 'system'):
        """Log an audit event.

        Args:
            event_type: Type of event (tool_execution, file_access, etc.)
            details: Event-specific details
            user_id: User who triggered the event
        """
        event = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': event_type,
            'user_id': user_id,
            **details
        }
        self.logger.info(json.dumps(event))

    def log_tool_call(self, tool_name: str, args: Dict, result_preview: str, user_id: str):
        """Log a tool execution."""
        self.log('tool_execution', {
            'tool': tool_name,
            'arguments': str(args)[:500],
            'result_preview': result_preview[:200],
        }, user_id)

    def log_file_access(self, path: str, operation: str, user_id: str):
        """Log a file access."""
        self.log('file_access', {
            'path': path,
            'operation': operation,
        }, user_id)

    def log_security_event(self, event: str, details: str, severity: str = 'warning'):
        """Log a security event."""
        self.log('security_event', {
            'event': event,
            'details': details,
            'severity': severity,
        })
```

### 6. Integration

```python
# react_agent.py
from security.sanitizer import ResponseSanitizer
from security.url_validator import URLValidator
from security.path_validator import PathValidator
from security.rate_limiter import RateLimiter
from security.audit import AuditLogger

class SecureMultiTurnReactAgent(MultiTurnReactAgent):
    """Agent with security hardening."""

    def __init__(self, ...):
        super().__init__(...)
        self.path_validator = PathValidator(['./eval_data', '/tmp/deepresearch'])
        self.rate_limiter = RateLimiter(requests_per_minute=60)
        self.audit = AuditLogger()

    def custom_call_tool(self, tool_name: str, tool_args: dict, **kwargs):
        # Rate limiting
        if not self.rate_limiter.allow(self.query_id):
            raise SecurityError("Rate limit exceeded")

        # URL validation for visit tool
        if tool_name == 'visit':
            urls = tool_args.get('url', [])
            if isinstance(urls, str):
                urls = [urls]
            for url in urls:
                if not URLValidator.validate(url):
                    raise SecurityError(f"URL not allowed: {url}")

        # Path validation for file parser
        if tool_name == 'parse_file':
            for file_path in tool_args.get('files', []):
                if not self.path_validator.validate(file_path):
                    raise SecurityError(f"Path not allowed: {file_path}")

        # Execute tool
        result = super().custom_call_tool(tool_name, tool_args, **kwargs)

        # Sanitize response
        result = ResponseSanitizer.sanitize(result)

        # Audit log
        self.audit.log_tool_call(tool_name, tool_args, result, self.query_id)

        return result
```

## Implementation Plan

### Week 1
- [ ] Implement ResponseSanitizer
- [ ] Implement URLValidator
- [ ] Implement PathValidator

### Week 2
- [ ] Implement RateLimiter
- [ ] Implement AuditLogger
- [ ] Integrate with agent

### Week 3
- [ ] Security testing
- [ ] Penetration testing
- [ ] Documentation

## Backwards Compatibility

Security checks are additive. Legitimate usage should not be affected.

## Alternatives Considered

1. **WAF**: Higher latency, less control
2. **Container isolation**: Already have sandbox
3. **No hardening**: Unacceptable risk

## Success Criteria

- [ ] All URLs validated before access
- [ ] All file paths restricted
- [ ] Rate limiting prevents abuse
- [ ] All tool calls audited
- [ ] Pass security penetration test

## Effort Estimation

**Total: 15 dev-days**
- Security modules: 5 days
- Integration: 3 days
- Testing: 5 days
- Documentation: 2 days

---

*This RFC is critical for production deployment.*
