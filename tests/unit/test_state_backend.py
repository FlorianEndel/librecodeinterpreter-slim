"""The in-process state backend is shared by every service in the process."""

import pytest
from fakeredis import FakeAsyncRedis

from src.core.pool import RedisPool


@pytest.mark.asyncio
async def test_memory_backend_is_shared(monkeypatch):
    monkeypatch.setattr("src.core.pool.settings.redis_url", None)
    a, b = RedisPool(), RedisPool()
    assert a.backend == "memory"
    assert isinstance(a.get_client(), FakeAsyncRedis)
    await a.get_client().set("shared-key", "v")
    assert await b.get_client().get("shared-key") == "v"
    await a.get_client().delete("shared-key")


def test_redis_url_selects_real_redis(monkeypatch):
    monkeypatch.setattr("src.core.pool.settings.redis_url", "redis://example:6379/0")
    pool = RedisPool()
    assert pool.backend == "redis"
    assert not isinstance(pool.get_client(), FakeAsyncRedis)
