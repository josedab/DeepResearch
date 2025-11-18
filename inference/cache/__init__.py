"""
Caching layer for DeepResearch.

This module provides caching functionality to reduce latency, external API calls, and costs
by caching tool results, web content, and expensive computations.
"""

from .cache_manager import CacheBackend, InMemoryCache, RedisCache, CacheManager
from .tokenizer_cache import TokenizerCache
from .cached_tools import CachedSearch, CachedVisit
from .invalidation import CacheInvalidator
from .metrics import CacheMetrics

__all__ = [
    'CacheBackend',
    'InMemoryCache',
    'RedisCache',
    'CacheManager',
    'TokenizerCache',
    'CachedSearch',
    'CachedVisit',
    'CacheInvalidator',
    'CacheMetrics',
]
