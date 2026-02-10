# Quickstart Guide: Advanced Task Management Features

**Feature**: 001-advanced-task-features
**Date**: 2026-02-09
**Target Audience**: Developers implementing Phase V advanced features

## Overview

This guide provides step-by-step instructions for implementing priorities, tags, search, filtering, sorting, due dates, reminders, and recurring tasks in the Todo AI Chatbot. Follow the phases in order to ensure proper integration and testing.

## Prerequisites

- Existing Phase I-IV implementation (auth, basic CRUD, Cohere chatbot, JWT)
- Python 3.11+ with FastAPI, SQLModel, Neon PostgreSQL
- Next.js 16+ with React, Tailwind CSS
- Cohere API key configured
- Local development environment running

## Implementation Phases

### Phase 1: Database Schema Extension

**Estimated Effort**: 1-2 hours
**Files Modified**: Database migration script

#### Step 1.1: Create Migration Script

Create `backend/migrations/phase_v_advanced_features.sql`:

```sql
BEGIN;

-- Add new columns
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS priority VARCHAR(20) CHECK (priority IN ('low', 'medium', 'high', 'urgent'));
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS tags JSONB;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS due_date TIMESTAMPTZ;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS remind_at TIMESTAMPTZ;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS recurrence_rule JSONB;

-- Add constraints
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
```

#### Step 1.2: Run Migration

```bash
# Connect to Neon database
psql $DATABASE_URL -f backend/migrations/phase_v_advanced_features.sql

# Verify migration
psql $DATABASE_URL -c "\d tasks"
```

#### Step 1.3: Verify Indexes

```bash
psql $DATABASE_URL -c "SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'tasks';"
```

**Acceptance Criteria**:
- ✅ All 5 new columns added (priority, tags, due_date, remind_at, recurrence_rule)
- ✅ All constraints created (remind_before_due, recurrence_requires_due)
- ✅ All 6 indexes created (priority, tags GIN, due_date, remind_at, title trigram, description trigram)
- ✅ pg_trgm extension enabled

---

### Phase 2: Backend Models and Schemas

**Estimated Effort**: 2-3 hours
**Files Modified**: `backend/src/models/task.py`, `backend/src/schemas/task.py`, `backend/src/schemas/filters.py`

#### Step 2.1: Update Task Model

Edit `backend/src/models/task.py`:

```python
from typing import Optional, List
from datetime import datetime, timezone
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

class Task(SQLModel, table=True):
    __tablename__ = "tasks"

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
```

#### Step 2.2: Create Pydantic Schemas

Create `backend/src/schemas/task.py`:

```python
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from models.task import TaskStatus, TaskPriority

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
            raise ValueError('recurrence_rule requires due_date')
        if v:
            if 'frequency' not in v or v['frequency'] not in ['daily', 'weekly', 'monthly', 'custom']:
                raise ValueError('Invalid frequency')
            if 'interval' not in v or v['interval'] < 1:
                raise ValueError('Invalid interval')
        return v

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    tags: Optional[List[str]] = None
    due_date: Optional[datetime] = None
    remind_at: Optional[datetime] = None
    recurrence_rule: Optional[dict] = None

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
    is_overdue: bool = False
    is_recurring: bool = False

    class Config:
        from_attributes = True
```

#### Step 2.3: Create Filter Schemas

Create `backend/src/schemas/filters.py`:

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from models.task import TaskStatus, TaskPriority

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

**Acceptance Criteria**:
- ✅ Task model includes all 5 new fields with correct types
- ✅ TaskCreate schema validates remind_at < due_date
- ✅ TaskCreate schema validates recurrence_rule requires due_date
- ✅ TaskFilterParams schema supports all filter/sort options

---

### Phase 3: Backend Services

**Estimated Effort**: 3-4 hours
**Files Modified**: `backend/src/services/task_service.py`, `backend/src/services/recurring_service.py` (new)

#### Step 3.1: Extend Task Service

Edit `backend/src/services/task_service.py`:

```python
from sqlmodel import select, or_
from typing import List, Optional
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

class TaskService:
    def __init__(self, db):
        self.db = db

    def list_tasks(self, user_id: int, filters: TaskFilterParams) -> List[Task]:
        query = select(Task).where(Task.user_id == user_id)

        # Search
        if filters.search:
            query = query.where(
                or_(
                    Task.title.ilike(f"%{filters.search}%"),
                    Task.description.ilike(f"%{filters.search}%")
                )
            )

        # Filters
        if filters.status:
            query = query.where(Task.status == filters.status)

        if filters.priority:
            query = query.where(Task.priority.in_(filters.priority))

        if filters.tags:
            # JSONB containment
            query = query.where(Task.tags.contains(filters.tags))

        if filters.due_date_from:
            query = query.where(Task.due_date >= filters.due_date_from)

        if filters.due_date_to:
            query = query.where(Task.due_date <= filters.due_date_to)

        # Sorting
        sort_column = {
            "due_date": Task.due_date,
            "priority": Task.priority,
            "created_at": Task.created_at,
            "title": Task.title
        }[filters.sort_by]

        if filters.sort_order == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        # Pagination
        query = query.offset(filters.offset).limit(filters.limit)

        tasks = self.db.exec(query).all()

        # Check reminders
        for task in tasks:
            if task.remind_at and task.remind_at <= datetime.now(timezone.utc) and task.status != TaskStatus.COMPLETED:
                logger.info(f"REMINDER: Task {task.id} '{task.title}' is due soon for user {user_id}")

        return tasks

    def create_task(self, user_id: int, task_data: TaskCreate) -> Task:
        task = Task(
            user_id=user_id,
            **task_data.model_dump()
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def update_task(self, task_id: int, user_id: int, task_data: TaskUpdate) -> Task:
        task = self.db.exec(
            select(Task).where(Task.id == task_id, Task.user_id == user_id)
        ).first()

        if not task:
            raise ValueError("Task not found")

        for key, value in task_data.model_dump(exclude_unset=True).items():
            setattr(task, key, value)

        task.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(task)
        return task
```

#### Step 3.2: Create Recurring Service

Create `backend/src/services/recurring_service.py`:

```python
from datetime import datetime, timedelta, timezone
from dateutil.relativedelta import relativedelta
from models.task import Task
from sqlmodel import select
import logging

logger = logging.getLogger(__name__)

class RecurringService:
    def __init__(self, db):
        self.db = db

    def complete_task_with_recurrence(self, task_id: int, user_id: int) -> dict:
        task = self.db.exec(
            select(Task).where(Task.id == task_id, Task.user_id == user_id)
        ).first()

        if not task:
            raise ValueError("Task not found")

        if task.status == "completed":
            raise ValueError("Task already completed")

        # Mark as completed
        task.status = "completed"
        task.updated_at = datetime.now(timezone.utc)
        self.db.commit()

        next_occurrence = None

        # Create next occurrence if recurring
        if task.recurrence_rule and task.due_date:
            next_due_date = self.calculate_next_due_date(task.due_date, task.recurrence_rule)

            # Idempotency check
            existing = self.db.exec(
                select(Task).where(
                    Task.user_id == user_id,
                    Task.title == task.title,
                    Task.due_date == next_due_date
                )
            ).first()

            if not existing:
                next_remind_at = None
                if task.remind_at and task.due_date:
                    time_before = task.due_date - task.remind_at
                    next_remind_at = next_due_date - time_before

                next_occurrence = Task(
                    user_id=user_id,
                    title=task.title,
                    description=task.description,
                    priority=task.priority,
                    tags=task.tags,
                    due_date=next_due_date,
                    remind_at=next_remind_at,
                    recurrence_rule=task.recurrence_rule
                )
                self.db.add(next_occurrence)
                self.db.commit()
                self.db.refresh(next_occurrence)

                logger.info(f"Created next occurrence for task {task_id}: new task {next_occurrence.id}")

        return {
            "completed_task": task,
            "next_occurrence": next_occurrence
        }

    def calculate_next_due_date(self, current_due: datetime, recurrence: dict) -> datetime:
        frequency = recurrence["frequency"]
        interval = recurrence.get("interval", 1)

        if frequency == "daily":
            return current_due + timedelta(days=interval)
        elif frequency == "weekly":
            return current_due + timedelta(weeks=interval)
        elif frequency == "monthly":
            return current_due + relativedelta(months=interval)
        elif frequency == "custom":
            return current_due + timedelta(days=interval)
        else:
            raise ValueError(f"Invalid frequency: {frequency}")
```

**Acceptance Criteria**:
- ✅ list_tasks supports search, filter, sort with proper SQL queries
- ✅ Reminder logging works on task list retrieval
- ✅ complete_task_with_recurrence creates next occurrence
- ✅ Idempotency check prevents duplicate next occurrences
- ✅ Next occurrence copies all properties correctly

---

### Phase 4: Backend API Endpoints

**Estimated Effort**: 2-3 hours
**Files Modified**: `backend/src/api/tasks.py`

#### Step 4.1: Update Task Endpoints

Edit `backend/src/api/tasks.py`:

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from schemas.task import TaskCreate, TaskUpdate, TaskResponse
from schemas.filters import TaskFilterParams
from services.task_service import TaskService
from services.recurring_service import RecurringService
from auth.jwt import get_current_user

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

@router.post("/", response_model=TaskResponse, status_code=201)
def create_task(
    task_data: TaskCreate,
    user_id: int = Depends(get_current_user),
    db = Depends(get_db)
):
    service = TaskService(db)
    task = service.create_task(user_id, task_data)
    return task

@router.get("/", response_model=dict)
def list_tasks(
    search: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[List[str]] = Query(None),
    tags: Optional[List[str]] = Query(None),
    due_date_from: Optional[datetime] = None,
    due_date_to: Optional[datetime] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    limit: int = 100,
    offset: int = 0,
    user_id: int = Depends(get_current_user),
    db = Depends(get_db)
):
    filters = TaskFilterParams(
        search=search,
        status=status,
        priority=priority,
        tags=tags,
        due_date_from=due_date_from,
        due_date_to=due_date_to,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        offset=offset
    )
    service = TaskService(db)
    tasks = service.list_tasks(user_id, filters)
    return {"tasks": tasks, "total": len(tasks), "limit": limit, "offset": offset}

@router.patch("/{task_id}/complete", response_model=dict)
def complete_task(
    task_id: int,
    user_id: int = Depends(get_current_user),
    db = Depends(get_db)
):
    service = RecurringService(db)
    result = service.complete_task_with_recurrence(task_id, user_id)
    return result
```

**Acceptance Criteria**:
- ✅ POST /api/tasks accepts all new fields
- ✅ GET /api/tasks supports all query parameters
- ✅ PATCH /api/tasks/{id}/complete triggers recurring logic
- ✅ All endpoints enforce JWT authentication
- ✅ All endpoints enforce user ownership

---

### Phase 5: Cohere Agent Enhancement

**Estimated Effort**: 2-3 hours
**Files Modified**: `backend/src/agent/tools.py`, `backend/src/agent/cohere_agent.py`

#### Step 5.1: Update Tool Definitions

Edit `backend/src/agent/tools.py` - add new parameters to existing tools (see contracts/cohere-agent-tools.md for full specifications).

#### Step 5.2: Enhance System Prompt

Edit `backend/src/agent/cohere_agent.py` - add natural language understanding examples for priorities, tags, due dates, reminders, recurrence (see contracts/cohere-agent-tools.md).

**Acceptance Criteria**:
- ✅ add_task tool accepts priority, tags, due_date, remind_at, recurrence_rule
- ✅ list_tasks tool accepts search, filters, sort parameters
- ✅ Agent understands natural language for all new features
- ✅ Agent confirms actions with full details

---

### Phase 6: Frontend UI Components

**Estimated Effort**: 4-5 hours
**Files Modified**: Multiple frontend components

#### Step 6.1: Install Date Library

```bash
cd frontend
npm install date-fns
```

#### Step 6.2: Update TaskForm Component

Edit `frontend/src/components/TaskForm.tsx` - add priority dropdown, tag input, date pickers, recurrence selector (see data-model.md for UI specifications).

#### Step 6.3: Update TaskCard Component

Edit `frontend/src/components/TaskCard.tsx` - add priority badges, tag chips, due date display with calendar icon.

#### Step 6.4: Create Filter Components

Create `frontend/src/components/TaskFilters.tsx`, `frontend/src/components/TaskSearch.tsx`, `frontend/src/components/TaskSort.tsx`.

#### Step 6.5: Update Task List Page

Edit `frontend/src/app/tasks/page.tsx` - integrate filters, search, sort components.

**Acceptance Criteria**:
- ✅ TaskForm includes all new input fields
- ✅ TaskCard displays priority badges with correct colors
- ✅ TaskCard displays tag chips
- ✅ TaskCard displays due date with calendar icon
- ✅ Overdue tasks highlighted in red
- ✅ Filter/search/sort UI functional and responsive

---

### Phase 7: Testing and Validation

**Estimated Effort**: 2-3 hours

#### Step 7.1: Backend Unit Tests

Create `backend/tests/unit/test_task_service.py`, `backend/tests/unit/test_recurring_service.py`.

#### Step 7.2: Backend Integration Tests

Create `backend/tests/integration/test_tasks_api.py` - test all endpoints with new parameters.

#### Step 7.3: Frontend Component Tests

Create `frontend/tests/components/TaskForm.test.tsx`, `frontend/tests/components/TaskFilters.test.tsx`.

#### Step 7.4: Manual Verification Checklist

- [ ] Create task with priority, tags, due date, reminder
- [ ] Create recurring task (daily, weekly, monthly)
- [ ] Complete recurring task and verify next occurrence created
- [ ] Search for tasks by keyword
- [ ] Filter by priority, tags, status, due date range
- [ ] Sort by due date, priority, created date, title
- [ ] Verify reminder logging in backend logs
- [ ] Test all features via AI chatbot
- [ ] Verify no regressions in Phase I-IV features
- [ ] Test with 500+ tasks for performance

**Acceptance Criteria**:
- ✅ All unit tests pass
- ✅ All integration tests pass
- ✅ All manual verification items checked
- ✅ Performance meets success criteria

---

## Troubleshooting

### Issue: Migration fails with "column already exists"
**Solution**: Drop the column first or use `IF NOT EXISTS` clause

### Issue: JSONB queries slow
**Solution**: Verify GIN index created with `jsonb_path_ops`

### Issue: Recurring task creates duplicates
**Solution**: Check idempotency logic in RecurringService

### Issue: Reminder not logging
**Solution**: Verify remind_at timestamp is in UTC and in the past

### Issue: Search returns no results
**Solution**: Verify pg_trgm extension enabled and trigram indexes created

## Performance Optimization

1. **Database Indexes**: Ensure all indexes created (priority, tags GIN, due_date, trigram)
2. **Query Optimization**: Use EXPLAIN ANALYZE to verify index usage
3. **Pagination**: Always use limit/offset for large result sets
4. **Caching**: Consider caching frequently accessed task lists (optional)

## Rollback Procedure

If issues arise, rollback database migration:

```sql
BEGIN;
DROP INDEX IF EXISTS idx_tasks_priority;
DROP INDEX IF EXISTS idx_tasks_tags;
DROP INDEX IF EXISTS idx_tasks_due_date;
DROP INDEX IF EXISTS idx_tasks_remind_at;
DROP INDEX IF EXISTS idx_tasks_title_trgm;
DROP INDEX IF EXISTS idx_tasks_description_trgm;
ALTER TABLE tasks DROP CONSTRAINT IF EXISTS remind_before_due;
ALTER TABLE tasks DROP CONSTRAINT IF EXISTS recurrence_requires_due;
ALTER TABLE tasks DROP COLUMN IF EXISTS priority;
ALTER TABLE tasks DROP COLUMN IF EXISTS tags;
ALTER TABLE tasks DROP COLUMN IF EXISTS due_date;
ALTER TABLE tasks DROP COLUMN IF EXISTS remind_at;
ALTER TABLE tasks DROP COLUMN IF EXISTS recurrence_rule;
COMMIT;
```

## Next Steps

After completing all phases:
1. Run full test suite
2. Deploy to staging environment
3. Perform user acceptance testing
4. Document any issues or edge cases discovered
5. Deploy to production
6. Monitor performance and error rates
7. Gather user feedback

## Support

For questions or issues during implementation:
- Review contracts in `specs/001-advanced-task-features/contracts/`
- Check data model in `specs/001-advanced-task-features/data-model.md`
- Refer to research decisions in `specs/001-advanced-task-features/research.md`
