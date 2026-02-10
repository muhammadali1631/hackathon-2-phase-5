"""
Notification Service

Consumes reminder.due events and sends notifications to users.
"""

from fastapi import FastAPI, Request
from typing import Dict, Any, List
import logging
import httpx
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Notification Service", version="1.0.0")


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Liveness probe endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "notification-service"
    }


@app.get("/ready")
async def readiness_check() -> Dict[str, Any]:
    """Readiness probe endpoint"""
    checks = {"dapr": "unknown"}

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

    all_ready = all(check == "connected" for check in checks.values())

    return {
        "status": "ready" if all_ready else "not_ready",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": checks
    }


@app.get("/dapr/subscribe")
async def subscribe() -> List[Dict[str, Any]]:
    """Dapr subscription endpoint"""
    return [
        {
            "pubsubname": "kafka-pubsub",
            "topic": "reminders",
            "route": "/events/reminder-due"
        }
    ]


@app.post("/events/reminder-due")
async def handle_reminder_due(request: Request) -> Dict[str, str]:
    """Handle reminder.due events"""
    try:
        event = await request.json()
        event_id = event.get("id") or event.get("event_id")
        data = event.get("data", {})

        logger.info(
            f"Processing reminder.due event",
            extra={
                "event_id": event_id,
                "task_id": data.get("task_id"),
                "user_id": data.get("user_id")
            }
        )

        from handlers import send_notification
        success = await send_notification(
            user_id=data.get("user_id"),
            task_id=data.get("task_id"),
            task_title=data.get("task_title"),
            notification_type="reminder"
        )

        return {"status": "processed" if success else "failed"}

    except Exception as e:
        logger.error(f"Error processing reminder.due event: {str(e)}")
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
