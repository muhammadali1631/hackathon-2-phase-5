"""
Reminders API Endpoints

Handles reminder callbacks from Dapr Jobs API and publishes reminder.due events.
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import Session, select
from pydantic import BaseModel
from typing import Dict, Any
from datetime import datetime
import logging

from ..models.task import Task
from ..models.events import create_reminder_due_event
from ..dapr.pubsub import publish_to_kafka
from ..database import get_session

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reminders", tags=["reminders"])


class ReminderCallbackRequest(BaseModel):
    """Request body from Dapr Jobs API callback"""
    task_id: str
    user_id: str


@router.post("/callback")
async def reminder_callback(
    request: ReminderCallbackRequest,
    session: Session = Depends(get_session)
) -> Dict[str, Any]:
    """
    Callback endpoint invoked by Dapr Jobs API when a reminder is due.

    This endpoint:
    1. Receives callback from Dapr Jobs API
    2. Fetches task details from database
    3. Publishes reminder.due event to Kafka
    4. Returns success response
    """
    try:
        # Fetch task from database
        task_id_int = int(request.task_id)
        user_id_int = int(request.user_id)

        statement = select(Task).where(
            Task.id == task_id_int,
            Task.user_id == user_id_int
        )
        task = session.exec(statement).first()

        if not task:
            logger.warning(f"Task not found for reminder callback: task_id={request.task_id}")
            raise HTTPException(status_code=404, detail="Task not found")

        # Create and publish reminder.due event
        event_data = create_reminder_due_event(
            task_id=str(task.id),
            task_title=task.title,
            task_description=task.description or "",
            due_date=task.due_date.isoformat() if task.due_date else datetime.utcnow().isoformat(),
            user_id=str(task.user_id),
            reminder_job_id=f"reminder-{task.id}"
        )

        # Publish to reminders topic
        success = await publish_to_kafka("reminders", event_data)

        if not success:
            logger.error(f"Failed to publish reminder.due event for task {task.id}")
            raise HTTPException(status_code=500, detail="Failed to publish reminder event")

        logger.info(
            f"Reminder callback processed successfully",
            extra={
                "task_id": task.id,
                "user_id": task.user_id,
                "event_id": event_data.get("event_id")
            }
        )

        return {
            "status": "processed",
            "event_id": event_data.get("event_id"),
            "task_id": str(task.id),
            "task_title": task.title
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing reminder callback: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
