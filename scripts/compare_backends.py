#!/usr/bin/env python3
"""
Compare cache backend performance.

Runs the same LLM completion against multiple cache backends and
reports cache key generation time, storage time, and retrieval time.
Useful for choosing the right backend for your deployment.

Usage:
    python scripts/compare_backends.py
    python scripts/compare_backends.py --model gpt-4
    python scripts/compare_backends.py --help

Note: Only tests backends that are available. Redis and S3 require
their respective services to be running / configured.

Environment Variables:
    OPENAI_API_KEY - Required for OpenAI models
"""

import argparse
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.backends.factory import create_cache
from src.cache_handler.key_generator import build_cache_key
from src.types.cache_types import CacheBackendType, CacheConfig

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
        "--model",
        type=str,
        default="gpt-3.5-turbo",
        help="Model name for cache key generation test",
    )
    return parser.parse_args()


def benchmark_backend(backend_type: CacheBackendType) -> dict:
    """Benchmark a single cache backend for key gen, set, and get."""
    config = CacheConfig(backend_type=backend_type, ttl=60)

    try:
        cache = create_cache(config)
    except Exception as e:
        return {"backend": backend_type.value, "error": str(e)}

    test_params = {
        "model": "gpt-3.5-turbo",
        "messages": [{"role": "user", "content": "Hello, world!"}],
        "temperature": 0.7,
    }

    # Key generation
    start = time.perf_counter()
    for _ in range(1000):
        key = build_cache_key(test_params)
    key_gen_ms = (time.perf_counter() - start) / 1000 * 1000

    # Set cache
    test_value = {"timestamp": time.time(), "response": '{"choices": [{"message": {"content": "test"}}]}'}
    start = time.perf_counter()
    for i in range(100):
        cache.cache.set_cache(f"bench_{i}", test_value, ttl=60)
    set_ms = (time.perf_counter() - start) / 100 * 1000

    # Get cache
    start = time.perf_counter()
    for i in range(100):
        cache.cache.get_cache(f"bench_{i}")
    get_ms = (time.perf_counter() - start) / 100 * 1000

    return {
        "backend": backend_type.value,
        "key_gen_ms": round(key_gen_ms, 4),
        "set_ms": round(set_ms, 4),
        "get_ms": round(get_ms, 4),
    }


def main() -> None:
    args = parse_args()

    logger.info("=== Cache Backend Comparison ===")
    logger.info("Testing available backends...\n")

    # Test local and disk (always available)
    backends_to_test = [
        CacheBackendType.LOCAL,
        CacheBackendType.DISK,
    ]

    results = []
    for backend in backends_to_test:
        logger.info("Testing %s backend...", backend.value)
        result = benchmark_backend(backend)
        results.append(result)

        if "error" in result:
            logger.warning("  Skipped: %s", result["error"])
        else:
            logger.info("  Key generation: %.4f ms/op", result["key_gen_ms"])
            logger.info("  Cache set:      %.4f ms/op", result["set_ms"])
            logger.info("  Cache get:      %.4f ms/op", result["get_ms"])
        print()

    # Summary table
    logger.info("=== Summary ===")
    logger.info("%-15s %12s %12s %12s", "Backend", "Key Gen", "Set", "Get")
    logger.info("-" * 55)
    for r in results:
        if "error" in r:
            logger.info("%-15s %s", r["backend"], f"ERROR: {r['error'][:30]}")
        else:
            logger.info(
                "%-15s %10.4f ms %10.4f ms %10.4f ms",
                r["backend"],
                r["key_gen_ms"],
                r["set_ms"],
                r["get_ms"],
            )


if __name__ == "__main__":
    main()
