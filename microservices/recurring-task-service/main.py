"""
Recurring Task Service

Consumes task.completed events and creates next occurrence for recurring tasks.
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

app = FastAPI(title="Recurring Task Service", version="1.0.0")


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "recurring-task-service"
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
            "route": "/events/task-completed"
        }
    ]


@app.post("/events/task-completed")
async def handle_task_completed(request: Request) -> Dict[str, str]:
    try:
        event = await request.json()
        data = event.get("data", {})
        
        recurrence_json = data.get("recurrence_json")
        if not recurrence_json:
            return {"status": "skipped", "reason": "not_recurring"}

        logger.info(
            f"Processing task.completed event for recurring task",
            extra={
                "task_id": data.get("task_id"),
                "task_title": data.get("task_title")
            }
        )

        from handlers import create_next_occurrence
        next_task_id = await create_next_occurrence(
            original_task_id=data.get("task_id"),
            task_title=data.get("task_title"),
            recurrence_json=recurrence_json
        )

        return {"status": "processed", "next_task_id": next_task_id}

    except Exception as e:
        logger.error(f"Error processing task.completed event: {str(e)}")
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
