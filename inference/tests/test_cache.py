"""
Tests for the caching layer.

Run with: python -m pytest inference/tests/test_cache.py -v
"""

import pytest
import time
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cache import (
    InMemoryCache, CacheManager, CacheMetrics,
    CacheInvalidator, TokenizerCache
)


class TestInMemoryCache:
    """Tests for InMemoryCache backend."""

    def test_basic_get_set(self):
        """Test basic cache get/set operations."""
        cache = InMemoryCache()

        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

    def test_missing_key_returns_none(self):
        """Test that missing keys return None."""
        cache = InMemoryCache()

        assert cache.get("nonexistent") is None

    def test_delete(self):
        """Test cache deletion."""
        cache = InMemoryCache()

        cache.set("key1", "value1")
        cache.delete("key1")
        assert cache.get("key1") is None

    def test_clear(self):
        """Test cache clearing."""
        cache = InMemoryCache()

        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.clear()

        assert cache.size() == 0

    def test_ttl_expiration(self):
        """Test TTL-based expiration."""
        cache = InMemoryCache()

        cache.set("key1", "value1", ttl=1)
        assert cache.get("key1") == "value1"

        # Wait for expiration
        time.sleep(1.1)
        assert cache.get("key1") is None

    def test_max_size_eviction(self):
        """Test eviction when max size is reached."""
        cache = InMemoryCache(max_size=5)

        for i in range(10):
            cache.set(f"key{i}", f"value{i}")

        assert cache.size() <= 5

    def test_size_tracking(self):
        """Test size tracking."""
        cache = InMemoryCache()

        cache.set("key1", "value1")
        cache.set("key2", "value2")
        assert cache.size() == 2

        cache.delete("key1")
        assert cache.size() == 1

    def test_overwrite_existing_key(self):
        """Test overwriting an existing key."""
        cache = InMemoryCache()

        cache.set("key1", "value1")
        cache.set("key1", "value2")

        assert cache.get("key1") == "value2"
        assert cache.size() == 1

    def test_complex_values(self):
        """Test storing complex data structures."""
        cache = InMemoryCache()

        test_dict = {"key": "value", "nested": {"a": 1, "b": [1, 2, 3]}}
        test_list = [1, 2, 3, {"inner": "dict"}]

        cache.set("dict_key", test_dict)
        cache.set("list_key", test_list)

        assert cache.get("dict_key") == test_dict
        assert cache.get("list_key") == test_list


class TestCacheManager:
    """Tests for CacheManager."""

    def test_namespace_isolation(self):
        """Test that different namespaces are isolated."""
        backend = InMemoryCache()
        manager = CacheManager(backend)

        manager.set("ns1", "key", "value1")
        manager.set("ns2", "key", "value2")

        assert manager.get("ns1", "key") == "value1"
        assert manager.get("ns2", "key") == "value2"

    def test_complex_key_data(self):
        """Test complex key data hashing."""
        backend = InMemoryCache()
        manager = CacheManager(backend)

        key_data = {"query": "test", "params": [1, 2, 3]}
        manager.set("search", key_data, "result")

        assert manager.get("search", key_data) == "result"

    def test_key_consistency(self):
        """Test that key hashing is consistent."""
        backend = InMemoryCache()
        manager = CacheManager(backend)

        # Same data should produce same key
        key_data = {"a": 1, "b": 2}
        manager.set("ns", key_data, "value")

        # Access with same data in different order
        key_data_reordered = {"b": 2, "a": 1}
        assert manager.get("ns", key_data_reordered) == "value"

    def test_metrics_integration(self):
        """Test metrics tracking."""
        backend = InMemoryCache()
        metrics = CacheMetrics()
        manager = CacheManager(backend, metrics=metrics)

        manager.set("search", "query1", "result1")

        # Hit
        manager.get("search", "query1")
        # Miss
        manager.get("search", "query2")

        stats = metrics.get_stats()
        assert stats['total_hits'] == 1
        assert stats['total_misses'] == 1

    def test_delete_by_namespace(self):
        """Test deleting entries by namespace."""
        backend = InMemoryCache()
        manager = CacheManager(backend)

        manager.set("search", "query1", "result1")
        manager.delete("search", "query1")

        assert manager.get("search", "query1") is None


class TestCacheMetrics:
    """Tests for CacheMetrics."""

    def test_hit_miss_recording(self):
        """Test recording hits and misses."""
        metrics = CacheMetrics()

        metrics.record_hit("search")
        metrics.record_hit("search")
        metrics.record_miss("search")

        stats = metrics.get_stats()
        assert stats['by_namespace']['search']['hits'] == 2
        assert stats['by_namespace']['search']['misses'] == 1

    def test_hit_rate_calculation(self):
        """Test hit rate calculation."""
        metrics = CacheMetrics()

        metrics.record_hit("search")
        metrics.record_hit("search")
        metrics.record_hit("search")
        metrics.record_miss("search")

        assert metrics.get_hit_rate("search") == 0.75

    def test_overall_hit_rate(self):
        """Test overall hit rate across namespaces."""
        metrics = CacheMetrics()

        metrics.record_hit("search")
        metrics.record_hit("webpage")
        metrics.record_miss("search")
        metrics.record_miss("webpage")

        assert metrics.get_hit_rate() == 0.5

    def test_empty_hit_rate(self):
        """Test hit rate with no data."""
        metrics = CacheMetrics()

        assert metrics.get_hit_rate() == 0.0
        assert metrics.get_hit_rate("nonexistent") == 0.0

    def test_reset(self):
        """Test metrics reset."""
        metrics = CacheMetrics()

        metrics.record_hit("search")
        metrics.reset()

        stats = metrics.get_stats()
        assert stats['total_hits'] == 0
        assert stats['total_misses'] == 0


class TestCacheInvalidator:
    """Tests for CacheInvalidator."""

    def test_invalidate_url(self):
        """Test invalidating a URL."""
        backend = InMemoryCache()
        manager = CacheManager(backend)
        invalidator = CacheInvalidator(manager)

        manager.set("webpage", {"url": "http://example.com"}, "content")
        invalidator.invalidate_url("http://example.com")

        assert manager.get("webpage", {"url": "http://example.com"}) is None

    def test_invalidate_search(self):
        """Test invalidating a search query."""
        backend = InMemoryCache()
        manager = CacheManager(backend)
        invalidator = CacheInvalidator(manager)

        manager.set("search", {"query": "test"}, "results")
        invalidator.invalidate_search("test")

        assert manager.get("search", {"query": "test"}) is None

    def test_invalidate_all(self):
        """Test clearing entire cache."""
        backend = InMemoryCache()
        manager = CacheManager(backend)
        invalidator = CacheInvalidator(manager)

        manager.set("search", "query1", "results1")
        manager.set("webpage", "url1", "content1")

        invalidator.invalidate_all()

        assert manager.size() == 0

    def test_cache_size(self):
        """Test getting cache size."""
        backend = InMemoryCache()
        manager = CacheManager(backend)
        invalidator = CacheInvalidator(manager)

        manager.set("search", "query1", "results1")
        manager.set("webpage", "url1", "content1")

        assert invalidator.get_cache_size() == 2


class TestTokenizerCache:
    """Tests for TokenizerCache."""

    def test_cache_reuse(self):
        """Test that tokenizers are cached and reused."""
        # Clear any existing cache
        TokenizerCache.clear()

        # This test uses a model path that doesn't exist, so we can't actually
        # load a tokenizer, but we can test the cache logic
        assert TokenizerCache.size() == 0

    def test_clear_specific(self):
        """Test clearing a specific tokenizer."""
        TokenizerCache.clear()

        # Manually add to the cache for testing
        TokenizerCache._instances["model1"] = "tokenizer1"
        TokenizerCache._instances["model2"] = "tokenizer2"

        TokenizerCache.clear("model1")

        assert TokenizerCache.size() == 1
        assert "model1" not in TokenizerCache.list_cached()
        assert "model2" in TokenizerCache.list_cached()

    def test_clear_all(self):
        """Test clearing all tokenizers."""
        TokenizerCache._instances["model1"] = "tokenizer1"
        TokenizerCache._instances["model2"] = "tokenizer2"

        TokenizerCache.clear()

        assert TokenizerCache.size() == 0

    def test_list_cached(self):
        """Test listing cached model paths."""
        TokenizerCache.clear()

        TokenizerCache._instances["model1"] = "tokenizer1"
        TokenizerCache._instances["model2"] = "tokenizer2"

        cached = TokenizerCache.list_cached()
        assert "model1" in cached
        assert "model2" in cached


class TestIntegration:
    """Integration tests for the caching system."""

    def test_full_workflow(self):
        """Test a full caching workflow."""
        # Setup
        backend = InMemoryCache(max_size=100)
        metrics = CacheMetrics()
        manager = CacheManager(backend, metrics=metrics)
        invalidator = CacheInvalidator(manager)

        # Simulate search caching
        manager.set("search", {"query": "test query"}, "search results", ttl=3600)

        # Simulate webpage caching
        manager.set("webpage", {"url": "http://example.com"}, "page content", ttl=1800)

        # Access cached data
        assert manager.get("search", {"query": "test query"}) == "search results"
        assert manager.get("webpage", {"url": "http://example.com"}) == "page content"

        # Check metrics
        stats = metrics.get_stats()
        assert stats['total_hits'] == 2
        assert stats['overall_hit_rate'] == 1.0

        # Invalidate one entry
        invalidator.invalidate_url("http://example.com")
        assert manager.get("webpage", {"url": "http://example.com"}) is None

        # Check metrics after miss
        stats = metrics.get_stats()
        assert stats['total_misses'] == 1

    def test_cache_disabled_scenario(self):
        """Test behavior when cache would be disabled."""
        # This simulates what happens when CACHE_ENABLED=false
        # The tools would be instantiated without caching

        # Just verify the basic classes work standalone
        backend = InMemoryCache()
        assert backend.size() == 0

        manager = CacheManager(backend)
        manager.set("test", "key", "value")
        assert manager.get("test", "key") == "value"


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])
