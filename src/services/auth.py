"""Single API key authentication.

The fork serves one user (LibreChat), so there is exactly one key: API_KEY.
Keys are compared in constant time and never logged.
"""

import hmac
from typing import Optional

import structlog

from ..config import settings
from ..core.pool import redis_pool

logger = structlog.get_logger(__name__)

MAX_FAILURES_PER_HOUR = 10


class AuthenticationService:
    """Checks the API key and throttles clients with repeated failures."""

    def __init__(self, redis_client=None):
        self.redis_client = redis_client

    async def validate_api_key(self, api_key: Optional[str]) -> bool:
        expected = settings.api_key
        if not api_key or not expected:
            return False
        return hmac.compare_digest(api_key.encode(), expected.encode())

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
