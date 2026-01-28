import asyncio
import time
from typing import Any, Dict, Optional, Tuple

from .base import BaseStorage


class MemoryStorage(BaseStorage):
    """In-memory storage for development and testing."""

    def __init__(self):
        self._data: Dict[str, Tuple[Any, Optional[float]]] = {}
        self._cleanup_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start background cleanup task."""
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def _cleanup_loop(self) -> None:
        """Periodically clean up expired keys."""
        while True:
            await asyncio.sleep(60)
            await self._cleanup_expired()

    async def _cleanup_expired(self) -> None:
        """Remove expired keys."""
        now = time.time()
        expired_keys = [
            key for key, (_, expires_at) in self._data.items()
            if expires_at is not None and expires_at < now
        ]
        for key in expired_keys:
            del self._data[key]

    async def get(self, key: str) -> Optional[Any]:
        """Get value by key, returns None if expired or not found."""
        if key not in self._data:
            return None

        value, expires_at = self._data[key]
        if expires_at is not None and expires_at < time.time():
            del self._data[key]
            return None

        return value

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value with optional TTL in seconds."""
        expires_at = time.time() + ttl if ttl else None
        self._data[key] = (value, expires_at)

    async def delete(self, key: str) -> None:
        """Delete value by key."""
        self._data.pop(key, None)

    async def exists(self, key: str) -> bool:
        """Check if key exists and is not expired."""
        return await self.get(key) is not None

    async def close(self) -> None:
        """Stop cleanup task and clear data."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        self._data.clear()
