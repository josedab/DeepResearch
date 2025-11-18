"""
Cached versions of DeepResearch tools.

This module provides cached wrappers for Search and Visit tools that
reduce API calls by caching results.
"""

import os
import sys
from typing import List, Union, Optional

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tool_search import Search
from tool_visit import Visit
from .cache_manager import CacheManager


class CachedSearch(Search):
    """Search tool with caching support.

    Caches search results to avoid redundant API calls for the same queries.
    """

    def __init__(self, cache: CacheManager, cfg: Optional[dict] = None,
                 ttl: int = 3600):
        """Initialize the cached search tool.

        Args:
            cache: The cache manager instance.
            cfg: Optional configuration dictionary.
            ttl: Cache time-to-live in seconds (default 1 hour).
        """
        super().__init__(cfg)
        self.cache = cache
        self.ttl = ttl

    def search_with_serp(self, query: str) -> str:
        """Search with caching.

        Args:
            query: The search query.

        Returns:
            Search results string.
        """
        # Check cache first
        cached = self.cache.get('search', {'query': query})
        if cached:
            print(f"[CachedSearch] Cache hit for query: {query[:50]}...")
            return cached

        # Cache miss - perform actual search
        print(f"[CachedSearch] Cache miss for query: {query[:50]}...")
        result = self.google_search_with_serp(query)

        # Cache successful results
        if result and not result.startswith("Google search Timeout"):
            self.cache.set('search', {'query': query}, result, self.ttl)

        return result

    def call(self, params: Union[str, dict], **kwargs) -> str:
        """Execute the search tool with caching.

        Args:
            params: Tool parameters containing 'query' field.
            **kwargs: Additional keyword arguments.

        Returns:
            Search results as a string.
        """
        try:
            query = params["query"]
        except (KeyError, TypeError):
            return "[Search] Invalid request format: Input must be a JSON object containing 'query' field"

        if isinstance(query, str):
            response = self.search_with_serp(query)
        else:
            # Multiple queries
            assert isinstance(query, List)
            responses = []
            for q in query:
                responses.append(self.search_with_serp(q))
            response = "\n=======\n".join(responses)

        return response


class CachedVisit(Visit):
    """Visit tool with caching support.

    Caches webpage content to avoid re-fetching pages, while still
    allowing different goals to be processed.
    """

    def __init__(self, cache: CacheManager, cfg: Optional[dict] = None,
                 ttl: int = 1800):
        """Initialize the cached visit tool.

        Args:
            cache: The cache manager instance.
            cfg: Optional configuration dictionary.
            ttl: Cache time-to-live in seconds (default 30 minutes).
        """
        super().__init__()
        self.cache = cache
        self.ttl = ttl

    def html_readpage_jina(self, url: str) -> str:
        """Fetch webpage content with caching.

        Caches the raw HTML content so it doesn't need to be re-fetched
        for different goals on the same page.

        Args:
            url: The URL to fetch.

        Returns:
            The webpage content.
        """
        # Check cache first
        cached = self.cache.get('webpage', {'url': url})
        if cached:
            print(f"[CachedVisit] Cache hit for URL: {url[:60]}...")
            return cached

        # Cache miss - fetch the page
        print(f"[CachedVisit] Cache miss for URL: {url[:60]}...")
        content = super().html_readpage_jina(url)

        # Cache successful fetches
        if (content and
            not content.startswith("[visit] Failed") and
            content != "[visit] Empty content." and
            not content.startswith("[document_parser]")):
            self.cache.set('webpage', {'url': url}, content, self.ttl)

        return content

    def readpage_jina(self, url: str, goal: str) -> str:
        """Read and summarize webpage content.

        The raw content is cached, but summarization is always performed
        as different goals may require different information.

        Args:
            url: The URL to read.
            goal: The goal/purpose of reading the page.

        Returns:
            The summarized webpage content.
        """
        # Use the parent's readpage_jina which will call our cached html_readpage_jina
        return super().readpage_jina(url, goal)


def create_cached_tools(cache: CacheManager, search_ttl: int = 3600,
                        webpage_ttl: int = 1800):
    """Factory function to create cached tool instances.

    Args:
        cache: The cache manager instance.
        search_ttl: TTL for search cache in seconds.
        webpage_ttl: TTL for webpage cache in seconds.

    Returns:
        Tuple of (CachedSearch, CachedVisit) instances.
    """
    return (
        CachedSearch(cache, ttl=search_ttl),
        CachedVisit(cache, ttl=webpage_ttl)
    )
