"""
Configuration loader.

Reads a YAML configuration file and returns a CacheConfig instance
with validated settings. Supports environment variable overrides
for sensitive values like Redis passwords and S3 credentials.
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

from src.types.cache_types import (
    CacheBackendType,
    CacheConfig,
    DiskConfig,
    RedisConfig,
    S3Config,
)

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "default.yaml"


def load_config(config_path: Optional[str] = None) -> CacheConfig:
    """Load cache configuration from a YAML file.

    Environment variables override YAML values for sensitive settings:
    - CACHE_TYPE: Override cache backend type
    - REDIS_HOST, REDIS_PORT, REDIS_PASSWORD: Redis settings
    - S3_BUCKET_NAME, S3_REGION_NAME: S3 settings
    - CACHE_TTL: Override default TTL
    - CACHE_NAMESPACE: Override namespace

    Args:
        config_path: Path to YAML config file. Defaults to config/default.yaml.

    Returns:
        A validated CacheConfig instance.
    """
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    raw: Dict[str, Any] = {}

    if path.exists():
        logger.info("Loading config from %s", path)
        with open(path, "r") as f:
            raw = yaml.safe_load(f) or {}
    else:
        logger.warning("Config file not found at %s, using defaults", path)

    cache_section = raw.get("cache", {})

    # Determine backend type (env var takes precedence)
    backend_str = os.environ.get("CACHE_TYPE", cache_section.get("type", "local"))
    backend_type = CacheBackendType(backend_str)

    # TTL
    ttl = float(os.environ.get("CACHE_TTL", cache_section.get("ttl", 600)))

    # Namespace
    namespace = os.environ.get("CACHE_NAMESPACE", cache_section.get("namespace"))

    # Redis config
    redis_section = cache_section.get("redis", {})
    redis_config = RedisConfig(
        host=os.environ.get("REDIS_HOST", redis_section.get("host", "localhost")),
        port=int(os.environ.get("REDIS_PORT", redis_section.get("port", 6379))),
        password=os.environ.get("REDIS_PASSWORD", redis_section.get("password")),
    )

    # S3 config
    s3_section = cache_section.get("s3", {})
    s3_config = S3Config(
        bucket_name=os.environ.get("S3_BUCKET_NAME", s3_section.get("bucket_name")),
        region_name=os.environ.get(
            "S3_REGION_NAME", s3_section.get("region_name", "us-east-1")
        ),
        path=s3_section.get("path"),
        aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
    )

    # Disk config
    disk_section = cache_section.get("disk", {})
    disk_config = DiskConfig(
        cache_dir=disk_section.get("cache_dir", "./disk_cache"),
    )

    config = CacheConfig(
        backend_type=backend_type,
        ttl=ttl,
        namespace=namespace,
        redis=redis_config,
        s3=s3_config,
        disk=disk_config,
    )

    logger.info(
        "Cache config loaded: backend=%s, ttl=%s, namespace=%s",
        config.backend_type.value,
        config.ttl,
        config.namespace,
    )
    return config
