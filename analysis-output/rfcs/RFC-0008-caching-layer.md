# RFC-0008: Caching Layer

**Status:** Draft
**Author:** Analysis Team
**Created:** 2025-11-18
**Analysis Commit SHA:** `d4ace7f898bdb1349ea34df1585bd271bea3ab92`

## Summary

Implement a caching layer for tool results, web content, and expensive computations to reduce latency, external API calls, and costs.

## Motivation

DeepResearch makes many redundant calls:
- Same search queries across multiple rollouts
- Re-fetching webpages visited in the same session
- Re-parsing the same files
- Re-loading tokenizer every round

Caching can significantly reduce these redundancies.

## Detailed Design

### Cache Architecture

```python
# cache/cache_manager.py
from abc import ABC, abstractmethod
from typing import Any, Optional
import hashlib
import json
import time

class CacheBackend(ABC):
    """Abstract cache backend."""

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        pass

    @abstractmethod
    def set(self, key: str, value: Any, ttl: int = 3600):
        pass

    @abstractmethod
    def delete(self, key: str):
        pass


class InMemoryCache(CacheBackend):
    """Simple in-memory cache with TTL."""

    def __init__(self, max_size: int = 10000):
        self.cache = {}
        self.max_size = max_size

    def get(self, key: str) -> Optional[Any]:
        if key not in self.cache:
            return None

        value, expiry = self.cache[key]
        if expiry and time.time() > expiry:
            del self.cache[key]
            return None

        return value

    def set(self, key: str, value: Any, ttl: int = 3600):
        if len(self.cache) >= self.max_size:
            self._evict()

        expiry = time.time() + ttl if ttl else None
        self.cache[key] = (value, expiry)

    def delete(self, key: str):
        self.cache.pop(key, None)

    def _evict(self):
        """Evict oldest entries."""
        now = time.time()
        # Remove expired
        expired = [k for k, (_, exp) in self.cache.items() if exp and now > exp]
        for k in expired:
            del self.cache[k]

        # If still full, remove oldest 10%
        if len(self.cache) >= self.max_size:
            to_remove = list(self.cache.keys())[:self.max_size // 10]
            for k in to_remove:
                del self.cache[k]


class RedisCache(CacheBackend):
    """Redis-backed cache for distributed deployments."""

    def __init__(self, host: str = 'localhost', port: int = 6379, prefix: str = 'dr:'):
        import redis
        self.client = redis.Redis(host=host, port=port)
        self.prefix = prefix

    def get(self, key: str) -> Optional[Any]:
        value = self.client.get(self.prefix + key)
        if value:
            return json.loads(value)
        return None

    def set(self, key: str, value: Any, ttl: int = 3600):
        self.client.setex(
            self.prefix + key,
            ttl,
            json.dumps(value)
        )

    def delete(self, key: str):
        self.client.delete(self.prefix + key)


class CacheManager:
    """Unified cache manager with namespace support."""

    def __init__(self, backend: CacheBackend):
        self.backend = backend

    def _make_key(self, namespace: str, key_data: Any) -> str:
        """Create cache key from namespace and data."""
        key_str = json.dumps(key_data, sort_keys=True)
        key_hash = hashlib.md5(key_str.encode()).hexdigest()
        return f"{namespace}:{key_hash}"

    def get(self, namespace: str, key_data: Any) -> Optional[Any]:
        key = self._make_key(namespace, key_data)
        return self.backend.get(key)

    def set(self, namespace: str, key_data: Any, value: Any, ttl: int = 3600):
        key = self._make_key(namespace, key_data)
        self.backend.set(key, value, ttl)

    def delete(self, namespace: str, key_data: Any):
        key = self._make_key(namespace, key_data)
        self.backend.delete(key)
```

### Cached Tools

```python
# cache/cached_tools.py
from cache.cache_manager import CacheManager

class CachedSearch(Search):
    """Search with caching."""

    def __init__(self, cache: CacheManager, cfg=None):
        super().__init__(cfg)
        self.cache = cache
        self.ttl = 3600  # 1 hour

    def call(self, params, **kwargs):
        query = params.get('query', [])
        if isinstance(query, str):
            query = [query]

        # Check cache for each query
        results = []
        uncached_queries = []

        for q in query:
            cached = self.cache.get('search', {'query': q})
            if cached:
                results.append(cached)
            else:
                uncached_queries.append(q)

        # Fetch uncached
        if uncached_queries:
            for q in uncached_queries:
                result = self.search_with_serp(q)
                self.cache.set('search', {'query': q}, result, self.ttl)
                results.append(result)

        return "\n=======\n".join(results)


class CachedVisit(Visit):
    """Visit with caching."""

    def __init__(self, cache: CacheManager, cfg=None):
        super().__init__(cfg)
        self.cache = cache
        self.ttl = 1800  # 30 minutes

    def readpage_jina(self, url: str, goal: str) -> str:
        # Cache by URL only (goal doesn't affect page content)
        cached = self.cache.get('webpage', {'url': url})

        if cached:
            # Re-summarize for new goal
            content = cached
        else:
            content = self.html_readpage_jina(url)
            if content and not content.startswith("[visit]"):
                self.cache.set('webpage', {'url': url}, content, self.ttl)

        # Summarize (potentially cache summaries too)
        return self._summarize(content, url, goal)
```

### Tokenizer Caching

```python
# cache/tokenizer_cache.py
from transformers import AutoTokenizer

class TokenizerCache:
    """Cache tokenizer instances."""

    _instances = {}

    @classmethod
    def get(cls, model_path: str) -> AutoTokenizer:
        if model_path not in cls._instances:
            cls._instances[model_path] = AutoTokenizer.from_pretrained(model_path)
        return cls._instances[model_path]


# Usage in react_agent.py
def count_tokens(self, messages):
    tokenizer = TokenizerCache.get(self.llm_local_path)
    full_prompt = tokenizer.apply_chat_template(messages, tokenize=False)
    tokens = tokenizer(full_prompt, return_tensors="pt")
    return len(tokens["input_ids"][0])
```

### Integration

```python
# react_agent.py
from cache.cache_manager import CacheManager, InMemoryCache
from cache.cached_tools import CachedSearch, CachedVisit
from cache.tokenizer_cache import TokenizerCache

# Initialize cache
cache_backend = InMemoryCache(max_size=10000)
cache = CacheManager(cache_backend)

# Create cached tools
TOOL_CLASS = [
    FileParser(),
    Scholar(),
    CachedVisit(cache),
    CachedSearch(cache),
    PythonInterpreter(),
]
```

### Cache Invalidation

```python
# cache/invalidation.py

class CacheInvalidator:
    """Manage cache invalidation."""

    def __init__(self, cache: CacheManager):
        self.cache = cache

    def invalidate_url(self, url: str):
        """Invalidate cached webpage."""
        self.cache.delete('webpage', {'url': url})

    def invalidate_search(self, query: str):
        """Invalidate cached search."""
        self.cache.delete('search', {'query': query})

    def invalidate_all(self, namespace: str):
        """Invalidate all entries in namespace."""
        # For in-memory, iterate and delete
        # For Redis, use pattern delete
        pass

    def invalidate_expired(self):
        """Clean up expired entries."""
        # Backend handles TTL, but can force cleanup
        pass
```

### Metrics

```python
# Add to metrics.py
CACHE_HITS = Counter(
    'deepresearch_cache_hits_total',
    'Cache hits',
    ['namespace']
)

CACHE_MISSES = Counter(
    'deepresearch_cache_misses_total',
    'Cache misses',
    ['namespace']
)

# In CacheManager
def get(self, namespace: str, key_data: Any) -> Optional[Any]:
    result = self.backend.get(self._make_key(namespace, key_data))
    if result:
        CACHE_HITS.labels(namespace=namespace).inc()
    else:
        CACHE_MISSES.labels(namespace=namespace).inc()
    return result
```

## Example Usage

### Configuration

```python
# config.py
@dataclass
class CacheConfig:
    enabled: bool = True
    backend: str = 'memory'  # or 'redis'
    redis_host: str = 'localhost'
    redis_port: int = 6379
    search_ttl: int = 3600
    webpage_ttl: int = 1800
    max_size: int = 10000
```

### With Redis

```python
from cache.cache_manager import RedisCache, CacheManager

backend = RedisCache(host='redis.local', port=6379)
cache = CacheManager(backend)
```

## Implementation Plan

### Week 1
- [ ] Implement cache backends
- [ ] Implement CacheManager
- [ ] Add TokenizerCache

### Week 2
- [ ] Wrap tools with caching
- [ ] Add metrics
- [ ] Add invalidation

## Backwards Compatibility

Caching is transparent to the agent. Can be disabled via configuration.

## Alternatives Considered

1. **HTTP caching**: Only for web requests
2. **LRU only**: No TTL support
3. **No caching**: Higher latency, more API calls

## Risks

1. **Stale data**: Mitigated by TTL
2. **Memory pressure**: Limited by max_size
3. **Cache poisoning**: Validate before caching

## Success Criteria

- [ ] Cache hit rate > 30%
- [ ] API costs reduced by 25%
- [ ] Latency reduced for repeated queries
- [ ] Memory usage under control

## Effort Estimation

**Total: 5 dev-days**
- Cache infrastructure: 2 days
- Tool wrappers: 2 days
- Metrics and testing: 1 day

---

*This RFC reduces costs and improves performance for common patterns.*
