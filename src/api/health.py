"""Health check and monitoring endpoints."""

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import JSONResponse
import structlog

from ..services.health import health_service, HealthStatus
from ..dependencies.auth import verify_api_key
from ..config import SERVICE_NAME, settings

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("/health", summary="Basic health check")
async def basic_health_check():
    """Unauthenticated liveness check for Docker's HEALTHCHECK.

    503 when sandboxes keep failing to start, so a broken sandbox
    (e.g. SANDBOX_UID out of processes) shows as an unhealthy container.
    """
    body = {"status": "healthy", "version": settings.app_version}
    body["service"] = SERVICE_NAME
    if health_service.sandboxes_failing():
        body["status"] = "unhealthy"
        body["error"] = "Sandboxes fail to start; see the logs"
        return JSONResponse(status_code=503, content=body)
    return body


@router.get("/health/detailed", summary="Detailed health check")
async def detailed_health_check(
    use_cache: bool = Query(True, description="Use cached health check results"),
    _: str = Depends(verify_api_key),
):
    """Detailed health check of all system dependencies."""
    try:
        # Get health check results for all services
        service_results = await health_service.check_all_services(use_cache=use_cache)

        # Determine overall status
        overall_status = health_service.get_overall_status(service_results)

        # Prepare response
        response_data = {
            "status": overall_status.value,
            "timestamp": (
                service_results[list(service_results.keys())[0]].timestamp.isoformat()
                if service_results
                else None
            ),
            "services": {
                name: result.to_dict() for name, result in service_results.items()
            },
            "summary": {
                "total_services": len(service_results),
                "healthy_services": sum(
                    1
                    for r in service_results.values()
                    if r.status == HealthStatus.HEALTHY
                ),
                "degraded_services": sum(
                    1
                    for r in service_results.values()
                    if r.status == HealthStatus.DEGRADED
                ),
                "unhealthy_services": sum(
                    1
                    for r in service_results.values()
                    if r.status == HealthStatus.UNHEALTHY
                ),
            },
        }

        # Set appropriate HTTP status code
        if overall_status == HealthStatus.UNHEALTHY:
            return JSONResponse(status_code=503, content=response_data)
        elif overall_status == HealthStatus.DEGRADED:
            return JSONResponse(
                status_code=200,
                content=response_data,
                headers={"X-Health-Status": "degraded"},
            )
        else:
            return JSONResponse(status_code=200, content=response_data)

    except Exception as e:
        logger.error("Health check failed", error=str(e))
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": "Health check system failure",
                "details": str(e) if settings.api_debug else "Internal error",
            },
        )


@router.get("/health/redis", summary="Redis health check")
async def redis_health_check(_: str = Depends(verify_api_key)):
    """Check Redis connectivity and performance."""
    try:
        result = await health_service.check_redis()

        if result.status == HealthStatus.UNHEALTHY:
            return JSONResponse(status_code=503, content=result.to_dict())
        else:
            return JSONResponse(status_code=200, content=result.to_dict())

    except Exception as e:
        logger.error("Redis health check failed", error=str(e))
        return JSONResponse(
            status_code=503,
            content={
                "service": "redis",
                "status": "unhealthy",
                "error": str(e) if settings.api_debug else "Redis check failed",
            },
        )


@router.get("/health/storage", summary="File storage health check")
async def storage_health_check(_: str = Depends(verify_api_key)):
    """Check that the file store is writable."""
    try:
        result = await health_service.check_storage()

        if result.status == HealthStatus.UNHEALTHY:
            return JSONResponse(status_code=503, content=result.to_dict())
        else:
            return JSONResponse(status_code=200, content=result.to_dict())

    except Exception as e:
        logger.error("Storage health check failed", error=str(e))
        return JSONResponse(
            status_code=503,
            content={
                "service": "storage",
                "status": "unhealthy",
                "error": str(e) if settings.api_debug else "Storage check failed",
            },
        )


@router.get("/health/nsjail", summary="nsjail health check")
async def nsjail_health_check(_: str = Depends(verify_api_key)):
    """Check nsjail sandbox availability and configuration."""
    try:
        result = await health_service.check_nsjail()

        if result.status == HealthStatus.UNHEALTHY:
            return JSONResponse(status_code=503, content=result.to_dict())
        else:
            return JSONResponse(status_code=200, content=result.to_dict())

    except Exception as e:
        logger.error("nsjail health check failed", error=str(e))
        return JSONResponse(
            status_code=503,
            content={
                "service": "nsjail",
                "status": "unhealthy",
                "error": str(e) if settings.api_debug else "nsjail check failed",
            },
        )


@router.get("/status", summary="Service status")
async def get_service_status(_: str = Depends(verify_api_key)):
    """Get comprehensive service status information."""
    try:
        # Get health check results
        service_results = await health_service.check_all_services(use_cache=True)
        overall_status = health_service.get_overall_status(service_results)

        return {
            "overall_status": overall_status.value,
            "services": {
                name: {
                    "status": result.status.value,
                    "response_time_ms": result.response_time_ms,
                    "last_check": result.timestamp.isoformat(),
                }
                for name, result in service_results.items()
            },
            "configuration": {
                "debug_mode": settings.api_debug,
                "max_execution_time": settings.max_execution_time,
                "max_memory_mb": settings.max_memory_mb,
                "session_ttl_hours": settings.session_ttl_hours,
                "supported_languages": list(settings.supported_languages.keys()),
            },
        }

    except Exception as e:
        logger.error("Failed to get service status", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve service status")
