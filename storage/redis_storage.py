import json
from typing import Any, Optional

import redis.asyncio as redis

from .base import BaseStorage


class RedisStorage(BaseStorage):
    """Redis storage for production use."""

    def __init__(self, url: str):
        self._url = url
        self._client: Optional[redis.Redis] = None

    async def connect(self) -> None:
        """Establish connection to Redis."""
        self._client = redis.from_url(self._url, decode_responses=True)
        await self._client.ping()

    def _ensure_connected(self) -> redis.Redis:
        """Ensure client is connected."""
        if self._client is None:
            raise RuntimeError("Redis client not connected. Call connect() first.")
        return self._client

    async def get(self, key: str) -> Optional[Any]:
        """Get value by key."""
        client = self._ensure_connected()
        value = await client.get(key)
        if value is None:
            return None
        return json.loads(value)

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value with optional TTL in seconds."""
        client = self._ensure_connected()
        serialized = json.dumps(value, ensure_ascii=False)
        if ttl:
            await client.setex(key, ttl, serialized)
        else:
            await client.set(key, serialized)

    async def delete(self, key: str) -> None:
        """Delete value by key."""
        client = self._ensure_connected()
        await client.delete(key)

    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        client = self._ensure_connected()
        return await client.exists(key) > 0

    async def close(self) -> None:
        """Close Redis connection."""
        if self._client:
            await self._client.close()
            self._client = None
