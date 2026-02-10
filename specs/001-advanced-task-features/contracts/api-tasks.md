# API Contract: Tasks Endpoints (Extended)

**Feature**: 001-advanced-task-features
**Date**: 2026-02-09
**Base URL**: `/api/tasks`

## Overview

Extended task management API with support for priorities, tags, search, filtering, sorting, due dates, reminders, and recurring tasks. All endpoints require JWT authentication and enforce user isolation.

## Authentication

All endpoints require `Authorization: Bearer <jwt_token>` header. The `user_id` is extracted from the JWT token and used for all database operations.

## Endpoints

### 1. Create Task (Extended)

**POST** `/api/tasks`

Creates a new task with optional advanced features.

**Request Headers**:
```
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

**Request Body**:
```json
{
  "title": "Complete project documentation",
  "description": "Write comprehensive docs for Phase V features",
  "priority": "high",
  "tags": ["work", "documentation"],
  "due_date": "2026-02-15T17:00:00Z",
  "remind_at": "2026-02-15T16:30:00Z",
  "recurrence_rule": {
    "frequency": "weekly",
    "interval": 1
  }
}
```

**Request Body Schema**:
- `title` (string, required): Task title (1-255 characters)
- `description` (string, optional): Task description
- `priority` (string, optional): One of: "low", "medium", "high", "urgent"
- `tags` (array of strings, optional): Up to 50 tags, each max 50 characters
- `due_date` (ISO 8601 datetime, optional): Task due date in UTC
- `remind_at` (ISO 8601 datetime, optional): Reminder time in UTC (must be before due_date)
- `recurrence_rule` (object, optional): Recurrence pattern (requires due_date)
  - `frequency` (string, required): "daily", "weekly", "monthly", or "custom"
  - `interval` (integer, required): Positive integer (e.g., 1 for daily, 2 for bi-weekly)

**Success Response** (201 Created):
```json
{
  "id": 123,
  "user_id": 456,
  "title": "Complete project documentation",
  "description": "Write comprehensive docs for Phase V features",
  "status": "todo",
  "priority": "high",
  "tags": ["work", "documentation"],
  "due_date": "2026-02-15T17:00:00Z",
  "remind_at": "2026-02-15T16:30:00Z",
  "recurrence_rule": {
    "frequency": "weekly",
    "interval": 1
  },
  "created_at": "2026-02-09T10:00:00Z",
  "updated_at": "2026-02-09T10:00:00Z",
  "is_overdue": false,
  "is_recurring": true
}
```

**Error Responses**:
- `400 Bad Request`: Invalid request body (validation errors)
  ```json
  {"detail": "remind_at must be before due_date"}
  ```
- `401 Unauthorized`: Missing or invalid JWT token
- `422 Unprocessable Entity`: Schema validation failed

---

### 2. List Tasks (Extended with Filters)

**GET** `/api/tasks`

Retrieves tasks with optional search, filtering, and sorting.

**Request Headers**:
```
Authorization: Bearer <jwt_token>
```

**Query Parameters**:
- `search` (string, optional): Full-text search on title and description
- `status` (string, optional): Filter by status ("todo", "in-progress", "completed")
- `priority` (array, optional): Filter by priority levels (e.g., `priority=high&priority=urgent`)
- `tags` (array, optional): Filter by tags (e.g., `tags=work&tags=urgent`)
- `due_date_from` (ISO 8601 datetime, optional): Filter tasks due after this date
- `due_date_to` (ISO 8601 datetime, optional): Filter tasks due before this date
- `sort_by` (string, optional): Sort column ("due_date", "priority", "created_at", "title") - default: "created_at"
- `sort_order` (string, optional): Sort direction ("asc", "desc") - default: "desc"
- `limit` (integer, optional): Max results (1-1000) - default: 100
- `offset` (integer, optional): Pagination offset - default: 0

**Example Request**:
```
GET /api/tasks?search=meeting&priority=high&priority=urgent&tags=work&sort_by=due_date&sort_order=asc&limit=50
```

**Success Response** (200 OK):
```json
{
  "tasks": [
    {
      "id": 123,
      "user_id": 456,
      "title": "Team meeting preparation",
      "description": "Prepare slides for weekly sync",
      "status": "todo",
      "priority": "high",
      "tags": ["work", "meeting"],
      "due_date": "2026-02-10T14:00:00Z",
      "remind_at": "2026-02-10T13:30:00Z",
      "recurrence_rule": null,
      "created_at": "2026-02-09T10:00:00Z",
      "updated_at": "2026-02-09T10:00:00Z",
      "is_overdue": false,
      "is_recurring": false
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `422 Unprocessable Entity`: Invalid query parameters

---

### 3. Get Task by ID

**GET** `/api/tasks/{task_id}`

Retrieves a single task by ID (user must own the task).

**Request Headers**:
```
Authorization: Bearer <jwt_token>
```

**Path Parameters**:
- `task_id` (integer, required): Task ID

**Success Response** (200 OK):
```json
{
  "id": 123,
  "user_id": 456,
  "title": "Complete project documentation",
  "description": "Write comprehensive docs for Phase V features",
  "status": "todo",
  "priority": "high",
  "tags": ["work", "documentation"],
  "due_date": "2026-02-15T17:00:00Z",
  "remind_at": "2026-02-15T16:30:00Z",
  "recurrence_rule": {
    "frequency": "weekly",
    "interval": 1
  },
  "created_at": "2026-02-09T10:00:00Z",
  "updated_at": "2026-02-09T10:00:00Z",
  "is_overdue": false,
  "is_recurring": true
}
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `404 Not Found`: Task not found or user doesn't own the task

---

### 4. Update Task (Extended)

**PUT** `/api/tasks/{task_id}`

Updates an existing task with optional advanced features.

**Request Headers**:
```
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

**Path Parameters**:
- `task_id` (integer, required): Task ID

**Request Body** (all fields optional):
```json
{
  "title": "Updated title",
  "description": "Updated description",
  "status": "in-progress",
  "priority": "urgent",
  "tags": ["work", "urgent", "client"],
  "due_date": "2026-02-16T17:00:00Z",
  "remind_at": "2026-02-16T16:00:00Z",
  "recurrence_rule": {
    "frequency": "daily",
    "interval": 1
  }
}
```

**Success Response** (200 OK):
```json
{
  "id": 123,
  "user_id": 456,
  "title": "Updated title",
  "description": "Updated description",
  "status": "in-progress",
  "priority": "urgent",
  "tags": ["work", "urgent", "client"],
  "due_date": "2026-02-16T17:00:00Z",
  "remind_at": "2026-02-16T16:00:00Z",
  "recurrence_rule": {
    "frequency": "daily",
    "interval": 1
  },
  "created_at": "2026-02-09T10:00:00Z",
  "updated_at": "2026-02-09T11:30:00Z",
  "is_overdue": false,
  "is_recurring": true
}
```

**Error Responses**:
- `400 Bad Request`: Invalid request body (validation errors)
- `401 Unauthorized`: Missing or invalid JWT token
- `404 Not Found`: Task not found or user doesn't own the task
- `422 Unprocessable Entity`: Schema validation failed

---

### 5. Complete Task (Triggers Recurring Logic)

**PATCH** `/api/tasks/{task_id}/complete`

Marks a task as completed. If the task has a recurrence rule, automatically creates the next occurrence.

**Request Headers**:
```
Authorization: Bearer <jwt_token>
```

**Path Parameters**:
- `task_id` (integer, required): Task ID

**Success Response** (200 OK):
```json
{
  "completed_task": {
    "id": 123,
    "status": "completed",
    "updated_at": "2026-02-09T12:00:00Z"
  },
  "next_occurrence": {
    "id": 124,
    "title": "Complete project documentation",
    "due_date": "2026-02-22T17:00:00Z",
    "recurrence_rule": {
      "frequency": "weekly",
      "interval": 1
    },
    "created_at": "2026-02-09T12:00:00Z"
  }
}
```

**Success Response (Non-Recurring)** (200 OK):
```json
{
  "completed_task": {
    "id": 123,
    "status": "completed",
    "updated_at": "2026-02-09T12:00:00Z"
  },
  "next_occurrence": null
}
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `404 Not Found`: Task not found or user doesn't own the task
- `409 Conflict`: Task already completed

---

### 6. Delete Task

**DELETE** `/api/tasks/{task_id}`

Deletes a task (user must own the task).

**Request Headers**:
```
Authorization: Bearer <jwt_token>
```

**Path Parameters**:
- `task_id` (integer, required): Task ID

**Success Response** (204 No Content)

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `404 Not Found`: Task not found or user doesn't own the task

---

## Data Types

### Priority Enum
- `"low"`: Low priority (gray badge)
- `"medium"`: Medium priority (blue badge)
- `"high"`: High priority (orange badge)
- `"urgent"`: Urgent priority (red badge)

### Status Enum
- `"todo"`: Not started
- `"in-progress"`: Currently working on
- `"completed"`: Finished

### Recurrence Rule Object
```typescript
{
  frequency: "daily" | "weekly" | "monthly" | "custom",
  interval: number  // positive integer
}
```

## Validation Rules

1. **remind_at validation**: Must be before due_date if both are set
2. **recurrence_rule validation**: Requires due_date to be set
3. **tags validation**: Maximum 50 tags, each max 50 characters
4. **title validation**: Required, 1-255 characters
5. **User isolation**: All operations filtered by user_id from JWT

## Performance Guarantees

- List tasks (500 tasks): <2 seconds
- Search (100+ tasks): <5 seconds
- Filter operations: <1 second
- Sort operations: <500ms
- Complete task with recurring: <1 second

## Backward Compatibility

All new fields (priority, tags, due_date, remind_at, recurrence_rule) are optional. Existing clients can continue using the API without changes. Tasks created without new fields will have null values for these fields.
