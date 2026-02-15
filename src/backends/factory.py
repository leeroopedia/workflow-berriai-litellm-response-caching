"""
Cache backend factory.

Creates and configures a litellm.Cache instance based on the
provided CacheConfig. This maps our configuration model to the
appropriate LiteLLM cache backend constructor arguments.
"""

import logging
from typing import Optional

from litellm.caching.caching import Cache

from src.types.cache_types import CacheBackendType, CacheConfig

logger = logging.getLogger(__name__)


def create_cache(config: CacheConfig) -> Cache:
    """Create a LiteLLM Cache instance from a CacheConfig.

    Args:
        config: Cache configuration specifying backend type and parameters.

    Returns:
        An initialized litellm.caching.Cache instance.

    Raises:
        ValueError: If the backend type is not supported.

    Example:
        >>> from src.types import CacheConfig, CacheBackendType
        >>> cfg = CacheConfig(backend_type=CacheBackendType.LOCAL, ttl=300)
        >>> cache = create_cache(cfg)
    """
    backend = config.backend_type
    common_kwargs = {
        "ttl": config.ttl,
        "namespace": config.namespace,
    }

    if backend == CacheBackendType.LOCAL:
        logger.info("Initializing in-memory (local) cache backend")
        return Cache(type="local", **common_kwargs)

    elif backend == CacheBackendType.REDIS:
        logger.info(
            "Initializing Redis cache backend at %s:%s",
            config.redis.host,
            config.redis.port,
        )
        return Cache(
            type="redis",
            host=config.redis.host,
            port=str(config.redis.port),
            password=config.redis.password,
            **common_kwargs,
        )

    elif backend == CacheBackendType.S3:
        logger.info("Initializing S3 cache backend, bucket=%s", config.s3.bucket_name)
        return Cache(
            type="s3",
            s3_bucket_name=config.s3.bucket_name,
            s3_region_name=config.s3.region_name,
            s3_path=config.s3.path,
            s3_aws_access_key_id=config.s3.aws_access_key_id,
            s3_aws_secret_access_key=config.s3.aws_secret_access_key,
            **common_kwargs,
        )

    elif backend == CacheBackendType.DISK:
        logger.info("Initializing disk cache backend at %s", config.disk.cache_dir)
        return Cache(
            type="disk",
            disk_cache_dir=config.disk.cache_dir,
            **common_kwargs,
        )

    elif backend == CacheBackendType.REDIS_SEMANTIC:
        logger.info("Initializing Redis semantic cache backend")
        return Cache(
            type="redis-semantic",
            host=config.redis.host,
            port=str(config.redis.port),
            password=config.redis.password,
            similarity_threshold=0.8,
            **common_kwargs,
        )

    elif backend == CacheBackendType.QDRANT_SEMANTIC:
        logger.info("Initializing Qdrant semantic cache backend")
        return Cache(
            type="qdrant-semantic",
            similarity_threshold=0.8,
            **common_kwargs,
        )

    else:
        raise ValueError(f"Unsupported cache backend type: {backend}")
