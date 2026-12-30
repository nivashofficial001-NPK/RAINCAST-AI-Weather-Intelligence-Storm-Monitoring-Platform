"""Thread-safe TTL cache for server-side upstream API caching."""

import time
from dataclasses import dataclass
from threading import Lock
from typing import Any


@dataclass
class _CacheEntry:
    value: Any
    expires_at: float
    created_at: float


class TTLCache:
    """Bounded in-memory cache with per-key TTL expiration."""

    def __init__(self, max_size: int = 512):
        self._max_size = max_size
        self._store: dict[str, _CacheEntry] = {}
        self._lock = Lock()

    def get(self, key: str) -> Any | None:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            if entry.expires_at < now:
                self._store.pop(key, None)
                return None
            return entry.value

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._store) >= self._max_size and key not in self._store:
                # Evict oldest entry
                oldest_key = min(self._store, key=lambda k: self._store[k].created_at)
                self._store.pop(oldest_key, None)
            self._store[key] = _CacheEntry(
                value=value,
                expires_at=now + max(1, ttl_seconds),
                created_at=now,
            )

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def stats(self) -> dict[str, int]:
        now = time.monotonic()
        with self._lock:
            expired = [k for k, v in self._store.items() if v.expires_at < now]
            for k in expired:
                self._store.pop(k, None)
            return {"size": len(self._store), "max_size": self._max_size}


shared_cache = TTLCache(max_size=1024)
