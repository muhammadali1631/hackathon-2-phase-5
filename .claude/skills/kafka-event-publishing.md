# Kafka Event Publishing Skill (via Dapr Pub/Sub)

A comprehensive event-driven architecture using Kafka for task management events, leveraging Dapr Pub/Sub for simplified event publishing and subscription with guaranteed delivery.

## Purpose

Enable event-driven communication across microservices for task operations, reminders, and real-time client synchronization using Kafka as the message broker with Dapr Pub/Sub abstraction.

## Topics Overview

### 1. `task-events`
**Purpose**: Publish all CRUD operations on tasks for audit logging, analytics, and downstream processing.

**Event Types**:
- `task.created` - New task created
- `task.updated` - Task properties modified
- `task.completed` - Task marked as complete
- `task.deleted` - Task removed
- `task.priority.changed` - Priority level updated
- `task.tags.changed` - Tags added/removed

### 2. `reminders`
**Purpose**: Publish reminder trigger events when task due dates approach.

**Event Types**:
- `reminder.due` - Reminder time reached
- `reminder.scheduled` - New reminder scheduled
- `reminder.cancelled` - Reminder cancelled
- `reminder.snoozed` - Reminder postponed

### 3. `task-updates`
**Purpose**: Real-time synchronization for connected clients (WebSocket, SSE, mobile apps).

**Event Types**:
- `task.realtime.created` - Immediate notification of new task
- `task.realtime.updated` - Immediate notification of task change
- `task.realtime.deleted` - Immediate notification of task deletion
- `task.realtime.completed` - Immediate notification of completion

## Event Schema

### Base Event Structure
All events follow this standardized schema:

```typescript
interface BaseEvent {
  event_type: string;           // e.g., "task.created", "reminder.due"
  event_id: string;             // Unique event identifier (UUID)
  task_id: number;              // Task identifier
  user_id: string;              // User who triggered the event
  task_data: object;            // Full or partial task object
  timestamp: string;            // ISO 8601 timestamp (UTC)
  metadata?: {
    source: string;             // Service that published the event
    correlation_id?: string;    // For tracing related events
    version: string;            // Event schema version
  }
}
```

### Event Type Schemas

#### Task Created Event
```typescript
{
  "event_type": "task.created",
  "event_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": 123,
  "user_id": "user-456",
  "task_data": {
    "id": 123,
    "title": "Complete project",
    "description": "Finish the task management system",
    "status": "todo",
    "priority": "high",
    "tags": ["backend", "api"],
    "due_date": "2026-02-28T17:00:00Z",
    "created_at": "2026-02-10T10:00:00Z"
  },
  "timestamp": "2026-02-10T10:00:01Z",
  "metadata": {
    "source": "task-service",
    "version": "1.0"
  }
}
```

#### Task Updated Event
```typescript
{
  "event_type": "task.updated",
  "event_id": "660e8400-e29b-41d4-a716-446655440001",
  "task_id": 123,
  "user_id": "user-456",
  "task_data": {
    "id": 123,
    "status": "in-progress",
    "updated_at": "2026-02-10T11:30:00Z"
  },
  "changes": {
    "status": {
      "old": "todo",
      "new": "in-progress"
    }
  },
  "timestamp": "2026-02-10T11:30:01Z",
  "metadata": {
    "source": "task-service",
    "version": "1.0"
  }
}
```

#### Task Completed Event
```typescript
{
  "event_type": "task.completed",
  "event_id": "770e8400-e29b-41d4-a716-446655440002",
  "task_id": 123,
  "user_id": "user-456",
  "task_data": {
    "id": 123,
    "title": "Complete project",
    "status": "completed",
    "completed_at": "2026-02-10T16:45:00Z"
  },
  "timestamp": "2026-02-10T16:45:01Z",
  "metadata": {
    "source": "task-service",
    "correlation_id": "recurring-task-42",
    "version": "1.0"
  }
}
```

#### Reminder Due Event
```typescript
{
  "event_type": "reminder.due",
  "event_id": "880e8400-e29b-41d4-a716-446655440003",
  "task_id": 123,
  "user_id": "user-456",
  "task_data": {
    "id": 123,
    "title": "Complete project",
    "due_date": "2026-02-10T17:00:00Z",
    "remind_at": "2026-02-10T16:00:00Z"
  },
  "reminder_data": {
    "notification_channels": ["push", "email"],
    "time_until_due": "1h"
  },
  "timestamp": "2026-02-10T16:00:01Z",
  "metadata": {
    "source": "reminder-service",
    "version": "1.0"
  }
}
```

## API Endpoints

### Publishing Events

#### `publish_task_event(event: TaskEvent)` → `POST /api/events/publish`
Publishes a task event to the appropriate Kafka topic via Dapr Pub/Sub.

**Parameters:**
- `event` (TaskEvent): Event object conforming to base schema

**Response:**
- Returns event_id and confirmation of publication

**Internal Implementation:**
```typescript
// POST http://localhost:3500/v1.0/publish/{pubsub-name}/{topic}
// Dapr handles Kafka producer configuration
```

#### `publish_batch_events(events: TaskEvent[])` → `POST /api/events/publish/batch`
Publishes multiple events in a single batch for efficiency.

**Parameters:**
- `events` (TaskEvent[]): Array of event objects

**Response:**
- Returns array of event_ids and batch confirmation

**Behavior:**
- Uses Kafka batch publishing for better throughput
- All events in batch are published atomically
- Failed events are retried individually

### Event Subscription Management

#### `subscribe_to_topic(topic: str, endpoint: str, filters?: object)` → `POST /api/events/subscribe`
Registers a service endpoint to receive events from a specific topic.

**Parameters:**
- `topic` (str): Topic name to subscribe to
- `endpoint` (str): HTTP endpoint to receive events
- `filters` (object, optional): Event type filters

**Response:**
- Returns subscription_id for management

**Dapr Configuration:**
```yaml
# Declarative subscription via subscriptions.yaml
apiVersion: dapr.io/v1alpha1
kind: Subscription
metadata:
  name: task-events-subscription
spec:
  topic: task-events
  route: /api/events/task-events-handler
  pubsubname: kafka-pubsub
```

#### `unsubscribe_from_topic(subscription_id: str)` → `DELETE /api/events/subscribe/{subscription_id}`
Removes a subscription from a topic.

**Parameters:**
- `subscription_id` (str): Subscription identifier

**Response:**
- Returns 204 No Content on success

## Dapr Pub/Sub Configuration

### Kafka Component Configuration

```yaml
# components/kafka-pubsub.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  # Kafka broker configuration
  - name: brokers
    value: "localhost:9092"
  - name: consumerGroup
    value: "task-management-group"
  - name: clientId
    value: "task-service"

  # Authentication (if required)
  - name: authType
    value: "password"
  - name: saslUsername
    secretKeyRef:
      name: kafka-credentials
      key: username
  - name: saslPassword
    secretKeyRef:
      name: kafka-credentials
      key: password

  # Topic configuration
  - name: maxMessageBytes
    value: "1048576"  # 1MB
  - name: version
    value: "2.8.0"

  # Consumer configuration
  - name: consumeRetryInterval
    value: "200ms"
  - name: consumeRetryEnabled
    value: "true"
```

### Topic Subscriptions

```yaml
# subscriptions/task-events-subscription.yaml
apiVersion: dapr.io/v1alpha1
kind: Subscription
metadata:
  name: task-events-subscription
spec:
  pubsubname: kafka-pubsub
  topic: task-events
  route: /api/events/handlers/task-events
  metadata:
    rawPayload: "false"
  scopes:
  - task-service
  - analytics-service
  - audit-service
```

```yaml
# subscriptions/reminders-subscription.yaml
apiVersion: dapr.io/v1alpha1
kind: Subscription
metadata:
  name: reminders-subscription
spec:
  pubsubname: kafka-pubsub
  topic: reminders
  route: /api/events/handlers/reminders
  metadata:
    rawPayload: "false"
  scopes:
  - notification-service
```

```yaml
# subscriptions/task-updates-subscription.yaml
apiVersion: dapr.io/v1alpha1
kind: Subscription
metadata:
  name: task-updates-subscription
spec:
  pubsubname: kafka-pubsub
  topic: task-updates
  route: /api/events/handlers/task-updates
  metadata:
    rawPayload: "false"
  scopes:
  - websocket-service
  - mobile-push-service
```

## Event Publishing Flow

### Task Creation Flow
```
1. User creates task via API
   ↓
2. Task Service saves to database
   ↓
3. Task Service publishes "task.created" event
   POST http://localhost:3500/v1.0/publish/kafka-pubsub/task-events
   ↓
4. Dapr publishes to Kafka topic "task-events"
   ↓
5. Multiple consumers receive event:
   - Analytics Service (for metrics)
   - Audit Service (for logging)
   - Search Indexer (for full-text search)
   ↓
6. Each consumer processes independently
```

### Reminder Trigger Flow
```
1. Dapr Jobs API triggers at remind_at time
   ↓
2. Reminder Service publishes "reminder.due" event
   POST http://localhost:3500/v1.0/publish/kafka-pubsub/reminders
   ↓
3. Dapr publishes to Kafka topic "reminders"
   ↓
4. Notification Service consumes event
   ↓
5. Sends push notification and email
   ↓
6. Publishes "notification.sent" event (optional)
```

### Real-Time Update Flow
```
1. Task updated via API
   ↓
2. Task Service publishes to both topics:
   - "task-events" (for persistence/audit)
   - "task-updates" (for real-time sync)
   ↓
3. WebSocket Service consumes "task-updates"
   ↓
4. Broadcasts to connected clients via WebSocket
   ↓
5. Clients update UI in real-time
```

## Consumer Implementation

### Event Handler Endpoint
```typescript
// POST /api/events/handlers/task-events
// Dapr calls this endpoint when events arrive

app.post('/api/events/handlers/task-events', async (req, res) => {
  const event = req.body;

  try {
    // Validate event schema
    validateEventSchema(event);

    // Process based on event type
    switch (event.event_type) {
      case 'task.created':
        await handleTaskCreated(event);
        break;
      case 'task.updated':
        await handleTaskUpdated(event);
        break;
      case 'task.completed':
        await handleTaskCompleted(event);
        break;
      case 'task.deleted':
        await handleTaskDeleted(event);
        break;
      default:
        console.warn(`Unknown event type: ${event.event_type}`);
    }

    // Return 200 to acknowledge successful processing
    res.status(200).json({ success: true });

  } catch (error) {
    console.error('Event processing failed:', error);

    // Return 500 to trigger Dapr retry
    res.status(500).json({ error: error.message });
  }
});
```

### Idempotency Handling
```typescript
// Store processed event IDs to prevent duplicate processing
const processedEvents = new Set();

async function handleTaskCreated(event: TaskEvent) {
  // Check if already processed
  if (processedEvents.has(event.event_id)) {
    console.log(`Event ${event.event_id} already processed, skipping`);
    return;
  }

  // Process event
  await createTaskInSearchIndex(event.task_data);

  // Mark as processed
  processedEvents.add(event.event_id);

  // Optionally persist to database for durability
  await db.processedEvents.create({
    event_id: event.event_id,
    processed_at: new Date()
  });
}
```

## Reliability & Error Handling

### At-Least-Once Delivery
- Dapr guarantees at-least-once delivery for Kafka
- Consumers must implement idempotency to handle duplicate events
- Use event_id for deduplication

### Retry Configuration
```yaml
# Dapr resiliency configuration
apiVersion: dapr.io/v1alpha1
kind: Resiliency
metadata:
  name: kafka-resiliency
spec:
  policies:
    retries:
      pubsubRetry:
        policy: exponential
        maxInterval: 60s
        maxRetries: 10
    timeouts:
      pubsubTimeout: 30s
  targets:
    components:
      kafka-pubsub:
        outbound:
          retry: pubsubRetry
          timeout: pubsubTimeout
```

### Dead Letter Queue (DLQ)
```yaml
# Configure DLQ for failed events
metadata:
  - name: maxRetries
    value: "3"
  - name: deadLetterTopic
    value: "task-events-dlq"
```

**DLQ Handler:**
```typescript
// Monitor and process failed events
app.post('/api/events/handlers/dlq', async (req, res) => {
  const failedEvent = req.body;

  // Log failure
  await logFailedEvent(failedEvent);

  // Alert operations team
  await sendAlert({
    type: 'event_processing_failure',
    event_id: failedEvent.event_id,
    error: failedEvent.error
  });

  // Optionally retry with manual intervention
  res.status(200).json({ acknowledged: true });
});
```

## Implementation Examples

### Publishing Task Created Event
```typescript
// In Task Service
async function createTask(taskData: CreateTaskDto, userId: string) {
  // 1. Save to database
  const task = await db.tasks.create(taskData);

  // 2. Publish event via Dapr
  const event: TaskEvent = {
    event_type: 'task.created',
    event_id: uuidv4(),
    task_id: task.id,
    user_id: userId,
    task_data: task,
    timestamp: new Date().toISOString(),
    metadata: {
      source: 'task-service',
      version: '1.0'
    }
  };

  await publishEvent('task-events', event);

  // 3. Also publish to real-time topic
  await publishEvent('task-updates', {
    ...event,
    event_type: 'task.realtime.created'
  });

  return task;
}

async function publishEvent(topic: string, event: TaskEvent) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const pubsubName = 'kafka-pubsub';

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/publish/${pubsubName}/${topic}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(event)
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to publish event: ${response.statusText}`);
  }
}
```

### Consuming Events in Analytics Service
```typescript
// Analytics Service - processes task-events for metrics
app.post('/api/events/handlers/task-events', async (req, res) => {
  const event: TaskEvent = req.body;

  try {
    switch (event.event_type) {
      case 'task.created':
        await metrics.increment('tasks.created', {
          user_id: event.user_id,
          priority: event.task_data.priority
        });
        break;

      case 'task.completed':
        const duration = calculateTaskDuration(event.task_data);
        await metrics.histogram('tasks.completion_time', duration, {
          priority: event.task_data.priority
        });
        break;

      case 'task.deleted':
        await metrics.increment('tasks.deleted', {
          user_id: event.user_id
        });
        break;
    }

    res.status(200).json({ success: true });
  } catch (error) {
    console.error('Analytics processing failed:', error);
    res.status(500).json({ error: error.message });
  }
});
```

### Real-Time WebSocket Broadcasting
```typescript
// WebSocket Service - broadcasts task-updates to clients
app.post('/api/events/handlers/task-updates', async (req, res) => {
  const event: TaskEvent = req.body;

  try {
    // Find connected clients for this user
    const userSockets = websocketManager.getSocketsForUser(event.user_id);

    // Broadcast to all connected clients
    userSockets.forEach(socket => {
      socket.emit('task-update', {
        type: event.event_type,
        task: event.task_data,
        timestamp: event.timestamp
      });
    });

    res.status(200).json({
      success: true,
      clients_notified: userSockets.length
    });
  } catch (error) {
    console.error('WebSocket broadcast failed:', error);
    res.status(500).json({ error: error.message });
  }
});
```

## Monitoring & Observability

### Metrics to Track
- **Publishing Metrics**:
  - Events published per topic (counter)
  - Publishing latency (histogram)
  - Publishing failures (counter)

- **Consumption Metrics**:
  - Events consumed per topic (counter)
  - Processing latency (histogram)
  - Processing failures (counter)
  - DLQ message count (gauge)

- **Kafka Metrics**:
  - Consumer lag (gauge)
  - Partition count (gauge)
  - Message throughput (rate)

### Logging
```typescript
// Structured logging for events
logger.info('Event published', {
  event_id: event.event_id,
  event_type: event.event_type,
  topic: 'task-events',
  task_id: event.task_id,
  user_id: event.user_id,
  timestamp: event.timestamp
});

logger.error('Event processing failed', {
  event_id: event.event_id,
  event_type: event.event_type,
  error: error.message,
  stack: error.stack,
  retry_count: retryCount
});
```

### Distributed Tracing
```typescript
// Use correlation_id for tracing related events
const correlationId = req.headers['x-correlation-id'] || uuidv4();

const event: TaskEvent = {
  // ... other fields
  metadata: {
    source: 'task-service',
    correlation_id: correlationId,
    version: '1.0'
  }
};
```

## Testing Considerations

- **Unit Tests**: Event schema validation, event publishing logic
- **Integration Tests**: End-to-end event flow from publisher to consumer
- **Mock Dapr**: Use Dapr test harness or mock HTTP endpoints
- **Kafka Test Containers**: Use Testcontainers for integration tests
- **Idempotency Tests**: Verify duplicate events are handled correctly
- **Failure Scenarios**: Test retry logic, DLQ routing, timeout handling
- **Load Tests**: Verify system handles high event throughput

## Security Considerations

- **Authentication**: Use SASL/SCRAM or mTLS for Kafka authentication
- **Authorization**: Implement topic-level ACLs in Kafka
- **Encryption**: Enable TLS for data in transit
- **Event Validation**: Validate event schemas before processing
- **PII Handling**: Avoid including sensitive data in events; use references
- **Rate Limiting**: Limit event publishing rate per user/service

## Performance Optimization

- **Batch Publishing**: Publish multiple events in a single batch
- **Compression**: Enable Kafka compression (gzip, snappy, lz4)
- **Partitioning**: Use task_id or user_id as partition key for ordering
- **Consumer Groups**: Scale consumers horizontally with consumer groups
- **Async Processing**: Process events asynchronously to avoid blocking
