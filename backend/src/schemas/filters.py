from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from src.models.task import TaskStatus, TaskPriority

class TaskFilterParams(BaseModel):
    search: Optional[str] = Field(default=None, max_length=255)
    status: Optional[TaskStatus] = None
    priority: Optional[List[TaskPriority]] = None
    tags: Optional[List[str]] = None
    due_date_from: Optional[datetime] = None
    due_date_to: Optional[datetime] = None
    sort_by: Optional[str] = Field(default="created_at", pattern="^(due_date|priority|created_at|title)$")
    sort_order: Optional[str] = Field(default="desc", pattern="^(asc|desc)$")
    limit: Optional[int] = Field(default=100, ge=1, le=1000)
    offset: Optional[int] = Field(default=0, ge=0)
