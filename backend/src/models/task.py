from sqlmodel import SQLModel, Field, Column, JSON
from sqlalchemy import String
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel
from enum import Enum

# Enums for Phase V
class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in-progress"
    COMPLETED = "completed"

class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class RecurrenceFrequency(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"

# Task model for database
class TaskBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    completed: bool = Field(default=False)  # Keep for backward compatibility
    status: TaskStatus = Field(default=TaskStatus.TODO, sa_column=Column(String(20)))  # Phase V: Use String column to avoid enum mismatch
    user_id: int = Field(foreign_key="users.id", index=True)

    # Phase V: New fields
    priority: Optional[TaskPriority] = Field(default=None, sa_column=Column(String(20)))  # Use String column
    tags: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))
    due_date: Optional[datetime] = None
    remind_at: Optional[datetime] = None
    recurrence_rule: Optional[dict] = Field(default=None, sa_column=Column(JSON))

class Task(TaskBase, table=True):
    __tablename__ = "tasks"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Pydantic models for API requests/responses
class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    completed: bool = Field(default=False)

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None

class TaskToggleComplete(BaseModel):
    completed: bool

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    completed: bool
    userId: str  # Map to frontend's expected field name and type
    createdAt: str  # ISO format string
    updatedAt: str  # ISO format string