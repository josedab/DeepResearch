# DeepResearch Security Module

This module provides comprehensive security hardening for the DeepResearch agentic system, implementing defenses against common attack vectors.

## Components

### 1. ResponseSanitizer

Prevents prompt injection attacks by sanitizing tool responses before they're processed by the agent.

**Blocked patterns include:**
- Tool call injections (`<tool_call>...</tool_call>`)
- Answer overrides (`<answer>...</answer>`)
- Think block manipulation
- Instruction override attempts
- Role hijacking attempts
- System tag injections

**Usage:**
```python
from security import ResponseSanitizer

# Sanitize a response
clean_response = ResponseSanitizer.sanitize(tool_response)

# Check if content is safe
if ResponseSanitizer.is_safe(content):
    process(content)
```

### 2. URLValidator

Prevents Server-Side Request Forgery (SSRF) attacks by validating URLs before making requests.

**Blocked targets include:**
- Localhost and loopback addresses
- Private IP ranges (10.x.x.x, 172.16.x.x, 192.168.x.x)
- Cloud metadata endpoints (169.254.169.254)
- Internal hostnames (*.internal, *.local)
- Dangerous ports (SSH, MySQL, Redis, etc.)
- Dangerous schemes (file://, ftp://, gopher://)

**Usage:**
```python
from security import URLValidator, SecurityError

try:
    if URLValidator.validate(url):
        fetch(url)
except SecurityError as e:
    log_security_event(e)
```

### 3. PathValidator

Prevents directory traversal attacks by restricting file access to allowed directories.

**Protection includes:**
- Directory traversal sequences (`../`)
- Sensitive file patterns (`.ssh/`, `.env`, etc.)
- Symlink following (configurable)
- Absolute path enforcement

**Usage:**
```python
from security import PathValidator, SecurityError

validator = PathValidator(['./eval_data', '/tmp/deepresearch'])

try:
    if validator.validate(file_path):
        read_file(file_path)
except SecurityError as e:
    log_security_event(e)
```

### 4. RateLimiter

Prevents resource exhaustion by limiting request rates using a token bucket algorithm.

**Features:**
- Per-key rate limiting
- Configurable burst allowance
- Automatic token replenishment
- Blocking after limit exceeded
- Thread-safe operation

**Usage:**
```python
from security import RateLimiter, SecurityError

limiter = RateLimiter(requests_per_minute=60, burst=10)

try:
    limiter.allow(user_id)
    process_request()
except SecurityError as e:
    return "Rate limit exceeded"
```

### 5. AuditLogger

Provides comprehensive audit logging for security analysis and compliance.

**Logged events include:**
- Tool executions (with timing)
- File accesses
- URL accesses
- Security events
- Rate limiting actions
- Authentication events
- Content sanitization

**Usage:**
```python
from security import AuditLogger

audit = AuditLogger(log_file='/var/log/deepresearch/audit.log')

audit.log_tool_call('visit', args, result, user_id, duration_ms=100)
audit.log_security_event('ssrf_attempt', details, severity='warning')
```

## Integration

The security module is integrated into `react_agent.py` and automatically:

1. Rate limits all tool calls per query
2. Validates URLs before the `visit` tool executes
3. Validates file paths before the `parse_file` tool executes
4. Sanitizes all tool responses to prevent prompt injection
5. Logs all operations for audit trail

## Configuration

### Default Settings

- **Rate Limit:** 60 requests per minute
- **Burst:** 10 requests
- **Block Duration:** 60 seconds
- **Allowed Directories:** `./eval_data`, `/tmp/deepresearch`

### Customization

```python
# Custom path validator
validator = PathValidator(['/custom/path'], allow_symlinks=False)

# Custom rate limiter
limiter = RateLimiter(
    requests_per_minute=120,
    burst=20,
    block_duration=30
)

# Custom audit logger
audit = AuditLogger(
    log_file='/custom/audit.log',
    log_to_stdout=True,
    max_preview_length=1000
)
```

## Testing

Run the comprehensive test suite:

```bash
cd inference
python -m unittest tests.test_security -v
```

## Security Considerations

1. **Audit Logs:** Review audit logs regularly for suspicious patterns
2. **Rate Limits:** Adjust based on expected usage patterns
3. **Allowed Paths:** Keep allowed directories list minimal
4. **URL Blocklist:** Extend with organization-specific internal endpoints
5. **Response Sanitization:** Add custom patterns for application-specific threats

## Error Handling

All security violations raise `SecurityError` with detailed information:

```python
from security import SecurityError

try:
    URLValidator.validate(malicious_url)
except SecurityError as e:
    print(f"Error: {e.message}")
    print(f"Details: {e.details}")
```

## Audit Log Format

Logs are JSON-formatted for easy parsing:

```json
{
    "timestamp": "2025-11-18T10:30:00.000000+00:00",
    "event_type": "tool_execution",
    "user_id": "query_12345",
    "severity": "info",
    "tool": "visit",
    "arguments": {"url": "https://example.com"},
    "result_preview": "Page content...",
    "duration_ms": 150.5,
    "success": true
}
```
