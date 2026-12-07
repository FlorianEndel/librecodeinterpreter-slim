"""Authentication dependencies for API endpoints."""

# Standard library imports
from typing import Optional

# Third-party imports
import structlog
from fastapi import Request, HTTPException

# Local application imports
from ..config import settings
from ..services.auth import get_auth_service
from ..utils.request_helpers import extract_api_key, extract_bearer_token

logger = structlog.get_logger(__name__)


async def verify_api_key(
    request: Request,
) -> str:
    """
    Verify API key authentication.
    This dependency can be used in addition to middleware for extra security.
    """
    # Operator-controlled bypass: middleware seeds anonymous state, but this
    # dependency may run before middleware in some test configurations.
    if not settings.auth_enabled:
        return getattr(request.state, "api_key", "")

    # First check if middleware already authenticated the request
    if hasattr(request.state, "authenticated") and request.state.authenticated:
        return getattr(request.state, "api_key", "")

    api_key = extract_api_key(request)
    token = extract_bearer_token(request)
    if not api_key and not token:
        logger.warning("No API key provided in request")
        raise HTTPException(
            status_code=401,
            detail="API key required. Provide it in the x-api-key header.",
        )

    auth_service = await get_auth_service()
    if not (
        await auth_service.validate_api_key(api_key) or auth_service.validate_jwt(token)
    ):
        logger.warning("Invalid API key or token provided")
        raise HTTPException(status_code=401, detail="Invalid API key")

    return api_key or ""


async def verify_api_key_optional(
    request: Request,
) -> Optional[str]:
    """
    Optional API key verification for endpoints that may not require authentication.
    Returns None if no API key is provided, raises exception if invalid key is provided.
    """
    try:
        return await verify_api_key(request)
    except HTTPException as e:
        if "required" in e.detail:
            return None  # No API key provided, which is OK for optional endpoints
        raise  # Invalid API key provided, which is not OK
