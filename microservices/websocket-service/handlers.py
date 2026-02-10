"""
WebSocket Service Event Handlers

Manages WebSocket connections and broadcasts task updates to connected clients.
"""

import logging
from typing import Dict, Any, Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)

# Store active WebSocket connections by user_id
active_connections: Dict[str, Set[WebSocket]] = {}


async def add_connection(user_id: str, websocket: WebSocket) -> None:
    """Add a WebSocket connection for a user"""
    if user_id not in active_connections:
        active_connections[user_id] = set()
    active_connections[user_id].add(websocket)
    
    logger.info(
        f"WebSocket connection added",
        extra={
            "user_id": user_id,
            "total_connections": len(active_connections[user_id])
        }
    )


async def remove_connection(user_id: str, websocket: WebSocket) -> None:
    """Remove a WebSocket connection for a user"""
    if user_id in active_connections:
        active_connections[user_id].discard(websocket)
        if not active_connections[user_id]:
            del active_connections[user_id]
    
    logger.info(
        f"WebSocket connection removed",
        extra={
            "user_id": user_id,
            "remaining_connections": len(active_connections.get(user_id, []))
        }
    )


def get_connection_count() -> int:
    """Get total number of active connections"""
    return sum(len(connections) for connections in active_connections.values())


async def broadcast_task_update(event: Dict[str, Any]) -> int:
    """
    Broadcast task update to all connected clients for the user

    Args:
        event: Task update event

    Returns:
        int: Number of clients notified
    """
    user_id = event.get("user_id")
    if not user_id:
        logger.warning("Task update event missing user_id")
        return 0

    connections = active_connections.get(user_id, set())
    if not connections:
        logger.debug(f"No active connections for user {user_id}")
        return 0

    # Prepare message
    message = {
        "type": "task_update",
        "event_type": event.get("type") or event.get("event_type"),
        "task_id": event.get("task_id"),
        "data": event.get("data", {}),
        "timestamp": event.get("timestamp")
    }

    # Broadcast to all connections for this user
    disconnected = set()
    notified_count = 0

    for websocket in connections:
        try:
            await websocket.send_json(message)
            notified_count += 1
        except Exception as e:
            logger.error(f"Failed to send to WebSocket: {str(e)}")
            disconnected.add(websocket)

    # Clean up disconnected clients
    for websocket in disconnected:
        await remove_connection(user_id, websocket)

    logger.info(
        f"Broadcasted task update",
        extra={
            "user_id": user_id,
            "clients_notified": notified_count,
            "event_type": message["event_type"]
        }
    )

    return notified_count
