"""Rate limiting for request throttling."""

from collections import defaultdict
import time
import threading
from typing import Dict, Optional

from .exceptions import SecurityError


class RateLimiter:
    """Rate limit requests by key (user, IP, etc.).

    Uses token bucket algorithm for smooth rate limiting with burst allowance.
    """

    def __init__(
        self,
        requests_per_minute: int = 60,
        burst: int = 10,
        block_duration: int = 60
    ):
        """Initialize rate limiter.

        Args:
            requests_per_minute: Sustained rate limit
            burst: Maximum burst allowance (bucket size)
            block_duration: How long to block after exceeding limit (seconds)
        """
        self.rate = requests_per_minute / 60.0  # Tokens per second
        self.burst = burst
        self.block_duration = block_duration

        # Token bucket state
        self.tokens: Dict[str, float] = defaultdict(lambda: burst)
        self.last_update: Dict[str, float] = defaultdict(time.time)

        # Blocking state
        self.blocked_until: Dict[str, float] = {}

        # Statistics
        self.request_count: Dict[str, int] = defaultdict(int)
        self.rejected_count: Dict[str, int] = defaultdict(int)

        self.lock = threading.Lock()

    def allow(self, key: str) -> bool:
        """Check if request is allowed.

        Args:
            key: Identifier for rate limiting (user ID, IP, etc.)

        Returns:
            True if request is allowed

        Raises:
            SecurityError: If key is blocked due to excessive requests
        """
        with self.lock:
            now = time.time()

            # Check if blocked
            if key in self.blocked_until:
                if now < self.blocked_until[key]:
                    remaining = int(self.blocked_until[key] - now)
                    self.rejected_count[key] += 1
                    raise SecurityError(
                        f"Rate limit exceeded. Blocked for {remaining} more seconds.",
                        {'key': key, 'blocked_until': self.blocked_until[key]}
                    )
                else:
                    # Block expired
                    del self.blocked_until[key]

            # Calculate elapsed time
            elapsed = now - self.last_update[key]

            # Replenish tokens
            self.tokens[key] = min(
                self.burst,
                self.tokens[key] + elapsed * self.rate
            )
            self.last_update[key] = now

            # Check if we have tokens
            if self.tokens[key] >= 1:
                self.tokens[key] -= 1
                self.request_count[key] += 1
                return True

            # No tokens available - block the key
            self.blocked_until[key] = now + self.block_duration
            self.rejected_count[key] += 1

            raise SecurityError(
                f"Rate limit exceeded for {key}. Blocked for {self.block_duration} seconds.",
                {'key': key, 'block_duration': self.block_duration}
            )

    def check(self, key: str) -> Dict[str, float]:
        """Check current rate limit status without consuming tokens.

        Args:
            key: Identifier to check

        Returns:
            Dictionary with current status
        """
        with self.lock:
            now = time.time()
            elapsed = now - self.last_update[key]

            # Calculate current tokens without updating
            current_tokens = min(
                self.burst,
                self.tokens[key] + elapsed * self.rate
            )

            return {
                'tokens_available': current_tokens,
                'max_tokens': self.burst,
                'rate_per_second': self.rate,
                'is_blocked': key in self.blocked_until and now < self.blocked_until[key],
                'blocked_until': self.blocked_until.get(key),
                'total_requests': self.request_count[key],
                'total_rejected': self.rejected_count[key],
            }

    def reset(self, key: str):
        """Reset rate limit for a key.

        Args:
            key: Identifier to reset
        """
        with self.lock:
            self.tokens[key] = self.burst
            self.last_update[key] = time.time()
            if key in self.blocked_until:
                del self.blocked_until[key]

    def reset_all(self):
        """Reset rate limits for all keys."""
        with self.lock:
            self.tokens.clear()
            self.last_update.clear()
            self.blocked_until.clear()
            # Keep statistics

    def get_stats(self, key: Optional[str] = None) -> Dict:
        """Get rate limiting statistics.

        Args:
            key: Specific key to get stats for, or None for all

        Returns:
            Statistics dictionary
        """
        with self.lock:
            if key:
                return {
                    'key': key,
                    'total_requests': self.request_count[key],
                    'total_rejected': self.rejected_count[key],
                    'is_blocked': key in self.blocked_until,
                }
            else:
                return {
                    'total_keys': len(self.request_count),
                    'total_requests': sum(self.request_count.values()),
                    'total_rejected': sum(self.rejected_count.values()),
                    'currently_blocked': len(self.blocked_until),
                }

    def configure(
        self,
        requests_per_minute: Optional[int] = None,
        burst: Optional[int] = None,
        block_duration: Optional[int] = None
    ):
        """Update rate limiter configuration.

        Args:
            requests_per_minute: New rate limit
            burst: New burst size
            block_duration: New block duration
        """
        with self.lock:
            if requests_per_minute is not None:
                self.rate = requests_per_minute / 60.0

            if burst is not None:
                self.burst = burst
                # Update existing token buckets
                for key in self.tokens:
                    self.tokens[key] = min(self.tokens[key], burst)

            if block_duration is not None:
                self.block_duration = block_duration


class MultiTierRateLimiter:
    """Rate limiter with multiple tiers (e.g., per-user and global)."""

    def __init__(self):
        """Initialize multi-tier rate limiter."""
        self.tiers: Dict[str, RateLimiter] = {}

    def add_tier(
        self,
        name: str,
        requests_per_minute: int,
        burst: int = 10,
        block_duration: int = 60
    ):
        """Add a rate limiting tier.

        Args:
            name: Tier name (e.g., 'user', 'global')
            requests_per_minute: Rate limit for this tier
            burst: Burst size for this tier
            block_duration: Block duration for this tier
        """
        self.tiers[name] = RateLimiter(
            requests_per_minute=requests_per_minute,
            burst=burst,
            block_duration=block_duration
        )

    def allow(self, keys: Dict[str, str]) -> bool:
        """Check if request is allowed across all tiers.

        Args:
            keys: Dictionary mapping tier names to keys

        Returns:
            True if allowed by all tiers

        Raises:
            SecurityError: If any tier blocks the request
        """
        for tier_name, key in keys.items():
            if tier_name in self.tiers:
                self.tiers[tier_name].allow(key)

        return True

    def reset_tier(self, tier_name: str, key: str):
        """Reset a specific tier for a key.

        Args:
            tier_name: Tier to reset
            key: Key to reset
        """
        if tier_name in self.tiers:
            self.tiers[tier_name].reset(key)
