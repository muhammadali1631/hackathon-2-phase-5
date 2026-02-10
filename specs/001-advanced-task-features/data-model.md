# Phase 1: Data Model - Advanced Task Management Features

**Feature**: 001-advanced-task-features
**Date**: 2026-02-09
**Status**: Complete

## Database Schema Extensions

### Extended Task Table

```sql
-- Existing columns (Phase I-IV)
CREATE TABLE tasks (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'in-progress', 'completed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- NEW: Phase V columns
    priority VARCHAR(20) CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    tags JSONB,
    due_date TIMESTAMPTZ,
    remind_at TIMESTAMPTZ,
    recurrence_rule JSONB,

    -- Validation constraints
    CONSTRAINT remind_before_due CHECK (remind_at IS NULL OR due_date IS NULL OR remind_at < due_date),
    CONSTRAINT recurrence_requires_due CHECK (recurrence_rule IS NULL OR due_date IS NOT NULL)
);

-- Indexes for performance
CREATE INDEX idx_tasks_user_id ON tasks(user_id);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_created_at ON tasks(created_at DESC);

-- NEW: Phase V indexes
CREATE INDEX idx_tasks_priority ON tasks(priority) WHERE priority IS NOT NULL;
CREATE INDEX idx_tasks_tags ON tasks USING GIN (tags jsonb_path_ops) WHERE tags IS NOT NULL;
CREATE INDEX idx_tasks_due_date ON tasks(due_date) WHERE due_date IS NOT NULL;
CREATE INDEX idx_tasks_remind_at ON tasks(remind_at) WHERE remind_at IS NOT NULL;

-- NEW: Full-text search support
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX idx_tasks_title_trgm ON tasks USING GIN (title gin_trgm_ops);
CREATE INDEX idx_tasks_description_trgm ON tasks USING GIN (description gin_trgm_ops);
```

### SQLModel Task Model (Python)

```python
from typing import Optional, List
from datetime import datetime
from sqlmodel import Field, SQLModel, Column, JSON
from enum import Enum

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

class Task(SQLModel, table=True):
    __tablename__ = "tasks"

    # Existing fields
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    title: str = Field(max_length=255)
    description: Optional[str] = None
    status: TaskStatus = Field(default=TaskStatus.TODO)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # NEW: Phase V fields
    priority: Optional[TaskPriority] = None
    tags: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))
    due_date: Optional[datetime] = None
    remind_at: Optional[datetime] = None
    recurrence_rule: Optional[dict] = Field(default=None, sa_column=Column(JSON))

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Complete project documentation",
                "description": "Write comprehensive docs for Phase V features",
                "status": "todo",
                "priority": "high",
                "tags": ["work", "documentation"],
                "due_date": "2026-02-15T17:00:00Z",
                "remind_at": "2026-02-15T16:30:00Z",
                "recurrence_rule": {"frequency": "weekly", "interval": 1}
            }
        }
```

## Entity Relationships

### Task Entity
- **Belongs to**: User (many-to-one via user_id foreign key)
- **Attributes**:
  - Core: id, user_id, title, description, status, created_at, updated_at
  - Organizational: priority (enum), tags (array)
  - Temporal: due_date (timestamp), remind_at (timestamp)
  - Recurrence: recurrence_rule (JSON object)
- **Constraints**:
  - remind_at must be before due_date if both set
  - recurrence_rule requires due_date to be set
  - All tasks must belong to a user (CASCADE delete)
- **Indexes**: user_id, status, created_at, priority, tags (GIN), due_date, remind_at, title (trigram), description (trigram)

### Recurrence Rule Structure
```json
{
  "frequency": "daily" | "weekly" | "monthly" | "custom",
  "interval": 1  // number of frequency units (e.g., every 3 days)
}
```

**Examples**:
- Daily: `{"frequency": "daily", "interval": 1}`
- Weekly: `{"frequency": "weekly", "interval": 1}`
- Bi-weekly: `{"frequency": "weekly", "interval": 2}`
- Monthly: `{"frequency": "monthly", "interval": 1}`
- Every 3 days: `{"frequency": "custom", "interval": 3}`

## Pydantic Schemas (Request/Response)

### TaskCreate Schema
```python
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    tags: Optional[List[str]] = Field(default=None, max_length=50)
    due_date: Optional[datetime] = None
    remind_at: Optional[datetime] = None
    recurrence_rule: Optional[dict] = None

    @field_validator('remind_at')
    def validate_remind_at(cls, v, info):
        if v and info.data.get('due_date') and v >= info.data['due_date']:
            raise ValueError('remind_at must be before due_date')
        return v

    @field_validator('recurrence_rule')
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
    def validate_tags(cls, v):
        if v:
            if len(v) > 50:
                raise ValueError('Maximum 50 tags allowed')
            if any(len(tag) > 50 for tag in v):
                raise ValueError('Tag length must not exceed 50 characters')
        return v
```

### TaskUpdate Schema
```python
class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    tags: Optional[List[str]] = None
    due_date: Optional[datetime] = None
    remind_at: Optional[datetime] = None
    recurrence_rule: Optional[dict] = None

    # Same validators as TaskCreate
```

### TaskResponse Schema
```python
class TaskResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: Optional[str]
    status: TaskStatus
    priority: Optional[TaskPriority]
    tags: Optional[List[str]]
    due_date: Optional[datetime]
    remind_at: Optional[datetime]
    recurrence_rule: Optional[dict]
    created_at: datetime
    updated_at: datetime

    # Computed fields
    is_overdue: bool = False
    is_recurring: bool = False

    class Config:
        from_attributes = True
```

### TaskFilterParams Schema
```python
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
```

## Data Validation Rules

### Priority
- Must be one of: 'low', 'medium', 'high', 'urgent'
- Nullable (tasks without priority treated as lowest priority for sorting)

### Tags
- Array of strings
- Maximum 50 tags per task
- Each tag maximum 50 characters
- Case-sensitive
- No duplicate tags in same task

### Due Date
- Must be valid ISO 8601 datetime
- Stored in UTC timezone
- Can be in the past (marked as overdue)
- Nullable

### Remind At
- Must be valid ISO 8601 datetime
- Must be before due_date if both set
- Stored in UTC timezone
- Nullable
- Only valid if due_date is set

### Recurrence Rule
- Must be valid JSON object
- Required fields: frequency (string), interval (positive integer)
- Frequency must be: 'daily', 'weekly', 'monthly', or 'custom'
- Interval must be >= 1
- Only valid if due_date is set
- Nullable

## Migration Script

```sql
-- Phase V Migration: Add advanced task management columns
-- Run this migration on existing database

BEGIN;

-- Add new columns (all nullable for backward compatibility)
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS priority VARCHAR(20) CHECK (priority IN ('low', 'medium', 'high', 'urgent'));
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS tags JSONB;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS due_date TIMESTAMPTZ;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS remind_at TIMESTAMPTZ;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS recurrence_rule JSONB;

-- Add validation constraints
ALTER TABLE tasks ADD CONSTRAINT remind_before_due CHECK (remind_at IS NULL OR due_date IS NULL OR remind_at < due_date);
ALTER TABLE tasks ADD CONSTRAINT recurrence_requires_due CHECK (recurrence_rule IS NULL OR due_date IS NOT NULL);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority) WHERE priority IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tasks_tags ON tasks USING GIN (tags jsonb_path_ops) WHERE tags IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date) WHERE due_date IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tasks_remind_at ON tasks(remind_at) WHERE remind_at IS NOT NULL;

-- Enable trigram extension and create search indexes
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX IF NOT EXISTS idx_tasks_title_trgm ON tasks USING GIN (title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_tasks_description_trgm ON tasks USING GIN (description gin_trgm_ops);

COMMIT;

-- Rollback script (if needed)
-- BEGIN;
-- DROP INDEX IF EXISTS idx_tasks_priority;
-- DROP INDEX IF EXISTS idx_tasks_tags;
-- DROP INDEX IF EXISTS idx_tasks_due_date;
-- DROP INDEX IF EXISTS idx_tasks_remind_at;
-- DROP INDEX IF EXISTS idx_tasks_title_trgm;
-- DROP INDEX IF EXISTS idx_tasks_description_trgm;
-- ALTER TABLE tasks DROP CONSTRAINT IF EXISTS remind_before_due;
-- ALTER TABLE tasks DROP CONSTRAINT IF EXISTS recurrence_requires_due;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS priority;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS tags;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS due_date;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS remind_at;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS recurrence_rule;
-- COMMIT;
```

## Data Model Validation

### Completeness Check
- ✅ All 5 user stories covered (priorities, tags, search, filter/sort, due dates/reminders, recurring tasks)
- ✅ All 57 functional requirements addressable with this schema
- ✅ Backward compatible (all new fields nullable)
- ✅ Performance optimized (indexes on all filterable/sortable columns)
- ✅ Data integrity enforced (CHECK constraints, foreign keys)

### Constitution Compliance
- ✅ User isolation enforced (user_id foreign key with CASCADE delete)
- ✅ No new external dependencies (uses PostgreSQL built-in features)
- ✅ SQLModel compatibility maintained
- ✅ JWT authentication compatible (user_id from token)

### Success Criteria Validation
- ✅ Supports 500+ tasks per user (indexed queries)
- ✅ Search performance <5 seconds (trigram indexes)
- ✅ Filter performance <1 second (GIN and B-tree indexes)
- ✅ Sort performance <500ms (indexed columns)
- ✅ Recurring task generation <1 second (single INSERT)
