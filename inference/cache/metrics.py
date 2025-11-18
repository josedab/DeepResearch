"""
Cache metrics tracking for monitoring cache performance.

This module provides simple metrics tracking for cache hit/miss rates
that can be used for monitoring and optimization.
"""

import time
from typing import Dict
from collections import defaultdict


class CacheMetrics:
    """Track cache hit/miss metrics by namespace."""

    def __init__(self):
        """Initialize metrics tracking."""
        self._hits = defaultdict(int)
        self._misses = defaultdict(int)
        self._start_time = time.time()

    def record_hit(self, namespace: str):
        """Record a cache hit.

        Args:
            namespace: The cache namespace.
        """
        self._hits[namespace] += 1

    def record_miss(self, namespace: str):
        """Record a cache miss.

        Args:
            namespace: The cache namespace.
        """
        self._misses[namespace] += 1

    def get_hit_rate(self, namespace: str = None) -> float:
        """Get the cache hit rate.

        Args:
            namespace: Optional namespace to get hit rate for.
                      If None, returns overall hit rate.

        Returns:
            Hit rate as a float between 0 and 1.
        """
        if namespace:
            hits = self._hits[namespace]
            misses = self._misses[namespace]
        else:
            hits = sum(self._hits.values())
            misses = sum(self._misses.values())

        total = hits + misses
        return hits / total if total > 0 else 0.0

    def get_stats(self) -> Dict:
        """Get all cache statistics.

        Returns:
            Dictionary with cache statistics.
        """
        all_namespaces = set(self._hits.keys()) | set(self._misses.keys())
        uptime = time.time() - self._start_time

        stats = {
            'uptime_seconds': uptime,
            'total_hits': sum(self._hits.values()),
            'total_misses': sum(self._misses.values()),
            'overall_hit_rate': self.get_hit_rate(),
            'by_namespace': {}
        }

        for ns in all_namespaces:
            hits = self._hits[ns]
            misses = self._misses[ns]
            total = hits + misses
            stats['by_namespace'][ns] = {
                'hits': hits,
                'misses': misses,
                'total': total,
                'hit_rate': hits / total if total > 0 else 0.0
            }

        return stats

    def reset(self):
        """Reset all metrics."""
        self._hits.clear()
        self._misses.clear()
        self._start_time = time.time()

    def __str__(self) -> str:
        """Return a string representation of current metrics."""
        stats = self.get_stats()
        lines = [
            f"Cache Metrics (uptime: {stats['uptime_seconds']:.1f}s)",
            f"  Overall hit rate: {stats['overall_hit_rate']:.1%}",
            f"  Total: {stats['total_hits']} hits, {stats['total_misses']} misses"
        ]

        for ns, ns_stats in stats['by_namespace'].items():
            lines.append(
                f"  {ns}: {ns_stats['hit_rate']:.1%} "
                f"({ns_stats['hits']}/{ns_stats['total']})"
            )

        return "\n".join(lines)
