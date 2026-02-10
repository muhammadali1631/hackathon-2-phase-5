# Recurring Tasks Skill

A comprehensive recurring task management system that supports tasks repeating at daily, weekly, monthly, or custom intervals with automatic next occurrence generation.

## Purpose

Support tasks that repeat on configurable schedules (daily/weekly/monthly/custom interval) with automatic creation of next occurrences upon completion.

## API Endpoints

### `create_recurring_task(title: str, description?: str, frequency: str, interval?: int, start_date?: datetime)` → `POST /api/recurring-tasks`
Creates a new recurring task with the specified recurrence pattern.

**Parameters:**
- `title` (str, required): The title of the recurring task
- `description` (str, optional): Additional details about the task
- `frequency` (str, required): Recurrence frequency - "daily" | "weekly" | "monthly" | "custom"
- `interval` (int, optional): For custom frequency, repeat every N days (default: 1)
- `start_date` (datetime, optional): When the recurrence starts (default: now)

**Response:**
- Returns the created recurring task object with ID, recurrence rule, and next_due_date

### `list_recurring_tasks(status?: str, frequency?: str)` → `GET /api/recurring-tasks`
Retrieves a list of all recurring tasks with optional filtering.

**Parameters:**
- `status` (str, optional): Filter by status ('active', 'paused', 'completed')
- `frequency` (str, optional): Filter by frequency ('daily', 'weekly', 'monthly', 'custom')

**Response:**
- Returns an array of recurring task objects matching the criteria

### `get_recurring_task(id: int)` → `GET /api/recurring-tasks/{id}`
Retrieves a specific recurring task by its ID.

**Parameters:**
- `id` (int): The unique identifier of the recurring task

**Response:**
- Returns the recurring task object or a 404 error if not found

### `update_recurring_task(id: int, updates)` → `PUT /api/recurring-tasks/{id}`
Updates an existing recurring task's properties or recurrence rule.

**Parameters:**
- `id` (int): The unique identifier of the recurring task to update
- `updates` (object): Object containing the properties to update (title, description, frequency, interval, etc.)

**Response:**
- Returns the updated recurring task object or a 404 error if not found

### `complete_recurring_task_occurrence(id: int)` → `POST /api/recurring-tasks/{id}/complete`
Marks the current occurrence as completed and triggers automatic creation of the next occurrence.

**Parameters:**
- `id` (int): The unique identifier of the recurring task to complete

**Response:**
- Returns the updated recurring task object with new next_due_date
- Publishes "task-completed" event to the event bus

**Behavior:**
1. Marks current occurrence as completed
2. Publishes "task-completed" event with task details
3. Recurring Task Service consumes the event
4. Automatically calculates and creates next occurrence based on recurrence rule
5. Updates next_due_date field

### `pause_recurring_task(id: int)` → `PATCH /api/recurring-tasks/{id}/pause`
Pauses a recurring task, preventing automatic creation of new occurrences.

**Parameters:**
- `id` (int): The unique identifier of the recurring task to pause

**Response:**
- Returns the recurring task object with status set to 'paused'

### `resume_recurring_task(id: int)` → `PATCH /api/recurring-tasks/{id}/resume`
Resumes a paused recurring task.

**Parameters:**
- `id` (int): The unique identifier of the recurring task to resume

**Response:**
- Returns the recurring task object with status set to 'active'

### `delete_recurring_task(id: int)` → `DELETE /api/recurring-tasks/{id}`
Removes a recurring task by its ID.

**Parameters:**
- `id` (int): The unique identifier of the recurring task to delete

**Response:**
- Returns 204 No Content on successful deletion or 404 if not found

## Data Model

### Recurring Task Object
```typescript
{
  id: number,                    // Unique identifier
  title: string,                 // Task title
  description?: string,          // Optional description
  status: 'active' | 'paused' | 'completed', // Current status
  frequency: 'daily' | 'weekly' | 'monthly' | 'custom', // Recurrence frequency
  interval: number,              // For custom frequency (e.g., every 3 days)
  next_due_date: Date,           // Next occurrence date/time
  last_completed_date?: Date,    // Last time task was completed
  recurrence_json: RecurrenceRule, // Full recurrence configuration
  createdAt: Date,               // Creation timestamp
  updatedAt: Date                // Last update timestamp
}
```

### Recurrence Rule Object
```typescript
{
  frequency: 'daily' | 'weekly' | 'monthly' | 'custom',
  interval: number,              // Repeat every N units
  start_date: Date,              // When recurrence started
  end_date?: Date,               // Optional end date for recurrence
  occurrences_count?: number,    // Optional limit on number of occurrences
  completed_count: number        // Number of times completed
}
```

## Database Schema Changes

### Tasks Table - New Column
```sql
ALTER TABLE tasks ADD COLUMN recurrence_json JSONB;
```

This column stores the complete recurrence rule as JSON, enabling flexible recurrence patterns without schema changes.

## Event-Driven Architecture

### Event: task-completed
Published when a recurring task occurrence is completed.

**Event Payload:**
```typescript
{
  event_type: 'task-completed',
  task_id: number,
  completed_at: Date,
  recurrence_json: RecurrenceRule,
  next_due_date: Date
}
```

### Recurring Task Service
A background service that:
1. Subscribes to "task-completed" events
2. Calculates next occurrence date based on recurrence rule
3. Creates new task occurrence automatically
4. Updates next_due_date in the recurring task record

**Next Occurrence Calculation Logic:**
- **Daily**: next_due_date = last_completed_date + 1 day
- **Weekly**: next_due_date = last_completed_date + 7 days
- **Monthly**: next_due_date = last_completed_date + 1 month (same day)
- **Custom**: next_due_date = last_completed_date + (interval × days)

## Implementation Details

- All endpoints follow RESTful conventions
- Proper HTTP status codes are returned (200, 201, 204, 400, 404, 500)
- Input validation ensures valid frequency values and positive intervals
- Event publishing uses message queue (e.g., RabbitMQ, Redis Pub/Sub, or AWS EventBridge)
- Recurring Task Service runs as a separate microservice or background worker
- Idempotency is ensured for event processing to prevent duplicate occurrences
- Database transactions ensure atomicity of completion + next occurrence creation

## Usage Examples

### Creating a Daily Recurring Task
```javascript
// POST /api/recurring-tasks
{
  "title": "Daily standup",
  "description": "Team sync meeting",
  "frequency": "daily",
  "start_date": "2026-02-10T09:00:00Z"
}
```

### Creating a Custom Interval Recurring Task
```javascript
// POST /api/recurring-tasks
{
  "title": "Water plants",
  "description": "Water all office plants",
  "frequency": "custom",
  "interval": 3,  // Every 3 days
  "start_date": "2026-02-10T08:00:00Z"
}
```

### Completing a Recurring Task Occurrence
```javascript
// POST /api/recurring-tasks/1/complete
// Response includes updated next_due_date
{
  "id": 1,
  "title": "Daily standup",
  "status": "active",
  "frequency": "daily",
  "next_due_date": "2026-02-11T09:00:00Z",
  "last_completed_date": "2026-02-10T09:15:00Z",
  "recurrence_json": {
    "frequency": "daily",
    "interval": 1,
    "start_date": "2026-02-10T09:00:00Z",
    "completed_count": 1
  }
}
```

### Pausing a Recurring Task
```javascript
// PATCH /api/recurring-tasks/1/pause
// Prevents automatic creation of new occurrences
{
  "id": 1,
  "title": "Daily standup",
  "status": "paused",
  "next_due_date": "2026-02-11T09:00:00Z"
}
```

## Error Handling

- **400 Bad Request**: Invalid frequency value or negative interval
- **404 Not Found**: Recurring task ID does not exist
- **409 Conflict**: Attempting to complete an already completed occurrence
- **500 Internal Server Error**: Event publishing or service communication failure

## Testing Considerations

- Unit tests for next occurrence calculation logic
- Integration tests for event publishing and consumption
- End-to-end tests for complete workflow (create → complete → verify next occurrence)
- Edge case tests: month-end dates, leap years, timezone handling
- Idempotency tests: duplicate event processing should not create duplicate occurrences
