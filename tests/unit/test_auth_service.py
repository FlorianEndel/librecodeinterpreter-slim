"""Single API key check and failure throttling."""

from unittest.mock import patch

import pytest
from fakeredis import FakeAsyncRedis

from src.services.auth import MAX_FAILURES_PER_HOUR, AuthenticationService

KEY = "k" * 40


@pytest.fixture
def service():
    return AuthenticationService(FakeAsyncRedis(decode_responses=True))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "given,ok", [(KEY, True), ("wrong", False), ("", False), (None, False)]
)
async def test_validate_api_key(service, given, ok):
    with patch("src.services.auth.settings") as s:
        s.api_key = KEY
        assert await service.validate_api_key(given) is ok


@pytest.mark.asyncio
async def test_no_configured_key_rejects_everything(service):
    with patch("src.services.auth.settings") as s:
        s.api_key = None
        assert await service.validate_api_key("") is False


@pytest.mark.asyncio
async def test_repeated_failures_are_throttled(service):
    for _ in range(MAX_FAILURES_PER_HOUR):
        assert await service.check_rate_limit("1.2.3.4")
        await service.record_failure("1.2.3.4", "/exec")
    assert not await service.check_rate_limit("1.2.3.4")
    assert await service.check_rate_limit("5.6.7.8")


@pytest.mark.parametrize(
    "auth_enabled,key,ok",
    [
        (True, None, False),
        (True, "short", False),
        (True, KEY, True),
        (False, None, True),
    ],
)
def test_startup_requires_a_strong_key(auth_enabled, key, ok):
    from src.utils.config_validator import ConfigValidator

    with patch("src.utils.config_validator.settings") as s:
        s.auth_enabled, s.api_key = auth_enabled, key
        v = ConfigValidator()
        v._validate_api_config()
        assert (not v.errors) is ok
