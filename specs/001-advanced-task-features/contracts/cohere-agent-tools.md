# API Contract: Cohere Agent Tools (Extended)

**Feature**: 001-advanced-task-features
**Date**: 2026-02-09

## Overview

Extended Cohere agent tool definitions for natural language task management with support for priorities, tags, search, filtering, sorting, due dates, reminders, and recurring tasks.

## Tool Definitions

### 1. add_task (Extended)

Creates a new task with optional advanced features through natural language.

**Tool Schema**:
```json
{
  "name": "add_task",
  "description": "Create a new task with optional priority, tags, due date, reminder, and recurrence. Examples: 'Add urgent task meeting with tags work and client due tomorrow at 3pm remind 30 minutes before', 'Add task buy groceries repeat daily'",
  "parameter_definitions": {
    "title": {
      "description": "Task title (required)",
      "type": "string",
      "required": true
    },
    "description": {
      "description": "Task description (optional)",
      "type": "string",
      "required": false
    },
    "priority": {
      "description": "Task priority: low, medium, high, or urgent (optional)",
      "type": "string",
      "required": false
    },
    "tags": {
      "description": "Array of tags for categorization (optional, max 50 tags)",
      "type": "array",
      "items": {"type": "string"},
      "required": false
    },
    "due_date": {
      "description": "Due date in ISO 8601 format (optional). Examples: '2026-02-15T17:00:00Z', 'tomorrow at 3pm', 'next Monday'",
      "type": "string",
      "required": false
    },
    "remind_at": {
      "description": "Reminder time in ISO 8601 format (optional, must be before due_date). Examples: '30 minutes before', '1 hour before', '2026-02-15T16:30:00Z'",
      "type": "string",
      "required": false
    },
    "recurrence_rule": {
      "description": "Recurrence pattern (optional, requires due_date). Object with 'frequency' (daily/weekly/monthly/custom) and 'interval' (positive integer). Examples: {'frequency': 'daily', 'interval': 1}, {'frequency': 'weekly', 'interval': 2}",
      "type": "object",
      "required": false
    }
  }
}
```

**Natural Language Examples**:
- "Add urgent task meeting with tags work and client"
- "Add task buy groceries due tomorrow at 5pm remind 1 hour before"
- "Add high priority task review code with tags work and review"
- "Add task water plants repeat daily"
- "Add task team sync due next Monday at 10am repeat weekly"

**Tool Implementation** (Python):
```python
def add_task(title: str, description: str = None, priority: str = None,
             tags: List[str] = None, due_date: str = None,
             remind_at: str = None, recurrence_rule: dict = None,
             user_id: int = None) -> dict:
    """
    Create a new task with advanced features.

    Args:
        title: Task title (required)
        description: Task description (optional)
        priority: Priority level (low/medium/high/urgent, optional)
        tags: List of tags (optional)
        due_date: Due date ISO string or natural language (optional)
        remind_at: Reminder time ISO string or relative (optional)
        recurrence_rule: Recurrence pattern dict (optional)
        user_id: User ID from JWT (required)

    Returns:
        Created task object
    """
    # Parse natural language dates if needed
    if due_date and not is_iso_format(due_date):
        due_date = parse_natural_date(due_date)

    if remind_at and not is_iso_format(remind_at):
        remind_at = parse_relative_time(remind_at, due_date)

    # Validate
    if remind_at and due_date and remind_at >= due_date:
        raise ValueError("Reminder must be before due date")

    if recurrence_rule and not due_date:
        raise ValueError("Recurrence requires due date")

    # Create task
    task = Task(
        user_id=user_id,
        title=title,
        description=description,
        priority=priority,
        tags=tags,
        due_date=due_date,
        remind_at=remind_at,
        recurrence_rule=recurrence_rule
    )
    db.add(task)
    db.commit()

    return task.dict()
```

---

### 2. list_tasks (Extended)

Lists tasks with optional search, filtering, and sorting through natural language.

**Tool Schema**:
```json
{
  "name": "list_tasks",
  "description": "List tasks with optional search, filters, and sorting. Examples: 'Show high priority tasks', 'Show tasks tagged work due this week', 'Search for meeting tasks', 'Show all tasks sorted by due date'",
  "parameter_definitions": {
    "search": {
      "description": "Search query for title and description (optional)",
      "type": "string",
      "required": false
    },
    "status": {
      "description": "Filter by status: todo, in-progress, or completed (optional)",
      "type": "string",
      "required": false
    },
    "priority": {
      "description": "Filter by priority levels (optional). Can be single value or array.",
      "type": "array",
      "items": {"type": "string"},
      "required": false
    },
    "tags": {
      "description": "Filter by tags (optional). Shows tasks containing any of these tags.",
      "type": "array",
      "items": {"type": "string"},
      "required": false
    },
    "due_date_from": {
      "description": "Filter tasks due after this date (optional)",
      "type": "string",
      "required": false
    },
    "due_date_to": {
      "description": "Filter tasks due before this date (optional)",
      "type": "string",
      "required": false
    },
    "sort_by": {
      "description": "Sort column: due_date, priority, created_at, or title (optional, default: created_at)",
      "type": "string",
      "required": false
    },
    "sort_order": {
      "description": "Sort direction: asc or desc (optional, default: desc)",
      "type": "string",
      "required": false
    }
  }
}
```

**Natural Language Examples**:
- "Show high priority tasks"
- "Show tasks tagged work"
- "Show urgent and high priority tasks due this week"
- "Search for meeting"
- "Show completed tasks"
- "Show all tasks sorted by due date"
- "Show overdue tasks"

**Tool Implementation** (Python):
```python
def list_tasks(user_id: int, search: str = None, status: str = None,
               priority: List[str] = None, tags: List[str] = None,
               due_date_from: str = None, due_date_to: str = None,
               sort_by: str = "created_at", sort_order: str = "desc") -> dict:
    """
    List tasks with filters and sorting.

    Args:
        user_id: User ID from JWT (required)
        search: Search query (optional)
        status: Status filter (optional)
        priority: Priority filter array (optional)
        tags: Tags filter array (optional)
        due_date_from: Due date range start (optional)
        due_date_to: Due date range end (optional)
        sort_by: Sort column (optional)
        sort_order: Sort direction (optional)

    Returns:
        List of tasks matching filters
    """
    query = select(Task).where(Task.user_id == user_id)

    # Search
    if search:
        query = query.where(
            or_(
                Task.title.ilike(f"%{search}%"),
                Task.description.ilike(f"%{search}%")
            )
        )

    # Filters
    if status:
        query = query.where(Task.status == status)

    if priority:
        query = query.where(Task.priority.in_(priority))

    if tags:
        # JSONB containment query
        query = query.where(Task.tags.contains(tags))

    if due_date_from:
        query = query.where(Task.due_date >= due_date_from)

    if due_date_to:
        query = query.where(Task.due_date <= due_date_to)

    # Sorting
    sort_column = {
        "due_date": Task.due_date,
        "priority": Task.priority,
        "created_at": Task.created_at,
        "title": Task.title
    }[sort_by]

    if sort_order == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    tasks = db.execute(query).scalars().all()

    # Check for due reminders
    for task in tasks:
        if task.remind_at and task.remind_at <= datetime.now(timezone.utc) and task.status != "completed":
            logger.info(f"REMINDER: Task {task.id} '{task.title}' is due soon")

    return {"tasks": [task.dict() for task in tasks], "total": len(tasks)}
```

---

### 3. update_task (Extended)

Updates an existing task with optional advanced features through natural language.

**Tool Schema**:
```json
{
  "name": "update_task",
  "description": "Update an existing task. Examples: 'Update task 5 priority to urgent', 'Add tag work to task 3', 'Set task 7 due date to tomorrow', 'Make task 5 repeat weekly'",
  "parameter_definitions": {
    "task_id": {
      "description": "Task ID to update (required)",
      "type": "integer",
      "required": true
    },
    "title": {
      "description": "New task title (optional)",
      "type": "string",
      "required": false
    },
    "description": {
      "description": "New task description (optional)",
      "type": "string",
      "required": false
    },
    "status": {
      "description": "New status: todo, in-progress, or completed (optional)",
      "type": "string",
      "required": false
    },
    "priority": {
      "description": "New priority: low, medium, high, or urgent (optional)",
      "type": "string",
      "required": false
    },
    "tags": {
      "description": "New tags array (replaces existing tags, optional)",
      "type": "array",
      "items": {"type": "string"},
      "required": false
    },
    "due_date": {
      "description": "New due date (optional)",
      "type": "string",
      "required": false
    },
    "remind_at": {
      "description": "New reminder time (optional)",
      "type": "string",
      "required": false
    },
    "recurrence_rule": {
      "description": "New recurrence pattern (optional)",
      "type": "object",
      "required": false
    }
  }
}
```

**Natural Language Examples**:
- "Update task 5 priority to urgent"
- "Add tags work and client to task 3"
- "Set task 7 due date to tomorrow at 3pm"
- "Make task 5 repeat weekly"
- "Change task 2 status to in-progress"

---

### 4. complete_task (Extended)

Marks a task as completed and automatically creates next occurrence if recurring.

**Tool Schema**:
```json
{
  "name": "complete_task",
  "description": "Mark a task as completed. If the task is recurring, automatically creates the next occurrence. Examples: 'Complete task 5', 'Mark task 3 as done', 'Finish task 7'",
  "parameter_definitions": {
    "task_id": {
      "description": "Task ID to complete (required)",
      "type": "integer",
      "required": true
    }
  }
}
```

**Natural Language Examples**:
- "Complete task 5"
- "Mark task 3 as done"
- "Finish the meeting task"

**Tool Implementation** (Python):
```python
def complete_task(task_id: int, user_id: int) -> dict:
    """
    Complete a task and create next occurrence if recurring.

    Args:
        task_id: Task ID to complete
        user_id: User ID from JWT

    Returns:
        Completed task and next occurrence (if recurring)
    """
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()

    if not task:
        raise ValueError("Task not found")

    if task.status == "completed":
        raise ValueError("Task already completed")

    # Mark as completed
    task.status = "completed"
    task.updated_at = datetime.now(timezone.utc)
    db.commit()

    next_occurrence = None

    # Create next occurrence if recurring
    if task.recurrence_rule and task.due_date:
        next_due_date = calculate_next_due_date(task.due_date, task.recurrence_rule)

        # Check for duplicate (idempotency)
        existing = db.query(Task).filter(
            Task.user_id == user_id,
            Task.title == task.title,
            Task.due_date == next_due_date
        ).first()

        if not existing:
            next_occurrence = Task(
                user_id=user_id,
                title=task.title,
                description=task.description,
                priority=task.priority,
                tags=task.tags,
                due_date=next_due_date,
                remind_at=calculate_next_remind_at(next_due_date, task.due_date, task.remind_at),
                recurrence_rule=task.recurrence_rule
            )
            db.add(next_occurrence)
            db.commit()

    return {
        "completed_task": task.dict(),
        "next_occurrence": next_occurrence.dict() if next_occurrence else None
    }
```

---

### 5. delete_task

Deletes a task (unchanged from Phase I-IV).

**Tool Schema**:
```json
{
  "name": "delete_task",
  "description": "Delete a task permanently. Examples: 'Delete task 5', 'Remove the old task', 'Delete task about groceries'",
  "parameter_definitions": {
    "task_id": {
      "description": "Task ID to delete (required)",
      "type": "integer",
      "required": true
    }
  }
}
```

---

## Natural Language Understanding Enhancements

### System Prompt Extensions

Add to Cohere agent system prompt:

```
You are an AI task management assistant with advanced features:

PRIORITIES:
- Recognize priority keywords: "urgent", "high priority", "important" → high/urgent
- "low priority", "not urgent" → low
- Default: no priority (null)

TAGS:
- Extract tags from "with tag X", "tagged X and Y", "tag: X, Y"
- Multiple tags: ["work", "meeting", "client"]

DUE DATES:
- Parse natural language: "tomorrow", "next Monday", "in 3 days", "Feb 15 at 3pm"
- Convert to ISO 8601 UTC timestamps

REMINDERS:
- Parse relative: "remind 30 minutes before", "remind 1 hour before"
- Parse absolute: "remind at 2pm", "remind tomorrow at 9am"
- Calculate remind_at from due_date and offset

RECURRENCE:
- "repeat daily" → {"frequency": "daily", "interval": 1}
- "repeat weekly" → {"frequency": "weekly", "interval": 1}
- "repeat every 3 days" → {"frequency": "custom", "interval": 3}
- "repeat monthly" → {"frequency": "monthly", "interval": 1}

SEARCH & FILTER:
- "show high priority tasks" → list_tasks(priority=["high"])
- "show tasks tagged work" → list_tasks(tags=["work"])
- "search for meeting" → list_tasks(search="meeting")
- "show overdue tasks" → list_tasks(due_date_to=now)

Always confirm actions with details: "Created urgent task 'Meeting' with tags work, client, due tomorrow at 3pm, repeating weekly."
```

## Date/Time Parsing Utilities

```python
from dateutil.parser import parse as parse_date
from dateutil.relativedelta import relativedelta
import parsedatetime

def parse_natural_date(natural_string: str) -> datetime:
    """Parse natural language date to datetime."""
    cal = parsedatetime.Calendar()
    time_struct, parse_status = cal.parse(natural_string)
    return datetime(*time_struct[:6], tzinfo=timezone.utc)

def parse_relative_time(relative_string: str, base_date: datetime) -> datetime:
    """Parse relative time like '30 minutes before' to absolute datetime."""
    if "minute" in relative_string:
        minutes = int(re.search(r'\d+', relative_string).group())
        return base_date - timedelta(minutes=minutes)
    elif "hour" in relative_string:
        hours = int(re.search(r'\d+', relative_string).group())
        return base_date - timedelta(hours=hours)
    elif "day" in relative_string:
        days = int(re.search(r'\d+', relative_string).group())
        return base_date - timedelta(days=days)
    else:
        return parse_natural_date(relative_string)

def calculate_next_due_date(current_due: datetime, recurrence: dict) -> datetime:
    """Calculate next due date based on recurrence rule."""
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
```

## Testing Examples

### Test Case 1: Create Urgent Task with Tags and Due Date
**Input**: "Add urgent task client meeting with tags work and client due tomorrow at 3pm"
**Expected Tool Call**:
```json
{
  "tool": "add_task",
  "parameters": {
    "title": "client meeting",
    "priority": "urgent",
    "tags": ["work", "client"],
    "due_date": "2026-02-10T15:00:00Z"
  }
}
```

### Test Case 2: Create Recurring Task
**Input**: "Add task water plants repeat daily"
**Expected Tool Call**:
```json
{
  "tool": "add_task",
  "parameters": {
    "title": "water plants",
    "recurrence_rule": {"frequency": "daily", "interval": 1}
  }
}
```

### Test Case 3: Filter High Priority Tasks
**Input**: "Show high priority tasks tagged urgent"
**Expected Tool Call**:
```json
{
  "tool": "list_tasks",
  "parameters": {
    "priority": ["high"],
    "tags": ["urgent"]
  }
}
```

### Test Case 4: Complete Recurring Task
**Input**: "Complete task 5"
**Expected**: Task 5 marked completed, next occurrence created automatically
