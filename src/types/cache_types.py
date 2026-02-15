"""
Cache type definitions.

Defines enums for cache backend types, configuration models,
and response structures used throughout the caching workflow.
"""

from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


class CacheBackendType(str, Enum):
    """Supported cache backend types.

    Maps to LiteLLM's LiteLLMCacheType enum values.
    """

    LOCAL = "local"
    REDIS = "redis"
    REDIS_SEMANTIC = "redis-semantic"
    S3 = "s3"
    DISK = "disk"
    QDRANT_SEMANTIC = "qdrant-semantic"


SUPPORTED_CALL_TYPES = [
    "completion",
    "acompletion",
    "embedding",
    "aembedding",
    "atranscription",
    "transcription",
    "atext_completion",
    "text_completion",
    "arerank",
    "rerank",
]


class RedisConfig(BaseModel):
    """Redis connection configuration."""

    host: str = "localhost"
    port: int = 6379
    password: Optional[str] = None


class S3Config(BaseModel):
    """S3 bucket configuration."""

    bucket_name: Optional[str] = None
    region_name: str = "us-east-1"
    path: Optional[str] = None
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None


class DiskConfig(BaseModel):
    """Disk cache configuration."""

    cache_dir: str = "./disk_cache"


class CacheConfig(BaseModel):
    """Complete cache configuration model.

    Attributes:
        backend_type: Which cache backend to use.
        ttl: Default time-to-live in seconds for cached entries.
        namespace: Optional prefix for cache keys to isolate environments.
        redis: Redis-specific connection settings.
        s3: S3-specific bucket settings.
        disk: Disk cache directory settings.
    """

    backend_type: CacheBackendType = CacheBackendType.LOCAL
    ttl: Optional[float] = 600.0
    namespace: Optional[str] = None
    redis: RedisConfig = Field(default_factory=RedisConfig)
    s3: S3Config = Field(default_factory=S3Config)
    disk: DiskConfig = Field(default_factory=DiskConfig)


class DynamicCacheControl(BaseModel):
    """Per-request cache control parameters.

    These can be passed alongside LLM API calls to override
    default caching behavior on a per-request basis.

    Attributes:
        ttl: Cache this response for N seconds.
        namespace: Override the cache namespace for this request.
        s_maxage: Maximum age of a cached response to accept (seconds).
        no_cache: Skip cache lookup; always call the LLM API.
        no_store: Do not store the response in cache.
    """

    ttl: Optional[int] = None
    namespace: Optional[str] = None
    s_maxage: Optional[int] = None
    no_cache: bool = False
    no_store: bool = False


class CacheResult(BaseModel):
    """Result of a cache-aware LLM call.

    Attributes:
        response: The LLM response content (text).
        cache_hit: Whether the response came from cache.
        cache_key: The SHA-256 cache key used for lookup.
        model: The model used for the completion.
        usage: Token usage statistics from the response.
    """

    response: str
    cache_hit: bool
    cache_key: Optional[str] = None
    model: Optional[str] = None
    usage: Optional[Dict[str, Any]] = None
