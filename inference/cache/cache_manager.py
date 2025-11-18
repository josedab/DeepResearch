"""
Cache backend implementations and unified cache manager.

This module provides the core caching infrastructure with support for both
in-memory and Redis backends.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional
import hashlib
import json
import time


class CacheBackend(ABC):
    """Abstract cache backend interface."""

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value from the cache.

        Args:
            key: The cache key to retrieve.

        Returns:
            The cached value if found and not expired, None otherwise.
        """
        pass

    @abstractmethod
    def set(self, key: str, value: Any, ttl: int = 3600):
        """Store a value in the cache.

        Args:
            key: The cache key.
            value: The value to store.
            ttl: Time-to-live in seconds (default 1 hour).
        """
        pass

    @abstractmethod
    def delete(self, key: str):
        """Remove a value from the cache.

        Args:
            key: The cache key to delete.
        """
        pass

    @abstractmethod
    def clear(self):
        """Clear all entries from the cache."""
        pass

    @abstractmethod
    def size(self) -> int:
        """Return the number of entries in the cache."""
        pass


class InMemoryCache(CacheBackend):
    """Simple in-memory cache with TTL support and LRU-like eviction."""

    def __init__(self, max_size: int = 10000):
        """Initialize the in-memory cache.

        Args:
            max_size: Maximum number of entries to store.
        """
        self.cache = {}
        self.max_size = max_size
        self._access_times = {}

    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value from the cache."""
        if key not in self.cache:
            return None

        value, expiry = self.cache[key]
        if expiry and time.time() > expiry:
            del self.cache[key]
            if key in self._access_times:
                del self._access_times[key]
            return None

        # Update access time for LRU-like behavior
        self._access_times[key] = time.time()
        return value

    def set(self, key: str, value: Any, ttl: int = 3600):
        """Store a value in the cache."""
        if len(self.cache) >= self.max_size and key not in self.cache:
            self._evict()

        expiry = time.time() + ttl if ttl else None
        self.cache[key] = (value, expiry)
        self._access_times[key] = time.time()

    def delete(self, key: str):
        """Remove a value from the cache."""
        self.cache.pop(key, None)
        self._access_times.pop(key, None)

    def clear(self):
        """Clear all entries from the cache."""
        self.cache.clear()
        self._access_times.clear()

    def size(self) -> int:
        """Return the number of entries in the cache."""
        return len(self.cache)

    def _evict(self):
        """Evict entries to make room for new ones."""
        now = time.time()

        # First, remove expired entries
        expired = [k for k, (_, exp) in self.cache.items() if exp and now > exp]
        for k in expired:
            del self.cache[k]
            self._access_times.pop(k, None)

        # If still full, remove oldest accessed entries (LRU-like)
        if len(self.cache) >= self.max_size:
            # Sort by access time and remove oldest 10%
            sorted_keys = sorted(self._access_times.keys(), key=lambda k: self._access_times[k])
            to_remove = sorted_keys[:max(1, self.max_size // 10)]
            for k in to_remove:
                self.cache.pop(k, None)
                self._access_times.pop(k, None)


class RedisCache(CacheBackend):
    """Redis-backed cache for distributed deployments."""

    def __init__(self, host: str = 'localhost', port: int = 6379,
                 db: int = 0, prefix: str = 'dr:', password: Optional[str] = None):
        """Initialize the Redis cache.

        Args:
            host: Redis server hostname.
            port: Redis server port.
            db: Redis database number.
            prefix: Key prefix for namespacing.
            password: Redis authentication password.
        """
        try:
            import redis
            self.client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=False
            )
            # Test connection
            self.client.ping()
        except ImportError:
            raise ImportError("Redis package not installed. Install with: pip install redis")
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Redis at {host}:{port}: {e}")

        self.prefix = prefix

    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value from Redis."""
        value = self.client.get(self.prefix + key)
        if value:
            try:
                return json.loads(value.decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError):
                return None
        return None

    def set(self, key: str, value: Any, ttl: int = 3600):
        """Store a value in Redis with expiration."""
        try:
            serialized = json.dumps(value)
            if ttl:
                self.client.setex(self.prefix + key, ttl, serialized)
            else:
                self.client.set(self.prefix + key, serialized)
        except (TypeError, json.JSONEncodeError) as e:
            print(f"[Cache] Failed to serialize value for key {key}: {e}")

    def delete(self, key: str):
        """Remove a value from Redis."""
        self.client.delete(self.prefix + key)

    def clear(self):
        """Clear all entries with our prefix from Redis."""
        cursor = 0
        while True:
            cursor, keys = self.client.scan(cursor, match=f"{self.prefix}*", count=100)
            if keys:
                self.client.delete(*keys)
            if cursor == 0:
                break

    def size(self) -> int:
        """Return approximate number of entries with our prefix."""
        cursor = 0
        count = 0
        while True:
            cursor, keys = self.client.scan(cursor, match=f"{self.prefix}*", count=100)
            count += len(keys)
            if cursor == 0:
                break
        return count


class CacheManager:
    """Unified cache manager with namespace support and metrics integration."""

    def __init__(self, backend: CacheBackend, metrics=None):
        """Initialize the cache manager.

        Args:
            backend: The cache backend to use.
            metrics: Optional CacheMetrics instance for tracking hit/miss rates.
        """
        self.backend = backend
        self.metrics = metrics

    def _make_key(self, namespace: str, key_data: Any) -> str:
        """Create a cache key from namespace and data.

        Args:
            namespace: The cache namespace (e.g., 'search', 'webpage').
            key_data: The data to create a key from (will be JSON serialized).

        Returns:
            A hashed key string.
        """
        try:
            key_str = json.dumps(key_data, sort_keys=True)
        except (TypeError, ValueError):
            # Fallback for non-serializable data
            key_str = str(key_data)
        key_hash = hashlib.md5(key_str.encode()).hexdigest()
        return f"{namespace}:{key_hash}"

    def get(self, namespace: str, key_data: Any) -> Optional[Any]:
        """Retrieve a value from the cache.

        Args:
            namespace: The cache namespace.
            key_data: The key data.

        Returns:
            The cached value if found, None otherwise.
        """
        key = self._make_key(namespace, key_data)
        result = self.backend.get(key)

        # Track metrics
        if self.metrics:
            if result is not None:
                self.metrics.record_hit(namespace)
            else:
                self.metrics.record_miss(namespace)

        return result

    def set(self, namespace: str, key_data: Any, value: Any, ttl: int = 3600):
        """Store a value in the cache.

        Args:
            namespace: The cache namespace.
            key_data: The key data.
            value: The value to store.
            ttl: Time-to-live in seconds.
        """
        key = self._make_key(namespace, key_data)
        self.backend.set(key, value, ttl)

    def delete(self, namespace: str, key_data: Any):
        """Delete a value from the cache.

        Args:
            namespace: The cache namespace.
            key_data: The key data.
        """
        key = self._make_key(namespace, key_data)
        self.backend.delete(key)

    def clear(self):
        """Clear all entries from the cache."""
        self.backend.clear()

    def size(self) -> int:
        """Return the number of entries in the cache."""
        return self.backend.size()
