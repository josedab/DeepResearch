"""Security-related exceptions for DeepResearch."""


class SecurityError(Exception):
    """Raised when a security violation is detected.

    This exception is raised when:
    - URL validation fails (potential SSRF)
    - Path validation fails (potential directory traversal)
    - Rate limit is exceeded
    - Other security violations occur
    """

    def __init__(self, message: str, details: dict = None):
        """Initialize SecurityError.

        Args:
            message: Human-readable error message
            details: Optional dictionary with additional context
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def __str__(self):
        if self.details:
            return f"{self.message} - Details: {self.details}"
        return self.message
