# LiteLLM Response Caching

> Cache LLM API responses across multiple backends to cut costs, reduce latency, and eliminate redundant API calls.

## Overview

### What is this?

This workflow demonstrates how to use [LiteLLM](https://github.com/BerriAI/litellm)'s response caching system to store and reuse LLM API responses. Instead of paying for the same completion twice, repeated or identical prompts are served instantly from a cache layer -- whether that's in-memory, Redis, S3, or disk.

### Why use this?

Every duplicate LLM API call costs money and adds latency. In applications with predictable query patterns -- chatbots with common questions, development/testing loops, batch processing with repeated prompts -- caching can reduce API spend by 30-80% while making responses near-instant on cache hits.

### When to use this?

Use this workflow when:
- Your application sends the same or similar prompts repeatedly
- You want to reduce LLM API costs in development or production
- You need sub-millisecond response times for previously-seen queries
- You're building a system that benefits from deterministic responses to identical inputs

**Example use cases:**
- Customer support bots that handle common questions
- CI/CD pipelines that test LLM outputs with fixed prompts
- RAG systems where the same context chunks produce repeated queries
- Rate-limited environments where caching prevents throttling

---

## Quick Start

### Prerequisites

- Python 3.10+
- An LLM API key (e.g., `OPENAI_API_KEY`)
- Redis (optional, for distributed caching)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-berriai-litellm-response-caching.git
cd workflow-berriai-litellm-response-caching
pip install -r requirements.txt
```

### Basic Usage

```bash
# Set your API key
export OPENAI_API_KEY="sk-..."

# Run a cached completion (sends prompt twice to show cache hit)
python scripts/run_cached_completion.py

# Use Redis backend instead of in-memory
python scripts/run_cached_completion.py --backend redis --redis-host localhost

# Custom prompt
python scripts/run_cached_completion.py --prompt "What is Python?" --repeat 3
```

---

## Project Structure

```
workflow-berriai-litellm-response-caching/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Default cache and LLM settings
├── src/
│   ├── __init__.py
│   ├── types/
│   │   ├── __init__.py
│   │   └── cache_types.py        # Enums, config models, result types
│   ├── backends/
│   │   ├── __init__.py
│   │   └── factory.py            # Cache backend factory (local/redis/s3/disk)
│   ├── cache_handler/
│   │   ├── __init__.py
│   │   ├── handler.py            # Core: cache-aware completion handler
│   │   └── key_generator.py      # SHA-256 cache key generation
│   └── config/
│       ├── __init__.py
│       └── loader.py             # YAML + env var config loading
├── scripts/
│   ├── run_cached_completion.py   # Main entry point: run cached completions
│   ├── compare_backends.py        # Benchmark local vs. disk backends
│   └── manage_cache.py            # Flush cache, view config info
└── tests/
    ├── __init__.py
    ├── test_key_generator.py      # Cache key generation tests
    └── test_config_loader.py      # Config loading tests
```

**Why this structure?** This is a middleware/infrastructure workflow, not an ML training pipeline. The code is organized by responsibility: `types/` for data models, `backends/` for cache instantiation, `cache_handler/` for the core caching logic, and `config/` for settings management. Scripts provide clear entry points for common operations.

---

## Configuration

Settings can be defined in `config/default.yaml` and overridden via environment variables or CLI flags.

### Key Parameters

| Parameter | Description | Default | Env Var |
|-----------|-------------|---------|---------|
| `cache.type` | Cache backend (`local`, `redis`, `s3`, `disk`) | `local` | `CACHE_TYPE` |
| `cache.ttl` | Time-to-live for cached entries (seconds) | `600` | `CACHE_TTL` |
| `cache.namespace` | Key prefix for environment isolation | `null` | `CACHE_NAMESPACE` |
| `cache.redis.host` | Redis server hostname | `localhost` | `REDIS_HOST` |
| `cache.redis.port` | Redis server port | `6379` | `REDIS_PORT` |
| `cache.redis.password` | Redis auth password | `null` | `REDIS_PASSWORD` |
| `cache.s3.bucket_name` | S3 bucket for cache storage | `null` | `S3_BUCKET_NAME` |
| `cache.disk.cache_dir` | Directory for disk-based cache | `./disk_cache` | -- |

### Example Custom Config

```yaml
cache:
  type: "redis"
  ttl: 3600
  namespace: "production"
  redis:
    host: "redis.example.com"
    port: 6379
    password: "secret"

llm:
  model: "gpt-4"
  temperature: 0.0
```

---

## Detailed Usage

### Step-by-Step: How Caching Works

This workflow follows 5 steps, matching LiteLLM's internal caching architecture:

#### 1. Cache Backend Selection

Choose a backend based on your requirements:

| Backend | Best For | Persistence | Distributed |
|---------|----------|-------------|-------------|
| `local` | Development, single-process apps | No | No |
| `redis` | Production, multi-instance | Yes | Yes |
| `s3` | Archival, cross-region | Yes | Yes |
| `disk` | Local persistence without Redis | Yes | No |

#### 2. Cache Initialization

```python
from src.backends import create_cache
from src.types import CacheConfig, CacheBackendType

config = CacheConfig(
    backend_type=CacheBackendType.REDIS,
    ttl=3600,
    namespace="my-app",
)
cache = create_cache(config)
```

#### 3. Cache Key Generation

Keys are SHA-256 hashes of the request parameters (model, messages, temperature, etc.):

```python
from src.cache_handler.key_generator import build_cache_key

key = build_cache_key({
    "model": "gpt-3.5-turbo",
    "messages": [{"role": "user", "content": "Hello"}],
    "temperature": 0.7,
})
# Returns: "a1b2c3d4e5f6..." (64-char hex)
```

#### 4. Cache-Aware Completion

```python
from src.cache_handler import CachedCompletionHandler

handler = CachedCompletionHandler(cache=cache, namespace="my-app")

# First call: cache MISS, calls the LLM API
result = handler.completion(
    model="gpt-3.5-turbo",
    messages=[{"role": "user", "content": "Hello"}],
)
print(result.cache_hit)  # False

# Second call: cache HIT, returns instantly
result = handler.completion(
    model="gpt-3.5-turbo",
    messages=[{"role": "user", "content": "Hello"}],
)
print(result.cache_hit)  # True
```

#### 5. Cache Management

```bash
# Flush all entries
python scripts/manage_cache.py flush

# Show cache config and status
python scripts/manage_cache.py info
```

### Per-Request Cache Control

Override caching behavior on individual requests:

```python
from src.types.cache_types import DynamicCacheControl

# Skip cache for this request
result = handler.completion(
    model="gpt-3.5-turbo",
    messages=[{"role": "user", "content": "Hello"}],
    cache_control=DynamicCacheControl(no_cache=True),
)

# Cache with a custom TTL
result = handler.completion(
    model="gpt-3.5-turbo",
    messages=[{"role": "user", "content": "Hello"}],
    cache_control=DynamicCacheControl(ttl=60),
)

# Don't store this response
result = handler.completion(
    model="gpt-3.5-turbo",
    messages=[{"role": "user", "content": "Hello"}],
    cache_control=DynamicCacheControl(no_store=True),
)
```

### Using with LiteLLM Directly

You can also use LiteLLM's built-in caching without this wrapper:

```python
import litellm
from litellm.caching.caching import Cache

# Enable caching globally
litellm.cache = Cache(type="local", ttl=600)

# All subsequent calls are cached automatically
response = litellm.completion(
    model="gpt-3.5-turbo",
    messages=[{"role": "user", "content": "Hello"}],
)
```

---

## Development

### Running Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_key_generator.py -v

# Run tests directly
python tests/test_key_generator.py
```

### Benchmarking Backends

```bash
python scripts/compare_backends.py
```

---

## References

- [LiteLLM GitHub Repository](https://github.com/BerriAI/litellm)
- [LiteLLM Caching Documentation](https://docs.litellm.ai/docs/caching)
- [LiteLLM Proxy Caching Guide](https://docs.litellm.ai/docs/proxy/caching)
- Source implementation: `litellm/caching/caching.py`, `litellm/caching/caching_handler.py`

---

## License

MIT
