"""
In-memory TTL cache for aviation bot.
Stores arbitrary values with per-entry expiration.
"""

import asyncio
import logging
import time
from typing import Any, Optional

logger = logging.getLogger(__name__)


class TTLCache:
    """
    Simple in-memory key-value cache with TTL (time-to-live) support.

    Thread-safe via asyncio.Lock.

    Attributes:
        ttl: Default TTL in seconds for cache entries.
    """

    def __init__(self, ttl: int = 3600) -> None:
        """
        Initialise the cache.

        Args:
            ttl: Default time-to-live in seconds (default: 1 hour).
        """
        self.ttl = ttl
        self._store: dict[str, tuple[Any, float]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Any]:
        """
        Retrieve a value by key. Returns None if missing or expired.

        Args:
            key: Cache key.

        Returns:
            Cached value or None.
        """
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None

            value, expires_at = entry
            if time.monotonic() > expires_at:
                del self._store[key]
                logger.debug("Cache miss (expired): %s", key)
                return None

            logger.debug("Cache hit: %s", key)
            return value

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        Store a value with TTL.

        Args:
            key: Cache key.
            value: Value to cache.
            ttl: Override TTL in seconds. Uses instance default if None.
        """
        effective_ttl = ttl if ttl is not None else self.ttl
        expires_at = time.monotonic() + effective_ttl

        async with self._lock:
            self._store[key] = (value, expires_at)
            logger.debug("Cache set: %s (ttl=%ds)", key, effective_ttl)

    async def delete(self, key: str) -> None:
        """
        Remove a key from the cache.

        Args:
            key: Cache key to delete.
        """
        async with self._lock:
            self._store.pop(key, None)

    async def clear(self) -> None:
        """Remove all entries from the cache."""
        async with self._lock:
            self._store.clear()
            logger.debug("Cache cleared")

    async def cleanup_expired(self) -> int:
        """
        Remove all expired entries.

        Returns:
            Number of entries removed.
        """
        now = time.monotonic()
        async with self._lock:
            expired_keys = [
                k for k, (_, exp) in self._store.items() if now > exp
            ]
            for key in expired_keys:
                del self._store[key]

        if expired_keys:
            logger.debug("Cache cleanup: removed %d expired entries", len(expired_keys))

        return len(expired_keys)

    def __len__(self) -> int:
        return len(self._store)


# Global cache instance shared across the application
distance_cache = TTLCache(ttl=3600)
