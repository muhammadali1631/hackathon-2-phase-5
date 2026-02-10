"""
Audit Service

Consumes all task events and logs them for audit trail.
"""

from fastapi import FastAPI, Request
from typing import Dict, Any, List
import logging
import httpx
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Audit Service", version="1.0.0")


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "audit-service"
    }


@app.get("/ready")
async def readiness_check() -> Dict[str, Any]:
    checks = {"dapr": "unknown"}
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get("http://localhost:3500/v1.0/healthz")
            checks["dapr"] = "connected" if response.status_code == 200 else f"error: {response.status_code}"
    except Exception as e:
        checks["dapr"] = f"error: {str(e)}"

    return {
        "status": "ready" if checks["dapr"] == "connected" else "not_ready",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": checks
    }


@app.get("/dapr/subscribe")
async def subscribe() -> List[Dict[str, Any]]:
    return [
        {
            "pubsubname": "kafka-pubsub",
            "topic": "task-events",
            "route": "/events/task-event"
        }
    ]


@app.post("/events/task-event")
async def handle_task_event(request: Request) -> Dict[str, str]:
    try:
        event = await request.json()
        event_id = event.get("id") or event.get("event_id")
        event_type = event.get("type") or event.get("event_type")
        
        logger.info(
            f"Auditing task event",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

        from handlers import audit_task_event
        success = await audit_task_event(event)

        return {"status": "processed" if success else "failed"}

    except Exception as e:
        logger.error(f"Error processing task event: {str(e)}")
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
