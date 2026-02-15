"""
Cached completion handler.

Wraps litellm.completion() with cache-aware logic: generates a cache
key from the request parameters, performs a lookup, and on a miss
calls the LLM API and stores the result.

This mirrors the pattern in LiteLLM's LLMCachingHandler but provides
a simplified, standalone interface for the caching workflow.
"""

import hashlib
import json
import logging
import time
from typing import Any, Dict, List, Optional

import litellm
from litellm.caching.caching import Cache

from src.types.cache_types import CacheResult, DynamicCacheControl

logger = logging.getLogger(__name__)

# Parameters that contribute to the cache key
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


def generate_cache_key(
    namespace: Optional[str] = None,
    **kwargs: Any,
) -> str:
    """Generate a SHA-256 cache key from LLM call parameters.

    Only parameters in CACHE_KEY_PARAMS are included, ensuring that
    metadata changes do not invalidate cached responses.

    Args:
        namespace: Optional namespace prefix for environment isolation.
        **kwargs: LLM completion parameters (model, messages, etc.).

    Returns:
        A SHA-256 hex digest string, optionally prefixed with namespace.

    Example:
        >>> key = generate_cache_key(
        ...     model="gpt-3.5-turbo",
        ...     messages=[{"role": "user", "content": "Hello"}],
        ... )
        >>> len(key)
        64
    """
    key_parts = ""
    for param in CACHE_KEY_PARAMS:
        if param in kwargs and kwargs[param] is not None:
            value = kwargs[param]
            if isinstance(value, (list, dict)):
                value = json.dumps(value, sort_keys=True, default=str)
            key_parts += f"{param}: {value}"

    hash_hex = hashlib.sha256(key_parts.encode()).hexdigest()

    if namespace:
        hash_hex = f"{namespace}:{hash_hex}"

    logger.debug("Generated cache key: %s", hash_hex)
    return hash_hex


class CachedCompletionHandler:
    """Handles LLM completions with transparent caching.

    This handler wraps litellm.completion() and automatically checks
    the cache before making API calls. On cache misses, responses are
    stored for future use.

    Attributes:
        cache: The LiteLLM Cache instance to use.
        namespace: Optional namespace for cache key isolation.
        default_ttl: Default TTL for cached entries.

    Example:
        >>> import litellm
        >>> from src.backends import create_cache
        >>> from src.types import CacheConfig
        >>> handler = CachedCompletionHandler(
        ...     cache=create_cache(CacheConfig()),
        ...     namespace="dev",
        ... )
        >>> result = handler.completion(
        ...     model="gpt-3.5-turbo",
        ...     messages=[{"role": "user", "content": "Hello"}],
        ... )
        >>> print(result.cache_hit)
    """

    def __init__(
        self,
        cache: Cache,
        namespace: Optional[str] = None,
        default_ttl: Optional[float] = None,
    ) -> None:
        self.cache = cache
        self.namespace = namespace or cache.namespace
        self.default_ttl = default_ttl or cache.ttl

    def completion(
        self,
        model: str,
        messages: List[Dict[str, str]],
        cache_control: Optional[DynamicCacheControl] = None,
        **kwargs: Any,
    ) -> CacheResult:
        """Execute an LLM completion with cache support.

        Args:
            model: The model identifier (e.g., "gpt-3.5-turbo").
            messages: Chat messages in OpenAI format.
            cache_control: Optional per-request cache control overrides.
            **kwargs: Additional parameters passed to litellm.completion().

        Returns:
            CacheResult with the response text, cache hit status, and metadata.
        """
        if cache_control is None:
            cache_control = DynamicCacheControl()

        # Build cache key from request params
        cache_key = generate_cache_key(
            namespace=cache_control.namespace or self.namespace,
            model=model,
            messages=messages,
            **kwargs,
        )

        # Step 1: Cache lookup (unless no_cache is set)
        if not cache_control.no_cache:
            cached = self.cache.cache.get_cache(cache_key)
            if cached is not None:
                logger.info("Cache HIT for key %s", cache_key[:16])
                # Extract the response text from cached data
                response_text = self._extract_response_text(cached)
                return CacheResult(
                    response=response_text,
                    cache_hit=True,
                    cache_key=cache_key,
                    model=model,
                )

        # Step 2: Cache miss -- call the LLM API
        logger.info("Cache MISS for key %s -- calling LLM API", cache_key[:16])
        response = litellm.completion(
            model=model,
            messages=messages,
            **kwargs,
        )

        response_text = response.choices[0].message.content or ""
        usage_dict = None
        if hasattr(response, "usage") and response.usage is not None:
            usage_dict = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }

        # Step 3: Store in cache (unless no_store is set)
        if not cache_control.no_store:
            ttl = cache_control.ttl or self.default_ttl
            cached_data = {
                "timestamp": time.time(),
                "response": response.model_dump_json(),
            }
            ttl_kwargs = {"ttl": ttl} if ttl else {}
            self.cache.cache.set_cache(cache_key, cached_data, **ttl_kwargs)
            logger.info(
                "Stored response in cache (key=%s, ttl=%s)",
                cache_key[:16],
                ttl,
            )

        return CacheResult(
            response=response_text,
            cache_hit=False,
            cache_key=cache_key,
            model=model,
            usage=usage_dict,
        )

    def flush(self) -> None:
        """Flush all entries from the cache."""
        if hasattr(self.cache.cache, "flush_cache"):
            self.cache.cache.flush_cache()
            logger.info("Cache flushed")
        else:
            logger.warning("Cache backend does not support flush_cache()")

    def _extract_response_text(self, cached: Any) -> str:
        """Extract response text from a cached entry.

        Handles both raw dict format and timestamped cache format.
        """
        if isinstance(cached, dict) and "response" in cached:
            inner = cached["response"]
            if isinstance(inner, str):
                try:
                    parsed = json.loads(inner)
                    return (
                        parsed.get("choices", [{}])[0]
                        .get("message", {})
                        .get("content", str(inner))
                    )
                except (json.JSONDecodeError, IndexError, KeyError):
                    return str(inner)
            elif isinstance(inner, dict):
                return (
                    inner.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", str(inner))
                )
        return str(cached)
