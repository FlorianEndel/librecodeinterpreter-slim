"""Authentication for the single client, LibreChat.

Two ways in: the API_KEY (compared in constant time, never logged), or a
short-lived JWT that LibreChat signs in its JWT mode
(CODEAPI_AUTH_PROVIDER=librechat-jwt), checked against JWT_PUBLIC_KEY.
"""

import hmac
from functools import lru_cache
from typing import Optional

import jwt
import structlog
from cryptography.hazmat.primitives.serialization import load_pem_public_key

from ..config import settings
from ..core.pool import redis_pool

logger = structlog.get_logger(__name__)

MAX_FAILURES_PER_HOUR = 10
JWT_ALGORITHMS = ["EdDSA", "RS256"]  # what LibreChat can sign with


@lru_cache(maxsize=1)
def load_jwt_public_key(pem: str):
    """Parse a PEM public key; accepts literal "\\n" escapes from .env files."""
    try:
        return load_pem_public_key(pem.replace("\\n", "\n").strip().encode())
    except Exception:
        raise ValueError("not a valid PEM public key") from None


class AuthenticationService:
    """Checks the API key and throttles clients with repeated failures."""

    def __init__(self, redis_client=None):
        self.redis_client = redis_client

    async def validate_api_key(self, api_key: Optional[str]) -> bool:
        expected = settings.api_key
        if not api_key or not expected:
            return False
        return hmac.compare_digest(api_key.encode(), expected.encode())

    def validate_jwt(self, token: Optional[str]) -> bool:
        if not token or not settings.jwt_public_key:
            return False
        try:
            jwt.decode(
                token,
                load_jwt_public_key(settings.jwt_public_key),
                algorithms=JWT_ALGORITHMS,
                audience=settings.jwt_audience,
                issuer=settings.jwt_issuer,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except (jwt.PyJWTError, ValueError) as e:
            logger.warning("JWT rejected", reason=type(e).__name__)
            return False
        return True

    async def record_failure(self, client_ip: str, endpoint: str) -> None:
        logger.warning("Authentication failed", client_ip=client_ip, endpoint=endpoint)
        if not self.redis_client:
            return
        try:
            key = f"auth_failures:{client_ip}"
            await self.redis_client.incr(key)
            await self.redis_client.expire(key, 3600)
        except Exception as e:
            logger.warning("Failed to record authentication failure", error=str(e))

    async def check_rate_limit(self, client_ip: str) -> bool:
        """Return False once a client has too many recent failures."""
        if not self.redis_client:
            return True
        try:
            failures = await self.redis_client.get(f"auth_failures:{client_ip}")
        except Exception as e:
            logger.warning("Failed to check auth rate limit", error=str(e))
            return True
        return failures is None or int(failures) < MAX_FAILURES_PER_HOUR


_auth_service: Optional[AuthenticationService] = None


async def get_auth_service() -> AuthenticationService:
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthenticationService(redis_pool.get_client())
    return _auth_service
