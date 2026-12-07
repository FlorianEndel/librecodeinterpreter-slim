"""Shared Redis-compatible client.

Without REDIS_URL the API keeps sessions, file metadata and state in an
in-process store (fakeredis) shared by every service. Setting REDIS_URL
switches to a real Redis server without any other change.
"""

from typing import Optional

import redis.asyncio as redis
import structlog
from fakeredis import FakeAsyncRedis, FakeServer

from ..config import settings

logger = structlog.get_logger(__name__)

# One server instance so all clients in this process see the same data.
_MEMORY_SERVER = FakeServer()


class RedisPool:
    """Hands out the one shared async client (real Redis or in-process)."""

    def __init__(self):
        self._client: Optional[redis.Redis] = None

    @property
    def backend(self) -> str:
        return "redis" if settings.redis_url else "memory"

    def get_client(self) -> redis.Redis:
        if self._client is None:
            if settings.redis_url:
                self._client = redis.Redis.from_url(
                    settings.redis_url,
                    decode_responses=True,
                    max_connections=20,
                    socket_timeout=30.0,
                    socket_connect_timeout=5.0,
                    retry_on_timeout=True,
                )
            else:
                self._client = FakeAsyncRedis(
                    server=_MEMORY_SERVER, decode_responses=True
                )
            logger.info("State backend initialized", backend=self.backend)
        return self._client

    @property
    def pool_stats(self) -> dict:
        return {"initialized": self._client is not None, "backend": self.backend}

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
        self._client = None


redis_pool = RedisPool()
