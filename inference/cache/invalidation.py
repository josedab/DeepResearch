"""
Cache invalidation utilities.

This module provides tools for invalidating cached entries when
data becomes stale or needs to be refreshed.
"""

from typing import List, Optional
from .cache_manager import CacheManager


class CacheInvalidator:
    """Manage cache invalidation across namespaces."""

    def __init__(self, cache: CacheManager):
        """Initialize the cache invalidator.

        Args:
            cache: The cache manager instance.
        """
        self.cache = cache

    def invalidate_url(self, url: str):
        """Invalidate cached webpage content.

        Args:
            url: The URL to invalidate.
        """
        self.cache.delete('webpage', {'url': url})
        print(f"[CacheInvalidator] Invalidated webpage cache for: {url}")

    def invalidate_urls(self, urls: List[str]):
        """Invalidate multiple cached webpages.

        Args:
            urls: List of URLs to invalidate.
        """
        for url in urls:
            self.invalidate_url(url)

    def invalidate_search(self, query: str):
        """Invalidate cached search results.

        Args:
            query: The search query to invalidate.
        """
        self.cache.delete('search', {'query': query})
        print(f"[CacheInvalidator] Invalidated search cache for: {query}")

    def invalidate_searches(self, queries: List[str]):
        """Invalidate multiple cached searches.

        Args:
            queries: List of queries to invalidate.
        """
        for query in queries:
            self.invalidate_search(query)

    def invalidate_all(self):
        """Clear the entire cache.

        Use with caution - this removes all cached data.
        """
        self.cache.clear()
        print("[CacheInvalidator] Cleared entire cache")

    def get_cache_size(self) -> int:
        """Get the current cache size.

        Returns:
            Number of entries in the cache.
        """
        return self.cache.size()
