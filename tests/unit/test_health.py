"""Sandbox pool health: warming up, empty, failing; /health 503."""

from types import SimpleNamespace

import pytest

from src.api.health import basic_health_check
from src.services.health import HealthCheckService, HealthStatus


def _pool(warmed_up, failures, available):
    stats = SimpleNamespace(
        available_count=available, total_acquisitions=0, pool_hits=0, pool_misses=0
    )
    return SimpleNamespace(
        warmed_up=warmed_up,
        warmup_failures=failures,
        failing=failures >= 3,
        get_stats=lambda: {"py": stats},
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "warmed_up,failures,available,status",
    [
        (False, 0, 0, HealthStatus.HEALTHY),  # still warming up
        (True, 0, 1, HealthStatus.HEALTHY),
        (True, 0, 0, HealthStatus.DEGRADED),  # all handed out
        (False, 3, 0, HealthStatus.UNHEALTHY),  # cannot start sandboxes
    ],
)
async def test_sandbox_pool_status(warmed_up, failures, available, status):
    service = HealthCheckService()
    service.set_sandbox_pool(_pool(warmed_up, failures, available))
    assert (await service.check_sandbox_pool()).status == status


@pytest.mark.asyncio
async def test_basic_health_503_when_sandboxes_fail(monkeypatch):
    from src.api import health

    monkeypatch.setattr(health.health_service, "_sandbox_pool", _pool(False, 3, 0))
    response = await basic_health_check()
    assert response.status_code == 503

    monkeypatch.setattr(health.health_service, "_sandbox_pool", _pool(True, 0, 1))
    body = await basic_health_check()
    assert body["status"] == "healthy"
    assert body["service"] == "librecodeinterpreter-slim"
