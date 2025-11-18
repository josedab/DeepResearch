"""URL validation for SSRF prevention."""

from urllib.parse import urlparse
import ipaddress
import socket
import re
from typing import Set, Optional

from .exceptions import SecurityError


class URLValidator:
    """Validate URLs to prevent SSRF attacks.

    Server-Side Request Forgery (SSRF) attacks occur when an attacker can
    make the server send requests to unintended locations, such as internal
    services or cloud metadata endpoints.
    """

    # Blocked hostnames and IPs
    BLOCKED_HOSTS: Set[str] = {
        'localhost',
        '127.0.0.1',
        '0.0.0.0',
        '::1',
        'metadata',
        'metadata.google.internal',
        '169.254.169.254',  # AWS/GCP metadata
        '100.100.100.200',  # Alibaba Cloud metadata
        'fd00::',  # IPv6 private
    }

    # Patterns for blocking internal hostnames
    BLOCKED_HOST_PATTERNS = [
        r'.*\.internal$',
        r'.*\.local$',
        r'.*\.localhost$',
        r'.*\.corp$',
        r'.*\.private$',
        r'10\.\d+\.\d+\.\d+',
        r'172\.(1[6-9]|2[0-9]|3[0-1])\.\d+\.\d+',
        r'192\.168\.\d+\.\d+',
    ]

    # Blocked URI schemes
    BLOCKED_SCHEMES: Set[str] = {'file', 'ftp', 'gopher', 'data', 'ldap', 'dict'}

    # Allowed URI schemes
    ALLOWED_SCHEMES: Set[str] = {'http', 'https'}

    @classmethod
    def validate(cls, url: str, resolve_dns: bool = True) -> bool:
        """Check if URL is safe to access.

        Args:
            url: URL to validate
            resolve_dns: Whether to resolve DNS and check IP (for DNS rebinding protection)

        Returns:
            True if safe, False otherwise

        Raises:
            SecurityError: If URL is clearly malicious
        """
        if not url:
            return False

        # Parse URL
        try:
            parsed = urlparse(url)
        except Exception as e:
            raise SecurityError(f"Invalid URL format: {url}", {'error': str(e)})

        # Check scheme
        scheme = parsed.scheme.lower()
        if scheme in cls.BLOCKED_SCHEMES:
            raise SecurityError(
                f"Blocked URL scheme: {scheme}",
                {'url': url, 'scheme': scheme}
            )

        if scheme not in cls.ALLOWED_SCHEMES:
            return False

        # Get hostname
        hostname = parsed.hostname
        if not hostname:
            return False

        hostname_lower = hostname.lower()

        # Check against blocked hosts
        if hostname_lower in cls.BLOCKED_HOSTS:
            raise SecurityError(
                f"Blocked host: {hostname}",
                {'url': url, 'hostname': hostname}
            )

        # Check against blocked patterns
        for pattern in cls.BLOCKED_HOST_PATTERNS:
            if re.match(pattern, hostname_lower):
                raise SecurityError(
                    f"Host matches blocked pattern: {hostname}",
                    {'url': url, 'hostname': hostname, 'pattern': pattern}
                )

        # Check if hostname is an IP address
        try:
            ip = ipaddress.ip_address(hostname)
            if cls._is_dangerous_ip(ip):
                raise SecurityError(
                    f"Blocked IP address: {hostname}",
                    {'url': url, 'ip': str(ip)}
                )
        except ValueError:
            # Not an IP address, continue with DNS resolution
            pass

        # DNS rebinding protection - resolve and check
        if resolve_dns:
            try:
                resolved_ips = socket.gethostbyname_ex(hostname)[2]
                for resolved_ip in resolved_ips:
                    ip = ipaddress.ip_address(resolved_ip)
                    if cls._is_dangerous_ip(ip):
                        raise SecurityError(
                            f"DNS resolves to blocked IP: {hostname} -> {resolved_ip}",
                            {'url': url, 'hostname': hostname, 'resolved_ip': resolved_ip}
                        )
            except socket.gaierror:
                # Can't resolve, let it fail naturally when accessed
                pass

        # Check port
        port = parsed.port
        if port is not None:
            # Block common internal service ports
            dangerous_ports = {22, 23, 25, 445, 1433, 3306, 5432, 6379, 27017}
            if port in dangerous_ports:
                raise SecurityError(
                    f"Blocked port: {port}",
                    {'url': url, 'port': port}
                )

        return True

    @classmethod
    def _is_dangerous_ip(cls, ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
        """Check if an IP address is dangerous (private, loopback, etc.).

        Args:
            ip: IP address to check

        Returns:
            True if dangerous
        """
        return (
            ip.is_private or
            ip.is_loopback or
            ip.is_reserved or
            ip.is_link_local or
            ip.is_multicast
        )

    @classmethod
    def validate_multiple(cls, urls: list, resolve_dns: bool = True) -> dict:
        """Validate multiple URLs.

        Args:
            urls: List of URLs to validate
            resolve_dns: Whether to resolve DNS

        Returns:
            Dictionary with 'valid' and 'invalid' lists
        """
        results = {'valid': [], 'invalid': []}

        for url in urls:
            try:
                if cls.validate(url, resolve_dns):
                    results['valid'].append(url)
                else:
                    results['invalid'].append({'url': url, 'reason': 'validation_failed'})
            except SecurityError as e:
                results['invalid'].append({'url': url, 'reason': str(e)})

        return results

    @classmethod
    def add_blocked_host(cls, host: str):
        """Add a host to the blocklist.

        Args:
            host: Hostname or IP to block
        """
        cls.BLOCKED_HOSTS.add(host.lower())

    @classmethod
    def add_blocked_pattern(cls, pattern: str):
        """Add a pattern to the blocklist.

        Args:
            pattern: Regex pattern to block
        """
        cls.BLOCKED_HOST_PATTERNS.append(pattern)
