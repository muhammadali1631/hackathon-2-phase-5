"""
WebSocket Service

Consumes task-updates events and broadcasts them to connected WebSocket clients
for real-time task updates in the UI.
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, Query
from typing import Dict, Any, List
import logging
import httpx
from datetime import datetime
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="WebSocket Service", version="1.0.0")


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Liveness probe endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "websocket-service"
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

    # Check active connections
    from handlers import get_connection_count
    checks["active_connections"] = get_connection_count()

    all_ready = all(
        check == "connected" or isinstance(check, int)
        for check in checks.values()
    )

    return {
        "status": "ready" if all_ready else "not_ready",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": checks
    }


@app.get("/dapr/subscribe")
async def subscribe() -> List[Dict[str, Any]]:
    """
    Dapr subscription endpoint

    Tells Dapr which topics this service subscribes to.
    """
    return [
        {
            "pubsubname": "kafka-pubsub",
            "topic": "task-updates",
            "route": "/events/task-update"
        }
    ]


@app.post("/events/task-update")
async def handle_task_update(request: Request) -> Dict[str, str]:
    """
    Handle task-updates events

    This endpoint is called by Dapr when a task update event is published.
    Broadcasts the update to all connected WebSocket clients for the user.
    """
    try:
        event = await request.json()

        # Extract event data
        event_id = event.get("id") or event.get("event_id")
        event_type = event.get("type") or event.get("event_type")
        user_id = event.get("user_id")

        logger.info(
            f"Processing task-update event",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "user_id": user_id
            }
        )

        # Broadcast to WebSocket clients
        from handlers import broadcast_task_update
        clients_notified = await broadcast_task_update(event)

        return {
            "status": "broadcasted",
            "clients_notified": clients_notified,
            "event_type": event_type
        }

    except Exception as e:
        logger.error(f"Error processing task-update event: {str(e)}")
        return {"status": "error", "message": str(e)}


@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    user_id: str = Query(..., description="User ID for authentication")
):
    """
    WebSocket endpoint for real-time task updates

    Clients connect with their user_id and receive real-time updates
    for their tasks.
    """
    await websocket.accept()

    from handlers import add_connection, remove_connection

    try:
        # Add connection
        await add_connection(user_id, websocket)

        logger.info(f"WebSocket connected for user {user_id}")

        # Send welcome message
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to task updates",
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        })

        # Keep connection alive and handle incoming messages
        while True:
            # Wait for messages from client (e.g., ping/pong)
            data = await websocket.receive_text()

            # Handle client messages
            try:
                message = json.loads(data)
                if message.get("action") == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    })
            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON from client: {data}")

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {str(e)}")
    finally:
        # Remove connection
        await remove_connection(user_id, websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
