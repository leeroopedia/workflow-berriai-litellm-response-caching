#!/usr/bin/env python3
"""
Cache management utility.

Provides commands for inspecting and managing the cache:
flush all entries, check cache health, or look up specific keys.

Usage:
    python scripts/manage_cache.py flush --config config/default.yaml
    python scripts/manage_cache.py info --backend local
    python scripts/manage_cache.py --help

Environment Variables:
    REDIS_HOST, REDIS_PORT, REDIS_PASSWORD - For Redis backends
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.backends.factory import create_cache
from src.config.loader import load_config
from src.types.cache_types import CacheBackendType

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
    subparsers = parser.add_subparsers(dest="command", help="Management command")

    # flush command
    flush_parser = subparsers.add_parser("flush", help="Flush all cache entries")
    flush_parser.add_argument("--config", type=str, default=None)
    flush_parser.add_argument("--backend", type=str, default=None)

    # info command
    info_parser = subparsers.add_parser("info", help="Show cache info")
    info_parser.add_argument("--config", type=str, default=None)
    info_parser.add_argument("--backend", type=str, default=None)

    return parser.parse_args()


def cmd_flush(args: argparse.Namespace) -> None:
    """Flush all cache entries."""
    config = load_config(args.config)
    if args.backend:
        config.backend_type = CacheBackendType(args.backend)

    cache = create_cache(config)
    if hasattr(cache.cache, "flush_cache"):
        cache.cache.flush_cache()
        logger.info("Cache flushed successfully (backend=%s)", config.backend_type.value)
    else:
        logger.warning("Backend %s does not support flush", config.backend_type.value)


def cmd_info(args: argparse.Namespace) -> None:
    """Show cache information."""
    config = load_config(args.config)
    if args.backend:
        config.backend_type = CacheBackendType(args.backend)

    logger.info("Cache Configuration:")
    logger.info("  Backend:   %s", config.backend_type.value)
    logger.info("  TTL:       %s seconds", config.ttl)
    logger.info("  Namespace: %s", config.namespace or "(none)")

    if config.backend_type == CacheBackendType.REDIS:
        logger.info("  Redis Host: %s", config.redis.host)
        logger.info("  Redis Port: %s", config.redis.port)
    elif config.backend_type == CacheBackendType.S3:
        logger.info("  S3 Bucket:  %s", config.s3.bucket_name)
        logger.info("  S3 Region:  %s", config.s3.region_name)
    elif config.backend_type == CacheBackendType.DISK:
        logger.info("  Disk Dir:   %s", config.disk.cache_dir)

    # Try to initialize and report status
    try:
        cache = create_cache(config)
        logger.info("  Status:    HEALTHY (backend initialized)")
    except Exception as e:
        logger.error("  Status:    UNHEALTHY (%s)", e)


def main() -> None:
    args = parse_args()

    if args.command == "flush":
        cmd_flush(args)
    elif args.command == "info":
        cmd_info(args)
    else:
        logger.error("No command specified. Use --help for usage.")
        sys.exit(1)


if __name__ == "__main__":
    main()
