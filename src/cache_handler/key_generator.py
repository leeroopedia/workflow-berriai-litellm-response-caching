"""
Standalone cache key generation utilities.

Provides functions for generating deterministic cache keys from
LLM API call parameters, matching the approach used in
litellm.caching.caching.Cache.get_cache_key().
"""

import hashlib
import json
from typing import Any, Dict, List, Optional


CACHE_KEY_PARAMS = [
    "model",
    "messages",
    "temperature",
    "max_tokens",
    "top_p",
    "frequency_penalty",
    "presence_penalty",
    "stop",
    "tools",
    "tool_choice",
    "response_format",
    "seed",
]


def build_cache_key(
    params: Dict[str, Any],
    namespace: Optional[str] = None,
    custom_key: Optional[str] = None,
) -> str:
    """Build a SHA-256 cache key from LLM call parameters.

    Args:
        params: Dictionary of LLM API parameters.
        namespace: Optional namespace prefix.
        custom_key: If provided, use this as the raw key (still hashed).

    Returns:
        SHA-256 hex digest, optionally prefixed with namespace.
    """
    if custom_key is not None:
        raw = custom_key
    else:
        parts = []
        for param in CACHE_KEY_PARAMS:
            if param in params and params[param] is not None:
                value = params[param]
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, sort_keys=True, default=str)
                parts.append(f"{param}: {value}")
        raw = "".join(parts)

    hash_hex = hashlib.sha256(raw.encode()).hexdigest()

    if namespace:
        return f"{namespace}:{hash_hex}"
    return hash_hex


def keys_match(key1: str, key2: str) -> bool:
    """Check if two cache keys match (ignoring namespace prefix).

    Args:
        key1: First cache key.
        key2: Second cache key.

    Returns:
        True if the hash portions of both keys are identical.
    """
    hash1 = key1.split(":")[-1] if ":" in key1 else key1
    hash2 = key2.split(":")[-1] if ":" in key2 else key2
    return hash1 == hash2
