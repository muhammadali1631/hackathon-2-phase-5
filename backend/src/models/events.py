"""
Event Schema Classes

This module defines the base event schemas for the event-driven architecture.
All events follow CloudEvents-inspired structure for consistency.
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, Literal
from datetime import datetime
import uuid


class EventMetadata(BaseModel):
    """Metadata for event tracing and correlation"""
    correlation_id: str = Field(..., description="Request trace ID for distributed tracing")
    causation_id: Optional[str] = Field(None, description="Parent event ID for event chains")


class BaseEvent(BaseModel):
    """Base event structure for all events"""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique event identifier")
    event_type: str = Field(..., description="Event type discriminator")
    event_version: str = Field(default="1.0", description="Event schema version")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="ISO 8601 timestamp")
    source: str = Field(..., description="Service that produced the event")
    user_id: str = Field(..., description="User who triggered the event")
    task_id: Optional[str] = Field(None, description="Task ID if applicable")
    data: Dict[str, Any] = Field(..., description="Event-specific payload")
    metadata: EventMetadata = Field(..., description="Event metadata")


class RecurrenceRule(BaseModel):
    """Recurrence rule for recurring tasks"""
    frequency: Literal["daily", "weekly", "monthly", "custom"]
    interval: int = Field(ge=1, description="Interval for recurrence")
    end_date: Optional[str] = Field(None, description="Optional end date for recurrence")


class TaskCreatedEventData(BaseModel):
    """Data payload for task.created event"""
    task_id: str
    title: str = Field(..., max_length=200)
    description: str
    status: Literal["pending"] = "pending"
    priority: Literal["low", "medium", "high", "urgent"]
    tags: list[str] = Field(default_factory=list, max_items=10)
    due_date: Optional[str] = None
    remind_at: Optional[str] = None
    recurrence_json: Optional[RecurrenceRule] = None
    created_at: str


class TaskUpdatedEventData(BaseModel):
    """Data payload for task.updated event"""
    task_id: str
    changes: Dict[str, Any] = Field(..., description="Only changed fields")
    previous_values: Dict[str, Any] = Field(..., description="Previous values for audit")
    updated_at: str


class TaskCompletedEventData(BaseModel):
    """Data payload for task.completed event"""
    task_id: str
    completed_at: str
    recurrence_json: Optional[RecurrenceRule] = None
    task_title: str


class TaskDeletedEventData(BaseModel):
    """Data payload for task.deleted event"""
    task_id: str
    deleted_at: str
    task_snapshot: Dict[str, Any] = Field(..., description="Full task data for audit")


class ReminderDueEventData(BaseModel):
    """Data payload for reminder.due event"""
    task_id: str
    task_title: str
    task_description: str
    due_date: str
    user_id: str
    reminder_job_id: str


class TaskCreatedEvent(BaseEvent):
    """Event published when a task is created"""
    event_type: Literal["task.created"] = "task.created"
    data: TaskCreatedEventData


class TaskUpdatedEvent(BaseEvent):
    """Event published when a task is updated"""
    event_type: Literal["task.updated"] = "task.updated"
    data: TaskUpdatedEventData


class TaskCompletedEvent(BaseEvent):
    """Event published when a task is completed"""
    event_type: Literal["task.completed"] = "task.completed"
    data: TaskCompletedEventData


class TaskDeletedEvent(BaseEvent):
    """Event published when a task is deleted"""
    event_type: Literal["task.deleted"] = "task.deleted"
    data: TaskDeletedEventData


class ReminderDueEvent(BaseEvent):
    """Event published when a reminder is due"""
    event_type: Literal["reminder.due"] = "reminder.due"
    source: Literal["dapr-scheduler"] = "dapr-scheduler"
    data: ReminderDueEventData


def create_task_created_event(
    task_id: str,
    title: str,
    description: str,
    priority: str,
    tags: list[str],
    user_id: str,
    due_date: Optional[str] = None,
    remind_at: Optional[str] = None,
    recurrence_json: Optional[dict] = None,
    correlation_id: Optional[str] = None
) -> dict:
    """
    Create a task.created event

    Returns:
        Event as dictionary ready for publishing
    """
    event = TaskCreatedEvent(
        source="chat-api",
        user_id=user_id,
        task_id=task_id,
        data=TaskCreatedEventData(
            task_id=task_id,
            title=title,
            description=description,
            priority=priority,
            tags=tags,
            due_date=due_date,
            remind_at=remind_at,
            recurrence_json=RecurrenceRule(**recurrence_json) if recurrence_json else None,
            created_at=datetime.utcnow().isoformat()
        ),
        metadata=EventMetadata(
            correlation_id=correlation_id or str(uuid.uuid4())
        )
    )
    return event.model_dump()


def create_task_updated_event(
    task_id: str,
    user_id: str,
    changes: Dict[str, Any],
    previous_values: Dict[str, Any],
    correlation_id: Optional[str] = None
) -> dict:
    """Create a task.updated event"""
    event = TaskUpdatedEvent(
        source="chat-api",
        user_id=user_id,
        task_id=task_id,
        data=TaskUpdatedEventData(
            task_id=task_id,
            changes=changes,
            previous_values=previous_values,
            updated_at=datetime.utcnow().isoformat()
        ),
        metadata=EventMetadata(
            correlation_id=correlation_id or str(uuid.uuid4())
        )
    )
    return event.model_dump()


def create_task_completed_event(
    task_id: str,
    user_id: str,
    task_title: str,
    recurrence_json: Optional[dict] = None,
    correlation_id: Optional[str] = None
) -> dict:
    """Create a task.completed event"""
    event = TaskCompletedEvent(
        source="chat-api",
        user_id=user_id,
        task_id=task_id,
        data=TaskCompletedEventData(
            task_id=task_id,
            completed_at=datetime.utcnow().isoformat(),
            recurrence_json=RecurrenceRule(**recurrence_json) if recurrence_json else None,
            task_title=task_title
        ),
        metadata=EventMetadata(
            correlation_id=correlation_id or str(uuid.uuid4())
        )
    )
    return event.model_dump()


def create_task_deleted_event(
    task_id: str,
    user_id: str,
    task_snapshot: Dict[str, Any],
    correlation_id: Optional[str] = None
) -> dict:
    """Create a task.deleted event"""
    event = TaskDeletedEvent(
        source="chat-api",
        user_id=user_id,
        task_id=task_id,
        data=TaskDeletedEventData(
            task_id=task_id,
            deleted_at=datetime.utcnow().isoformat(),
            task_snapshot=task_snapshot
        ),
        metadata=EventMetadata(
            correlation_id=correlation_id or str(uuid.uuid4())
        )
    )
    return event.model_dump()


def create_reminder_due_event(
    task_id: str,
    task_title: str,
    task_description: str,
    due_date: str,
    user_id: str,
    reminder_job_id: str,
    correlation_id: Optional[str] = None
) -> dict:
    """Create a reminder.due event"""
    event = ReminderDueEvent(
        source="dapr-scheduler",
        user_id=user_id,
        task_id=task_id,
        data=ReminderDueEventData(
            task_id=task_id,
            task_title=task_title,
            task_description=task_description,
            due_date=due_date,
            user_id=user_id,
            reminder_job_id=reminder_job_id
        ),
        metadata=EventMetadata(
            correlation_id=correlation_id or str(uuid.uuid4())
        )
    )
    return event.model_dump()
