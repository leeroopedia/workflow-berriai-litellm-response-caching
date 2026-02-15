"""Tests for cache key generation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.cache_handler.key_generator import build_cache_key, keys_match


def test_deterministic_key_generation():
    """Same parameters should produce the same cache key."""
    params = {
        "model": "gpt-3.5-turbo",
        "messages": [{"role": "user", "content": "Hello"}],
        "temperature": 0.7,
    }
    key1 = build_cache_key(params)
    key2 = build_cache_key(params)
    assert key1 == key2


def test_different_params_produce_different_keys():
    """Different parameters should produce different cache keys."""
    params1 = {
        "model": "gpt-3.5-turbo",
        "messages": [{"role": "user", "content": "Hello"}],
    }
    params2 = {
        "model": "gpt-3.5-turbo",
        "messages": [{"role": "user", "content": "Goodbye"}],
    }
    key1 = build_cache_key(params1)
    key2 = build_cache_key(params2)
    assert key1 != key2


def test_namespace_prefix():
    """Namespace should be prepended to the key."""
    params = {"model": "gpt-3.5-turbo", "messages": []}
    key_no_ns = build_cache_key(params)
    key_with_ns = build_cache_key(params, namespace="prod")
    assert key_with_ns.startswith("prod:")
    assert key_with_ns.endswith(key_no_ns)


def test_key_is_sha256():
    """Key should be a valid 64-character hex SHA-256 digest."""
    params = {"model": "gpt-4", "messages": [{"role": "user", "content": "test"}]}
    key = build_cache_key(params)
    assert len(key) == 64
    assert all(c in "0123456789abcdef" for c in key)


def test_keys_match_ignores_namespace():
    """keys_match should compare hash portions only."""
    params = {"model": "test", "messages": []}
    key1 = build_cache_key(params, namespace="ns1")
    key2 = build_cache_key(params, namespace="ns2")
    assert keys_match(key1, key2)


def test_keys_match_different_keys():
    """keys_match should return False for different hashes."""
    params1 = {"model": "model-a", "messages": []}
    params2 = {"model": "model-b", "messages": []}
    key1 = build_cache_key(params1)
    key2 = build_cache_key(params2)
    assert not keys_match(key1, key2)


def test_custom_key():
    """Custom key should be hashed as-is."""
    key = build_cache_key({}, custom_key="my-custom-key")
    assert len(key) == 64


def test_irrelevant_params_ignored():
    """Parameters not in CACHE_KEY_PARAMS should not affect the key."""
    params1 = {"model": "gpt-3.5-turbo", "messages": [], "metadata": {"user": "a"}}
    params2 = {"model": "gpt-3.5-turbo", "messages": [], "metadata": {"user": "b"}}
    key1 = build_cache_key(params1)
    key2 = build_cache_key(params2)
    assert key1 == key2


if __name__ == "__main__":
    test_deterministic_key_generation()
    test_different_params_produce_different_keys()
    test_namespace_prefix()
    test_key_is_sha256()
    test_keys_match_ignores_namespace()
    test_keys_match_different_keys()
    test_custom_key()
    test_irrelevant_params_ignored()
    print("All tests passed!")
