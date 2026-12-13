"""Resilient Redis client with health check and graceful local-dev fallback."""

from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class RedisManager:
    """Manages optional async Redis connectivity."""

    def __init__(self) -> None:
        self._client: aioredis.Redis | None = None
        self._available: bool = False

    async def connect(self) -> None:
        try:
            client = aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=1.5,
            )
            await client.ping()
            self._client = client
            self._available = True
            logger.info("Connected to Redis at %s", settings.REDIS_URL)
        except Exception as exc:
            self._client = None
            self._available = False
            logger.warning(
                "Redis unavailable (%s); continuing with DB-backed local state",
                exc,
            )

    async def disconnect(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
            self._available = False

    @property
    def is_available(self) -> bool:
        return self._available

    @property
    def client(self) -> aioredis.Redis | None:
        return self._client

    async def publish(self, channel: str, message: str) -> bool:
        if not self._available or self._client is None:
            return False
        try:
            await self._client.publish(channel, message)
            return True
        except Exception:
            return False

    async def health(self) -> dict[str, Any]:
        if self._client is None:
            return {"status": "unavailable", "mode": "local_fallback"}
        try:
            await self._client.ping()
            return {"status": "healthy", "mode": "redis"}
        except Exception as exc:
            return {"status": "degraded", "error": str(exc)}


redis_manager = RedisManager()
