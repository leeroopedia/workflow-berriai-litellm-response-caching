#!/usr/bin/env python3
"""
Run an LLM completion with caching enabled.

Demonstrates the core caching workflow: initialize a cache backend,
send a completion request, and observe cache hits on repeated calls.

Usage:
    python scripts/run_cached_completion.py --config config/default.yaml
    python scripts/run_cached_completion.py --backend redis --redis-host localhost
    python scripts/run_cached_completion.py --prompt "Explain caching in one sentence"
    python scripts/run_cached_completion.py --help

Environment Variables:
    OPENAI_API_KEY  - Required for OpenAI models
    ANTHROPIC_API_KEY - Required for Anthropic models
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.backends.factory import create_cache
from src.cache_handler.handler import CachedCompletionHandler
from src.config.loader import load_config
from src.types.cache_types import CacheBackendType, CacheConfig, RedisConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to YAML config file (default: config/default.yaml)",
    )
    parser.add_argument(
        "--backend",
        type=str,
        choices=["local", "redis", "s3", "disk"],
        default=None,
        help="Cache backend type (overrides config file)",
    )
    parser.add_argument(
        "--redis-host",
        type=str,
        default=None,
        help="Redis host (overrides config file)",
    )
    parser.add_argument(
        "--redis-port",
        type=int,
        default=None,
        help="Redis port (overrides config file)",
    )
    parser.add_argument(
        "--ttl",
        type=float,
        default=None,
        help="Cache TTL in seconds (overrides config file)",
    )
    parser.add_argument(
        "--namespace",
        type=str,
        default=None,
        help="Cache namespace for key isolation",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="LLM model to use (default: from config or gpt-3.5-turbo)",
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default="What is LLM response caching and why is it useful? Answer in 2 sentences.",
        help="Prompt to send to the LLM",
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=2,
        help="Number of times to send the same prompt (to demonstrate cache hits)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Load configuration
    config = load_config(args.config)

    # Apply CLI overrides
    if args.backend:
        config.backend_type = CacheBackendType(args.backend)
    if args.redis_host:
        config.redis.host = args.redis_host
    if args.redis_port:
        config.redis.port = args.redis_port
    if args.ttl:
        config.ttl = args.ttl
    if args.namespace:
        config.namespace = args.namespace

    # Read LLM config
    model = args.model or "gpt-3.5-turbo"

    logger.info("=== LiteLLM Response Caching Demo ===")
    logger.info("Backend: %s", config.backend_type.value)
    logger.info("TTL: %s seconds", config.ttl)
    logger.info("Namespace: %s", config.namespace or "(none)")
    logger.info("Model: %s", model)

    # Step 1: Initialize cache backend
    logger.info("--- Step 1: Initializing cache backend ---")
    cache = create_cache(config)

    # Step 2: Create cached completion handler
    handler = CachedCompletionHandler(
        cache=cache,
        namespace=config.namespace,
        default_ttl=config.ttl,
    )

    messages = [{"role": "user", "content": args.prompt}]

    # Step 3: Run completions (repeat to show cache behavior)
    for i in range(1, args.repeat + 1):
        logger.info("--- Call %d/%d ---", i, args.repeat)
        result = handler.completion(model=model, messages=messages)

        logger.info("Cache hit: %s", result.cache_hit)
        logger.info("Response: %s", result.response[:200])
        if result.usage:
            logger.info("Usage: %s", result.usage)
        logger.info("Cache key: %s", result.cache_key)
        print()

    logger.info("=== Demo complete ===")


if __name__ == "__main__":
    main()
