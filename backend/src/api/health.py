"""
Health Check Endpoints

Provides health and readiness endpoints for Kubernetes probes.
"""

from fastapi import APIRouter, Depends
from sqlmodel import Session
from datetime import datetime
from typing import Dict, Any
import httpx

router = APIRouter()


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Liveness probe endpoint

    Returns 200 if the service is alive and running.
    This endpoint should be lightweight and not check external dependencies.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "backend-service"
    }


@router.get("/ready")
async def readiness_check() -> Dict[str, Any]:
    """
    Readiness probe endpoint

    Returns 200 if the service is ready to accept traffic.
    Checks connectivity to critical dependencies (database, Dapr).
    """
    checks = {
        "database": "unknown",
        "dapr": "unknown"
    }

    # Check database connectivity
    try:
        from ..database import engine
        with Session(engine) as session:
            # Simple query to verify database connection
            session.execute("SELECT 1")
            checks["database"] = "connected"
    except Exception as e:
        checks["database"] = f"error: {str(e)}"

    # Check Dapr sidecar connectivity
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get("http://localhost:3500/v1.0/healthz")
            if response.status_code == 200:
                checks["dapr"] = "connected"
            else:
                checks["dapr"] = f"error: status {response.status_code}"
    except Exception as e:
        checks["dapr"] = f"error: {str(e)}"

    # Service is ready if all checks pass
    all_ready = all(check == "connected" for check in checks.values())

    return {
        "status": "ready" if all_ready else "not_ready",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": checks
    }
