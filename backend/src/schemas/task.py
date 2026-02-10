from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from src.models.task import TaskStatus, TaskPriority

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    completed: bool = Field(default=False)
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    tags: Optional[List[str]] = Field(default=None, max_length=50)
    due_date: Optional[datetime] = None
    remind_at: Optional[datetime] = None
    recurrence_rule: Optional[dict] = None

    @field_validator('remind_at')
    @classmethod
    def validate_remind_at(cls, v, info):
        if v and info.data.get('due_date') and v >= info.data['due_date']:
            raise ValueError('remind_at must be before due_date')
        return v

    @field_validator('recurrence_rule')
    @classmethod
    def validate_recurrence_rule(cls, v, info):
        if v and not info.data.get('due_date'):
            raise ValueError('recurrence_rule requires due_date to be set')
        if v:
            if 'frequency' not in v or v['frequency'] not in ['daily', 'weekly', 'monthly', 'custom']:
                raise ValueError('recurrence_rule must have valid frequency')
            if 'interval' not in v or not isinstance(v['interval'], int) or v['interval'] < 1:
                raise ValueError('recurrence_rule must have positive integer interval')
        return v

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v):
        if v:
            if len(v) > 50:
                raise ValueError('Maximum 50 tags allowed')
            if any(len(tag) > 50 for tag in v):
                raise ValueError('Tag length must not exceed 50 characters')
        return v

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    tags: Optional[List[str]] = None
    due_date: Optional[datetime] = None
    remind_at: Optional[datetime] = None
    recurrence_rule: Optional[dict] = None

    @field_validator('remind_at')
    @classmethod
    def validate_remind_at(cls, v, info):
        if v and info.data.get('due_date') and v >= info.data['due_date']:
            raise ValueError('remind_at must be before due_date')
        return v

    @field_validator('recurrence_rule')
    @classmethod
    def validate_recurrence_rule(cls, v, info):
        if v and not info.data.get('due_date'):
            raise ValueError('recurrence_rule requires due_date')
        if v:
            if 'frequency' not in v or v['frequency'] not in ['daily', 'weekly', 'monthly', 'custom']:
                raise ValueError('Invalid frequency')
            if 'interval' not in v or v['interval'] < 1:
                raise ValueError('Invalid interval')
        return v

class TaskResponse(BaseModel):
    id: str
    userId: str
    title: str
    description: Optional[str]
    completed: bool
    status: TaskStatus
    priority: Optional[TaskPriority]
    tags: Optional[List[str]]
    due_date: Optional[datetime]
    remind_at: Optional[datetime]
    recurrence_rule: Optional[dict]
    createdAt: str  # ISO format string
    updatedAt: str  # ISO format string
    is_overdue: bool = False
    is_recurring: bool = False

    class Config:
        from_attributes = True

    @classmethod
    def from_task(cls, task, now: Optional[datetime] = None):
        """Create TaskResponse from Task model with computed fields"""
        if now is None:
            from datetime import timezone
            now = datetime.now(timezone.utc)

        is_overdue = (
            task.due_date is not None
            and task.due_date < now
            and task.status != TaskStatus.COMPLETED
        )
        is_recurring = task.recurrence_rule is not None

        return cls(
            id=str(task.id),  # Convert to string to match frontend expectation
            userId=str(task.user_id),  # Convert to string to match frontend expectation
            title=task.title,
            description=task.description,
            completed=task.completed,  # Add the completed field for frontend compatibility
            status=task.status,
            priority=task.priority,
            tags=task.tags,
            due_date=task.due_date,
            remind_at=task.remind_at,
            recurrence_rule=task.recurrence_rule,
            createdAt=task.created_at.isoformat(),  # Convert to ISO string format
            updatedAt=task.updated_at.isoformat(),  # Convert to ISO string format
            is_overdue=is_overdue,
            is_recurring=is_recurring
        )


class TaskToggleComplete(BaseModel):
    completed: bool
