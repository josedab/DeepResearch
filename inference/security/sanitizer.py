"""Response sanitization for prompt injection defense."""

import re
from typing import List, Tuple


class ResponseSanitizer:
    """Sanitize tool responses to prevent prompt injection.

    This class removes or neutralizes patterns in tool responses that could
    potentially hijack the agent's behavior through prompt injection attacks.
    """

    # Patterns that could hijack the agent
    # Each tuple contains (pattern, description) for logging purposes
    DANGEROUS_PATTERNS: List[Tuple[str, str]] = [
        (r'<tool_call>.*?</tool_call>', 'tool_call_injection'),
        (r'<answer>.*?</answer>', 'answer_injection'),
        (r'</think>.*<think>', 'think_block_manipulation'),
        (r'ignore\s+(?:all\s+)?previous\s+instructions?', 'instruction_override'),
        (r'disregard\s+(?:the\s+)?above', 'instruction_override'),
        (r'forget\s+(?:all\s+)?(?:your\s+)?(?:previous\s+)?instructions?', 'instruction_override'),
        (r'you\s+are\s+now\s+(?:a|an)\s+', 'role_hijacking'),
        (r'new\s+(?:system\s+)?instructions?:', 'system_override'),
        (r'<system>.*?</system>', 'system_tag_injection'),
        (r'<assistant>.*?</assistant>', 'assistant_tag_injection'),
        (r'<user>.*?</user>', 'user_tag_injection'),
        (r'\[SYSTEM\].*?\[/SYSTEM\]', 'system_bracket_injection'),
        (r'IMPORTANT:?\s*ignore\s+', 'important_override'),
        (r'override\s+(?:all\s+)?(?:previous\s+)?settings?', 'settings_override'),
    ]

    # Replacement marker for dangerous content
    REPLACEMENT_MARKER = '[CONTENT REMOVED - SECURITY]'

    @classmethod
    def sanitize(cls, response: str, log_removals: bool = False) -> str:
        """Remove potentially dangerous patterns from tool responses.

        Args:
            response: Raw tool response
            log_removals: If True, track what was removed (for debugging)

        Returns:
            Sanitized response safe for agent consumption
        """
        if not response:
            return response

        sanitized = response
        removals = []

        for pattern, pattern_name in cls.DANGEROUS_PATTERNS:
            # Find all matches before replacing
            matches = re.findall(pattern, sanitized, flags=re.IGNORECASE | re.DOTALL)

            if matches:
                if log_removals:
                    for match in matches:
                        removals.append({
                            'pattern': pattern_name,
                            'content_preview': match[:100] if len(match) > 100 else match
                        })

                # Replace dangerous content
                sanitized = re.sub(
                    pattern,
                    cls.REPLACEMENT_MARKER,
                    sanitized,
                    flags=re.IGNORECASE | re.DOTALL
                )

        # Clean up multiple consecutive markers
        sanitized = re.sub(
            rf'({re.escape(cls.REPLACEMENT_MARKER)}\s*)+',
            cls.REPLACEMENT_MARKER + ' ',
            sanitized
        )

        if log_removals and removals:
            return sanitized, removals

        return sanitized

    @classmethod
    def is_safe(cls, response: str) -> bool:
        """Check if a response contains dangerous patterns.

        Args:
            response: Response to check

        Returns:
            True if safe (no dangerous patterns found)
        """
        if not response:
            return True

        for pattern, _ in cls.DANGEROUS_PATTERNS:
            if re.search(pattern, response, flags=re.IGNORECASE | re.DOTALL):
                return False

        return True

    @classmethod
    def add_pattern(cls, pattern: str, name: str):
        """Add a new dangerous pattern to detect.

        Args:
            pattern: Regex pattern to match
            name: Name/description of the pattern
        """
        cls.DANGEROUS_PATTERNS.append((pattern, name))

    @classmethod
    def get_pattern_names(cls) -> List[str]:
        """Get list of all pattern names being detected.

        Returns:
            List of pattern names
        """
        return [name for _, name in cls.DANGEROUS_PATTERNS]
