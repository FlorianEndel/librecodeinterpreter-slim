"""API key and LibreChat JWT checks, failure throttling."""

import time
from unittest.mock import patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fakeredis import FakeAsyncRedis

from src.services.auth import (
    MAX_FAILURES_PER_HOUR,
    AuthenticationService,
    load_jwt_public_key,
)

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
        s.auth_enabled, s.api_key, s.jwt_public_key = auth_enabled, key, None
        v = ConfigValidator()
        v._validate_api_config()
        assert (not v.errors) is ok


# LibreChat JWT mode: tokens signed like packages/api/src/auth/codeapi.ts does.
PRIV = ed25519.Ed25519PrivateKey.generate()
PEM = (
    PRIV.public_key()
    .public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    .decode()
)


def _token(key=PRIV, alg="EdDSA", **over):
    now = int(time.time())
    claims = {"iss": "librechat", "aud": "codeapi", "sub": "u1"}
    claims |= {"iat": now, "nbf": now, "exp": now + 300} | over
    return jwt.encode(claims, key, algorithm=alg)


@pytest.fixture
def jwt_settings():
    with patch("src.services.auth.settings") as s:
        s.jwt_public_key = PEM.replace("\n", "\\n")  # as written in a .env
        s.jwt_issuer, s.jwt_audience = "librechat", "codeapi"
        yield s


def test_valid_jwt(service, jwt_settings):
    assert service.validate_jwt(_token())


@pytest.mark.parametrize(
    "token",
    [
        None,
        "",
        "not.a.jwt",
        _token(exp=int(time.time()) - 60),
        _token(aud="other"),
        _token(iss="other"),
        _token(key=ed25519.Ed25519PrivateKey.generate()),
        _token(key="secret-secret-secret-secret-secret", alg="HS256"),
    ],
)
def test_invalid_jwt(service, jwt_settings, token):
    assert service.validate_jwt(token) is False


def test_jwt_rejected_without_public_key(service, jwt_settings):
    jwt_settings.jwt_public_key = None
    assert service.validate_jwt(_token()) is False


def test_bad_public_key_raises():
    with pytest.raises(ValueError):
        load_jwt_public_key("not a key")


@pytest.mark.parametrize("pem,ok", [(PEM, True), ("garbage", False)])
def test_startup_accepts_jwt_key_alone(pem, ok):
    from src.utils.config_validator import ConfigValidator

    with patch("src.utils.config_validator.settings") as s:
        s.auth_enabled, s.api_key, s.jwt_public_key = True, None, pem
        v = ConfigValidator()
        v._validate_api_config()
        assert (not v.errors) is ok
