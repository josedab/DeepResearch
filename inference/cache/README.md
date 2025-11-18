# Caching Layer for DeepResearch

This module provides a caching layer to reduce latency, external API calls, and costs by caching tool results, web content, and expensive computations.

## Features

- **Multiple Backends**: In-memory cache (default) and Redis for distributed deployments
- **TTL Support**: Time-to-live expiration for cached entries
- **Namespace Isolation**: Separate cache spaces for different data types
- **Metrics Tracking**: Monitor cache hit/miss rates
- **Tokenizer Caching**: Avoid reloading tokenizers repeatedly

## Configuration

Set these environment variables in your `.env` file:

```bash
# Enable/disable caching (default: true)
CACHE_ENABLED=true

# Cache backend: 'memory' or 'redis' (default: memory)
CACHE_BACKEND=memory

# Maximum cache size for in-memory backend (default: 10000)
CACHE_MAX_SIZE=10000

# TTL for search results in seconds (default: 3600 = 1 hour)
CACHE_SEARCH_TTL=3600

# TTL for webpage content in seconds (default: 1800 = 30 minutes)
CACHE_WEBPAGE_TTL=1800

# Redis configuration (only needed if CACHE_BACKEND=redis)
CACHE_REDIS_HOST=localhost
CACHE_REDIS_PORT=6379
CACHE_REDIS_DB=0
CACHE_REDIS_PASSWORD=
```

## Usage

### Automatic Integration

The caching layer is automatically integrated into `react_agent.py`. When `CACHE_ENABLED=true`, the Search and Visit tools are replaced with their cached versions.

### Manual Usage

```python
from cache import (
    CacheManager, InMemoryCache, RedisCache,
    CachedSearch, CachedVisit, CacheMetrics
)

# Create cache with in-memory backend
backend = InMemoryCache(max_size=10000)
metrics = CacheMetrics()
cache = CacheManager(backend, metrics=metrics)

# Create cached tools
search = CachedSearch(cache, ttl=3600)
visit = CachedVisit(cache, ttl=1800)

# Use tools normally
result = search.call({"query": "test query"})

# Check metrics
print(metrics.get_stats())
```

### Using Redis Backend

```python
from cache import RedisCache, CacheManager

backend = RedisCache(
    host='localhost',
    port=6379,
    db=0,
    password='your-password'
)
cache = CacheManager(backend)
```

### Cache Invalidation

```python
from cache import CacheInvalidator

invalidator = CacheInvalidator(cache)

# Invalidate specific entries
invalidator.invalidate_url("http://example.com")
invalidator.invalidate_search("test query")

# Clear all cache
invalidator.invalidate_all()
```

### Tokenizer Caching

```python
from cache import TokenizerCache

# Get tokenizer (loads only once, then cached)
tokenizer = TokenizerCache.get("model/path")

# Clear cache
TokenizerCache.clear()
```

## Architecture

### Components

- **CacheBackend**: Abstract base class for cache backends
- **InMemoryCache**: In-memory cache with LRU-like eviction
- **RedisCache**: Redis-backed cache for distributed use
- **CacheManager**: Unified interface with namespace support
- **CacheMetrics**: Hit/miss rate tracking
- **CachedSearch**: Search tool with caching
- **CachedVisit**: Visit tool with caching
- **CacheInvalidator**: Cache invalidation utilities
- **TokenizerCache**: Singleton cache for HuggingFace tokenizers

### Cache Keys

Cache keys are created by hashing the namespace and key data:

```python
# Search cache key structure
{'query': 'search term'}

# Webpage cache key structure
{'url': 'http://example.com'}
```

### TTL Strategy

- **Search results**: 1 hour (queries may become stale)
- **Webpage content**: 30 minutes (pages may update)
- Adjust via `CACHE_SEARCH_TTL` and `CACHE_WEBPAGE_TTL`

## Testing

Run the test suite:

```bash
cd /home/user/DeepResearch
python -m pytest inference/tests/test_cache.py -v
```

## Performance Benefits

- **Reduced API calls**: Cached search results avoid redundant Serper API calls
- **Faster page access**: Cached webpage content avoids re-fetching
- **Lower latency**: In-memory cache provides microsecond access times
- **Memory efficiency**: LRU eviction keeps memory usage bounded
- **Tokenizer reuse**: Avoid slow tokenizer initialization on each call

## Monitoring

Check cache performance:

```python
from react_agent import cache_metrics

if cache_metrics:
    print(cache_metrics)
    # Output:
    # Cache Metrics (uptime: 3600.0s)
    #   Overall hit rate: 45.2%
    #   Total: 452 hits, 548 misses
    #   search: 60.0% (300/500)
    #   webpage: 30.4% (152/500)
```

## Troubleshooting

### Cache not working

1. Check `CACHE_ENABLED=true` in your `.env`
2. Verify the imports are working in `react_agent.py`
3. Check logs for cache initialization messages

### Redis connection failed

1. Ensure Redis server is running
2. Verify host/port configuration
3. Check password if authentication is enabled
4. The system will fall back to in-memory cache on failure

### High memory usage

1. Reduce `CACHE_MAX_SIZE`
2. Lower TTL values to expire entries faster
3. Monitor with `cache_manager.size()`

## Future Improvements

- Disk-based cache backend for persistence
- Cache warming on startup
- Distributed cache invalidation
- Cache compression for large values
