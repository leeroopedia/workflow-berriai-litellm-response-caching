"""Tests for configuration loading."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml

from src.config.loader import load_config
from src.types.cache_types import CacheBackendType


def test_load_default_config():
    """Loading with defaults should return a valid CacheConfig."""
    config = load_config()
    assert config.backend_type == CacheBackendType.LOCAL
    assert config.ttl == 600.0


def test_load_custom_yaml():
    """Loading a custom YAML should apply those values."""
    custom = {
        "cache": {
            "type": "disk",
            "ttl": 120,
            "namespace": "test-ns",
            "disk": {"cache_dir": "/tmp/test_cache"},
        }
    }
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(custom, f)
        f.flush()
        config = load_config(f.name)

    assert config.backend_type == CacheBackendType.DISK
    assert config.ttl == 120.0
    assert config.namespace == "test-ns"
    assert config.disk.cache_dir == "/tmp/test_cache"
    os.unlink(f.name)


def test_env_var_override():
    """Environment variables should override YAML values."""
    os.environ["CACHE_TYPE"] = "redis"
    os.environ["CACHE_TTL"] = "30"
    os.environ["REDIS_HOST"] = "myredis.example.com"
    os.environ["REDIS_PORT"] = "6380"

    try:
        config = load_config()
        assert config.backend_type == CacheBackendType.REDIS
        assert config.ttl == 30.0
        assert config.redis.host == "myredis.example.com"
        assert config.redis.port == 6380
    finally:
        del os.environ["CACHE_TYPE"]
        del os.environ["CACHE_TTL"]
        del os.environ["REDIS_HOST"]
        del os.environ["REDIS_PORT"]


def test_missing_config_file_uses_defaults():
    """A nonexistent config path should fall back to defaults."""
    config = load_config("/tmp/nonexistent_config_12345.yaml")
    assert config.backend_type == CacheBackendType.LOCAL


if __name__ == "__main__":
    test_load_default_config()
    test_load_custom_yaml()
    test_env_var_override()
    test_missing_config_file_uses_defaults()
    print("All tests passed!")
