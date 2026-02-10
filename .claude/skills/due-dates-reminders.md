# Due Dates & Reminders Skill

A comprehensive task reminder system that uses Dapr Jobs API to schedule automatic reminders for tasks with due dates, triggering notifications via event-driven architecture.

## Purpose

Enable tasks with due dates to automatically send reminders at specified times using Dapr Jobs API for precise scheduling, with notifications delivered through push notifications or email.

## API Endpoints

### `create_task_with_reminder(title: str, description?: str, due_date: datetime, remind_at?: datetime)` → `POST /api/tasks/with-reminder`
Creates a new task with a due date and schedules a reminder using Dapr Jobs API.

**Parameters:**
- `title` (str, required): The title of the task
- `description` (str, optional): Additional details about the task
- `due_date` (datetime, required): When the task is due
- `remind_at` (datetime, optional): When to send reminder (default: 1 hour before due_date)

**Response:**
- Returns the created task object with due_date, remind_at, and scheduled job ID

**Behavior:**
1. Creates task record with due_date and remind_at
2. Schedules Dapr Job with remind_at timestamp
3. Stores Dapr job_id in task record for future cancellation/updates

### `update_task_reminder(id: int, due_date?: datetime, remind_at?: datetime)` → `PUT /api/tasks/{id}/reminder`
Updates the due date and/or reminder time for an existing task.

**Parameters:**
- `id` (int): The unique identifier of the task
- `due_date` (datetime, optional): New due date
- `remind_at` (datetime, optional): New reminder time

**Response:**
- Returns the updated task object with new reminder schedule

**Behavior:**
1. Cancels existing Dapr Job (if any)
2. Updates task record with new due_date/remind_at
3. Schedules new Dapr Job with updated remind_at time

### `cancel_task_reminder(id: int)` → `DELETE /api/tasks/{id}/reminder`
Cancels the scheduled reminder for a task without deleting the task.

**Parameters:**
- `id` (int): The unique identifier of the task

**Response:**
- Returns 204 No Content on successful cancellation or 404 if not found

**Behavior:**
1. Cancels Dapr Job using stored job_id
2. Clears remind_at and job_id fields in task record
3. Keeps due_date intact

### `snooze_reminder(id: int, snooze_duration: int)` → `POST /api/tasks/{id}/reminder/snooze`
Snoozes a reminder by rescheduling it for a later time.

**Parameters:**
- `id` (int): The unique identifier of the task
- `snooze_duration` (int): Minutes to snooze (e.g., 10, 30, 60)

**Response:**
- Returns the task object with updated remind_at time

**Behavior:**
1. Cancels current Dapr Job
2. Calculates new remind_at = current_time + snooze_duration
3. Schedules new Dapr Job with updated time

### `list_upcoming_reminders(hours?: int)` → `GET /api/tasks/reminders/upcoming`
Retrieves tasks with reminders scheduled within the specified time window.

**Parameters:**
- `hours` (int, optional): Look ahead window in hours (default: 24)

**Response:**
- Returns array of tasks with reminders due within the time window

### `get_task_reminder_status(id: int)` → `GET /api/tasks/{id}/reminder/status`
Checks the current reminder status and Dapr Job state for a task.

**Parameters:**
- `id` (int): The unique identifier of the task

**Response:**
- Returns reminder status including job_id, remind_at, and Dapr Job state

## Data Model

### Task Object (Extended)
```typescript
{
  id: number,                    // Unique identifier
  title: string,                 // Task title
  description?: string,          // Optional description
  status: 'todo' | 'in-progress' | 'completed',
  due_date?: Date,               // When task is due
  remind_at?: Date,              // When to send reminder
  reminder_job_id?: string,      // Dapr Job ID for cancellation
  reminder_sent: boolean,        // Whether reminder was sent
  reminder_sent_at?: Date,       // When reminder was actually sent
  createdAt: Date,               // Creation timestamp
  updatedAt: Date                // Last update timestamp
}
```

## Database Schema Changes

### Tasks Table - New Columns
```sql
ALTER TABLE tasks
ADD COLUMN due_date TIMESTAMP,
ADD COLUMN remind_at TIMESTAMP,
ADD COLUMN reminder_job_id VARCHAR(255),
ADD COLUMN reminder_sent BOOLEAN DEFAULT FALSE,
ADD COLUMN reminder_sent_at TIMESTAMP;

CREATE INDEX idx_tasks_remind_at ON tasks(remind_at) WHERE remind_at IS NOT NULL;
```

## Dapr Jobs API Integration

### Scheduling a Reminder Job
```typescript
// POST http://localhost:3500/v1.0-alpha1/jobs/{job_name}
{
  "schedule": "@once",           // One-time execution
  "dueTime": "2026-02-10T14:30:00Z", // ISO 8601 timestamp
  "data": {
    "task_id": 123,
    "remind_at": "2026-02-10T14:30:00Z",
    "notification_type": "push"
  },
  "ttl": "24h"                   // Job expires if not executed within 24h
}
```

### Canceling a Scheduled Job
```typescript
// DELETE http://localhost:3500/v1.0-alpha1/jobs/{job_name}
```

### Job Callback Endpoint
```typescript
// POST /api/dapr/jobs/reminder-callback
// Dapr calls this endpoint when job executes
{
  "task_id": 123,
  "remind_at": "2026-02-10T14:30:00Z",
  "notification_type": "push"
}
```

**Callback Handler Behavior:**
1. Receives job execution callback from Dapr
2. Validates task still exists and reminder not already sent
3. Publishes "reminder.due" event to event bus
4. Updates task record: reminder_sent = true, reminder_sent_at = now()

## Event-Driven Architecture

### Event: reminder.due
Published when a scheduled reminder time is reached.

**Event Payload:**
```typescript
{
  event_type: 'reminder.due',
  task_id: number,
  task_title: string,
  task_description?: string,
  due_date: Date,
  remind_at: Date,
  user_id: number,               // Task owner for notification routing
  notification_channels: ['push', 'email'], // Preferred channels
  triggered_at: Date
}
```

### Notification Service
A background service that:
1. Subscribes to "reminder.due" events
2. Retrieves user notification preferences
3. Formats notification message
4. Sends notifications via Dapr Output Bindings or external APIs

**Notification Channels:**
- **Push Notifications**: Via Dapr binding to Firebase Cloud Messaging (FCM) or Apple Push Notification Service (APNS)
- **Email**: Via Dapr binding to SendGrid, AWS SES, or SMTP
- **SMS** (optional): Via Dapr binding to Twilio

### Dapr Bindings Configuration
```yaml
# components/notification-email.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: email-binding
spec:
  type: bindings.smtp
  version: v1
  metadata:
  - name: host
    value: "smtp.sendgrid.net"
  - name: port
    value: "587"
  - name: user
    value: "apikey"
  - name: password
    secretKeyRef:
      name: sendgrid-api-key
```

## Implementation Flow

### Creating Task with Reminder
```
1. User creates task with due_date and remind_at
   ↓
2. API validates remind_at < due_date
   ↓
3. Task record saved to database
   ↓
4. Dapr Job scheduled via Jobs API
   ↓
5. Job ID stored in task.reminder_job_id
   ↓
6. Response returned to user
```

### Reminder Execution Flow
```
1. Dapr Jobs API triggers at remind_at time
   ↓
2. Dapr calls /api/dapr/jobs/reminder-callback
   ↓
3. Callback handler validates task state
   ↓
4. Publishes "reminder.due" event
   ↓
5. Updates task: reminder_sent = true
   ↓
6. Notification Service consumes event
   ↓
7. Sends push/email via Dapr bindings
   ↓
8. Logs notification delivery status
```

## Implementation Details

- **No Polling**: Uses Dapr Jobs API for precise, event-driven scheduling
- **Idempotency**: Callback handler checks reminder_sent flag to prevent duplicate notifications
- **Reliability**: Dapr Jobs API provides at-least-once delivery guarantees
- **Scalability**: Dapr handles job persistence and distribution across instances
- **Timezone Handling**: All timestamps stored in UTC, converted to user timezone for display
- **Retry Logic**: Failed notifications are retried with exponential backoff
- **Dead Letter Queue**: Permanently failed notifications moved to DLQ for manual review

## Usage Examples

### Creating a Task with Reminder
```javascript
// POST /api/tasks/with-reminder
{
  "title": "Submit quarterly report",
  "description": "Q1 2026 financial report",
  "due_date": "2026-03-31T17:00:00Z",
  "remind_at": "2026-03-31T09:00:00Z"  // 8 hours before due
}

// Response
{
  "id": 42,
  "title": "Submit quarterly report",
  "due_date": "2026-03-31T17:00:00Z",
  "remind_at": "2026-03-31T09:00:00Z",
  "reminder_job_id": "task-42-reminder-1234567890",
  "reminder_sent": false
}
```

### Updating Reminder Time
```javascript
// PUT /api/tasks/42/reminder
{
  "remind_at": "2026-03-31T08:00:00Z"  // Move reminder 1 hour earlier
}

// Response includes new job_id
{
  "id": 42,
  "remind_at": "2026-03-31T08:00:00Z",
  "reminder_job_id": "task-42-reminder-9876543210"
}
```

### Snoozing a Reminder
```javascript
// POST /api/tasks/42/reminder/snooze
{
  "snooze_duration": 30  // Snooze for 30 minutes
}

// Response
{
  "id": 42,
  "remind_at": "2026-03-31T09:30:00Z",  // Updated time
  "reminder_job_id": "task-42-reminder-5555555555"
}
```

### Notification Event Example
```javascript
// Event published to message bus
{
  "event_type": "reminder.due",
  "task_id": 42,
  "task_title": "Submit quarterly report",
  "task_description": "Q1 2026 financial report",
  "due_date": "2026-03-31T17:00:00Z",
  "remind_at": "2026-03-31T09:00:00Z",
  "user_id": 123,
  "notification_channels": ["push", "email"],
  "triggered_at": "2026-03-31T09:00:01Z"
}
```

### Notification Service Processing
```javascript
// Notification Service receives event and sends via Dapr binding
// POST http://localhost:3500/v1.0/bindings/email-binding
{
  "operation": "create",
  "data": {
    "to": "user@example.com",
    "subject": "Reminder: Submit quarterly report",
    "body": "Your task 'Submit quarterly report' is due in 8 hours (at 5:00 PM UTC)."
  }
}
```

## Error Handling

- **400 Bad Request**: Invalid remind_at (after due_date or in the past)
- **404 Not Found**: Task ID does not exist
- **409 Conflict**: Reminder already sent for this task
- **500 Internal Server Error**: Dapr Jobs API unavailable or job scheduling failed
- **503 Service Unavailable**: Notification service temporarily down (event will be retried)

## Edge Cases

- **Past Reminders**: If remind_at is in the past, reject with 400 error
- **Task Completion Before Reminder**: Cancel reminder job when task is marked complete
- **Task Deletion**: Automatically cancel associated Dapr Job
- **Dapr Downtime**: Jobs are persisted and will execute when Dapr recovers
- **Duplicate Reminders**: Idempotency check prevents sending multiple notifications

## Testing Considerations

- **Unit Tests**: Dapr Jobs API client wrapper, reminder calculation logic
- **Integration Tests**: End-to-end flow from task creation to notification delivery
- **Mock Dapr**: Use Dapr test harness or mock HTTP endpoints for CI/CD
- **Time-based Tests**: Use time mocking libraries to test scheduling logic
- **Notification Tests**: Mock Dapr bindings to verify notification payloads
- **Failure Scenarios**: Test Dapr unavailability, notification delivery failures, retry logic
- **Load Tests**: Verify system handles high volume of concurrent reminders

## Monitoring & Observability

- **Metrics**: Track reminder scheduling success rate, notification delivery rate, average latency
- **Logs**: Log all Dapr Job operations, event publications, notification attempts
- **Alerts**: Alert on high failure rates, Dapr API errors, notification delivery issues
- **Dashboards**: Visualize upcoming reminders, sent notifications, failed deliveries
