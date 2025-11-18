"""File path validation for directory traversal prevention."""

import os
from typing import List, Optional

from .exceptions import SecurityError


class PathValidator:
    """Validate file paths to prevent directory traversal attacks.

    Directory traversal attacks use sequences like '../' to access files
    outside the intended directory structure.
    """

    # Dangerous path patterns
    DANGEROUS_PATTERNS = [
        '..',
        '~',
        '$',
        '%',
    ]

    # Sensitive file patterns to block
    SENSITIVE_PATTERNS = [
        '/etc/passwd',
        '/etc/shadow',
        '/etc/hosts',
        '.ssh/',
        '.aws/',
        '.env',
        'credentials',
        'secrets',
        'private',
        '.git/config',
        '.gitconfig',
    ]

    def __init__(self, allowed_dirs: List[str], allow_symlinks: bool = False):
        """Initialize with allowed directories.

        Args:
            allowed_dirs: List of absolute paths that can be accessed
            allow_symlinks: Whether to allow symlinks (security risk)
        """
        self.allowed_dirs = [os.path.abspath(d) for d in allowed_dirs]
        self.allow_symlinks = allow_symlinks

    def validate(self, path: str) -> bool:
        """Check if path is within allowed directories.

        Args:
            path: File path to validate

        Returns:
            True if path is allowed

        Raises:
            SecurityError: If path attempts traversal or accesses sensitive files
        """
        if not path:
            return False

        # Check for obviously dangerous patterns in raw path
        for pattern in self.DANGEROUS_PATTERNS:
            if pattern in path:
                raise SecurityError(
                    f"Dangerous pattern in path: {pattern}",
                    {'path': path, 'pattern': pattern}
                )

        # Resolve to absolute path
        try:
            if self.allow_symlinks:
                abs_path = os.path.abspath(path)
            else:
                # Resolve symlinks to get real path
                abs_path = os.path.realpath(path)
        except Exception as e:
            raise SecurityError(
                f"Invalid path: {path}",
                {'path': path, 'error': str(e)}
            )

        # Check for sensitive file patterns
        path_lower = abs_path.lower()
        for sensitive in self.SENSITIVE_PATTERNS:
            if sensitive in path_lower:
                raise SecurityError(
                    f"Access to sensitive file blocked: {sensitive}",
                    {'path': path, 'pattern': sensitive}
                )

        # Check against allowed directories
        for allowed in self.allowed_dirs:
            # Ensure path is under allowed directory
            # Use os.path.commonpath to properly check containment
            try:
                common = os.path.commonpath([abs_path, allowed])
                if common == allowed:
                    return True
            except ValueError:
                # Different drives on Windows
                continue

        raise SecurityError(
            f"Path not in allowed directories: {path}",
            {'path': path, 'resolved': abs_path, 'allowed': self.allowed_dirs}
        )

    def sanitize(self, path: str) -> str:
        """Remove traversal sequences from path.

        Args:
            path: Raw path

        Returns:
            Sanitized path with traversal sequences removed

        Note:
            This is a best-effort sanitization. Always use validate()
            after sanitizing for security-critical operations.
        """
        if not path:
            return path

        sanitized = path

        # Remove traversal sequences
        sanitized = sanitized.replace('..', '')

        # Normalize multiple slashes
        while '//' in sanitized:
            sanitized = sanitized.replace('//', '/')
        while '\\\\' in sanitized:
            sanitized = sanitized.replace('\\\\', '\\')

        # Remove null bytes
        sanitized = sanitized.replace('\x00', '')

        # Normalize path
        sanitized = os.path.normpath(sanitized)

        # Remove leading slashes if they would escape the base directory
        if sanitized.startswith('/') and not any(
            sanitized.startswith(allowed) for allowed in self.allowed_dirs
        ):
            sanitized = sanitized.lstrip('/')

        return sanitized

    def add_allowed_dir(self, directory: str):
        """Add a directory to the allowed list.

        Args:
            directory: Directory path to allow
        """
        abs_dir = os.path.abspath(directory)
        if abs_dir not in self.allowed_dirs:
            self.allowed_dirs.append(abs_dir)

    def remove_allowed_dir(self, directory: str):
        """Remove a directory from the allowed list.

        Args:
            directory: Directory path to remove
        """
        abs_dir = os.path.abspath(directory)
        if abs_dir in self.allowed_dirs:
            self.allowed_dirs.remove(abs_dir)

    def is_subpath(self, child: str, parent: str) -> bool:
        """Check if child path is under parent path.

        Args:
            child: Potential child path
            parent: Parent directory path

        Returns:
            True if child is under parent
        """
        child_abs = os.path.realpath(child)
        parent_abs = os.path.realpath(parent)

        try:
            common = os.path.commonpath([child_abs, parent_abs])
            return common == parent_abs
        except ValueError:
            return False

    def get_allowed_dirs(self) -> List[str]:
        """Get the list of allowed directories.

        Returns:
            List of allowed directory paths
        """
        return self.allowed_dirs.copy()
