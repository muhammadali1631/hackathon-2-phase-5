# Dapr Building Blocks Usage Skill

A comprehensive guide to using Dapr building blocks for task management system, including Pub/Sub, State Store, Scheduler/Jobs, Service Invocation, and Secrets Management.

## Purpose

Leverage Dapr's building blocks to simplify microservices development with built-in patterns for event publishing, state management, scheduling, service-to-service communication, and secrets management without vendor lock-in.

## Building Blocks Overview

### 1. Pub/Sub - Event Publishing to Kafka
Publish events to Kafka without using kafka-python library directly.

### 2. State Store - Conversation History & Task Cache
Store and retrieve conversation history and cached task data.

### 3. Scheduler/Jobs - Exact-Time Reminders & Recurring Tasks
Schedule one-time and recurring jobs for reminders and task recurrence.

### 4. Service Invocation - Frontend-Backend Communication
Enable reliable service-to-service calls with automatic retries and mTLS.

### 5. Secrets - Secure Storage
Securely store and retrieve sensitive data like API keys and JWT secrets.

---

## 1. Pub/Sub Building Block

### Purpose
Publish events to Kafka topics without direct Kafka client dependencies, enabling loose coupling and simplified event-driven architecture.

### Configuration

#### Kafka Pub/Sub Component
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
  - name: brokers
    value: "localhost:9092"
  - name: consumerGroup
    value: "task-management-group"
  - name: clientId
    value: "task-service"
  - name: authType
    value: "password"
  - name: saslUsername
    secretKeyRef:
      name: kafka-secrets
      key: username
  - name: saslPassword
    secretKeyRef:
      name: kafka-secrets
      key: password
  - name: maxMessageBytes
    value: "1048576"
```

### API Usage

#### Publishing Events (HTTP API)
```typescript
// Publish to Kafka via Dapr HTTP API
async function publishTaskEvent(topic: string, event: TaskEvent) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const pubsubName = 'kafka-pubsub';

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/publish/${pubsubName}/${topic}`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(event)
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to publish event: ${response.statusText}`);
  }

  return response.json();
}

// Usage
await publishTaskEvent('task-events', {
  event_type: 'task.created',
  event_id: uuidv4(),
  task_id: 123,
  user_id: 'user-456',
  task_data: taskData,
  timestamp: new Date().toISOString()
});
```

#### Publishing Events (SDK)
```typescript
// Using Dapr SDK (Node.js)
import { DaprClient } from '@dapr/dapr';

const daprClient = new DaprClient();

async function publishTaskEvent(topic: string, event: TaskEvent) {
  await daprClient.pubsub.publish('kafka-pubsub', topic, event);
}
```

#### Subscribing to Events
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
```

```typescript
// Event handler endpoint
app.post('/api/events/handlers/task-events', async (req, res) => {
  const event = req.body;

  try {
    await processTaskEvent(event);
    res.status(200).json({ success: true });
  } catch (error) {
    console.error('Event processing failed:', error);
    res.status(500).json({ error: error.message });
  }
});
```

---

## 2. State Store Building Block

### Purpose
Store conversation history and cache task data with automatic persistence, TTL support, and consistency guarantees.

### Configuration

#### Redis State Store Component
```yaml
# components/redis-statestore.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
spec:
  type: state.redis
  version: v1
  metadata:
  - name: redisHost
    value: "localhost:6379"
  - name: redisPassword
    secretKeyRef:
      name: redis-secrets
      key: password
  - name: enableTLS
    value: "true"
  - name: maxRetries
    value: "3"
  - name: maxRetryBackoff
    value: "2s"
```

### API Usage

#### Saving State (HTTP API)
```typescript
// Save conversation history
async function saveConversationHistory(userId: string, messages: Message[]) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const storeName = 'statestore';
  const key = `conversation:${userId}`;

  const state = [{
    key: key,
    value: messages,
    metadata: {
      ttlInSeconds: "3600"  // 1 hour TTL
    }
  }];

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/state/${storeName}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(state)
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to save state: ${response.statusText}`);
  }
}

// Save task cache with TTL
async function cacheTask(taskId: number, taskData: Task) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const storeName = 'statestore';
  const key = `task:${taskId}`;

  const state = [{
    key: key,
    value: taskData,
    metadata: {
      ttlInSeconds: "300"  // 5 minutes cache
    }
  }];

  await fetch(
    `http://localhost:${daprPort}/v1.0/state/${storeName}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(state)
    }
  );
}
```

#### Retrieving State (HTTP API)
```typescript
// Get conversation history
async function getConversationHistory(userId: string): Promise<Message[]> {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const storeName = 'statestore';
  const key = `conversation:${userId}`;

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/state/${storeName}/${key}`
  );

  if (!response.ok) {
    if (response.status === 404) {
      return [];  // No conversation history found
    }
    throw new Error(`Failed to get state: ${response.statusText}`);
  }

  return response.json();
}

// Get cached task
async function getCachedTask(taskId: number): Promise<Task | null> {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const storeName = 'statestore';
  const key = `task:${taskId}`;

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/state/${storeName}/${key}`
  );

  if (response.status === 404) {
    return null;  // Cache miss
  }

  return response.json();
}
```

#### Using SDK
```typescript
// Using Dapr SDK
import { DaprClient } from '@dapr/dapr';

const daprClient = new DaprClient();

// Save state
await daprClient.state.save('statestore', [
  {
    key: `conversation:${userId}`,
    value: messages,
    metadata: { ttlInSeconds: '3600' }
  }
]);

// Get state
const messages = await daprClient.state.get('statestore', `conversation:${userId}`);

// Delete state
await daprClient.state.delete('statestore', `conversation:${userId}`);
```

#### Bulk Operations
```typescript
// Save multiple states in one call
async function saveBulkState(states: StateItem[]) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const storeName = 'statestore';

  await fetch(
    `http://localhost:${daprPort}/v1.0/state/${storeName}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(states)
    }
  );
}

// Usage
await saveBulkState([
  { key: 'task:1', value: task1, metadata: { ttlInSeconds: '300' } },
  { key: 'task:2', value: task2, metadata: { ttlInSeconds: '300' } },
  { key: 'task:3', value: task3, metadata: { ttlInSeconds: '300' } }
]);
```

---

## 3. Scheduler/Jobs Building Block

### Purpose
Schedule exact-time reminders and recurring tasks without polling, using Dapr's distributed scheduler.

### Configuration

No component configuration needed - Jobs API is built into Dapr runtime.

### API Usage

#### Scheduling One-Time Reminder
```typescript
// Schedule exact-time reminder
async function scheduleReminder(taskId: number, remindAt: Date) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const jobName = `reminder-task-${taskId}`;

  const job = {
    schedule: '@once',
    dueTime: remindAt.toISOString(),
    data: {
      task_id: taskId,
      remind_at: remindAt.toISOString(),
      notification_type: 'push'
    },
    ttl: '24h'  // Job expires if not executed within 24h
  };

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0-alpha1/jobs/${jobName}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(job)
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to schedule job: ${response.statusText}`);
  }

  return jobName;
}
```

#### Scheduling Recurring Task
```typescript
// Schedule recurring task (daily)
async function scheduleRecurringTask(taskId: number, frequency: string) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const jobName = `recurring-task-${taskId}`;

  let schedule: string;
  switch (frequency) {
    case 'daily':
      schedule = '0 9 * * *';  // Every day at 9 AM
      break;
    case 'weekly':
      schedule = '0 9 * * 1';  // Every Monday at 9 AM
      break;
    case 'monthly':
      schedule = '0 9 1 * *';  // First day of month at 9 AM
      break;
    default:
      throw new Error(`Invalid frequency: ${frequency}`);
  }

  const job = {
    schedule: schedule,  // Cron expression
    repeats: 0,          // Infinite repeats
    data: {
      task_id: taskId,
      frequency: frequency
    }
  };

  await fetch(
    `http://localhost:${daprPort}/v1.0-alpha1/jobs/${jobName}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(job)
    }
  );

  return jobName;
}
```

#### Job Callback Endpoint
```typescript
// Dapr calls this endpoint when job executes
app.post('/api/dapr/jobs/reminder-callback', async (req, res) => {
  const jobData = req.body;

  try {
    // Validate task still exists
    const task = await db.tasks.findById(jobData.task_id);
    if (!task) {
      return res.status(404).json({ error: 'Task not found' });
    }

    // Publish reminder event
    await publishTaskEvent('reminders', {
      event_type: 'reminder.due',
      event_id: uuidv4(),
      task_id: jobData.task_id,
      user_id: task.user_id,
      task_data: task,
      timestamp: new Date().toISOString()
    });

    // Update task
    await db.tasks.update(jobData.task_id, {
      reminder_sent: true,
      reminder_sent_at: new Date()
    });

    res.status(200).json({ success: true });
  } catch (error) {
    console.error('Job callback failed:', error);
    res.status(500).json({ error: error.message });
  }
});
```

#### Canceling a Job
```typescript
// Cancel scheduled reminder
async function cancelReminder(jobName: string) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0-alpha1/jobs/${jobName}`,
    {
      method: 'DELETE'
    }
  );

  if (!response.ok && response.status !== 404) {
    throw new Error(`Failed to cancel job: ${response.statusText}`);
  }
}
```

#### Getting Job Status
```typescript
// Check job status
async function getJobStatus(jobName: string) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0-alpha1/jobs/${jobName}`
  );

  if (response.status === 404) {
    return null;  // Job not found
  }

  return response.json();
}
```

---

## 4. Service Invocation Building Block

### Purpose
Enable reliable frontend-to-backend communication with automatic retries, circuit breaking, and mTLS encryption.

### Configuration

#### Service Configuration
```yaml
# Frontend service configuration
apiVersion: dapr.io/v1alpha1
kind: Configuration
metadata:
  name: frontend-config
spec:
  tracing:
    samplingRate: "1"
  mtls:
    enabled: true
    workloadCertTTL: "24h"
```

### API Usage

#### Frontend Calling Backend (HTTP API)
```typescript
// Frontend calls backend via Dapr
async function createTask(taskData: CreateTaskDto) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const backendAppId = 'task-service';  // Backend's Dapr app-id

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/invoke/${backendAppId}/method/api/tasks`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'dapr-app-id': backendAppId
      },
      body: JSON.stringify(taskData)
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to create task: ${response.statusText}`);
  }

  return response.json();
}

// Get task by ID
async function getTask(taskId: number) {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const backendAppId = 'task-service';

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/invoke/${backendAppId}/method/api/tasks/${taskId}`
  );

  if (!response.ok) {
    throw new Error(`Failed to get task: ${response.statusText}`);
  }

  return response.json();
}
```

#### Using SDK
```typescript
// Using Dapr SDK
import { DaprClient } from '@dapr/dapr';

const daprClient = new DaprClient();

// Invoke backend service
const task = await daprClient.invoker.invoke(
  'task-service',           // Target app-id
  'api/tasks',              // Method/endpoint
  HttpMethod.POST,          // HTTP method
  taskData                  // Request body
);
```

#### Retry Configuration
```yaml
# Resiliency configuration for service invocation
apiVersion: dapr.io/v1alpha1
kind: Resiliency
metadata:
  name: service-invocation-resiliency
spec:
  policies:
    retries:
      serviceRetry:
        policy: exponential
        maxInterval: 15s
        maxRetries: 5
    circuitBreakers:
      serviceCircuitBreaker:
        maxRequests: 3
        timeout: 30s
        trip: consecutiveFailures >= 5
    timeouts:
      serviceTimeout: 10s
  targets:
    apps:
      task-service:
        retry: serviceRetry
        circuitBreaker: serviceCircuitBreaker
        timeout: serviceTimeout
```

#### mTLS Automatic Encryption
```yaml
# mTLS is automatically enabled between services
# No code changes required - Dapr handles encryption

# Frontend → Dapr sidecar (HTTP)
# Dapr sidecar → Dapr sidecar (mTLS encrypted)
# Dapr sidecar → Backend (HTTP)
```

---

## 5. Secrets Building Block

### Purpose
Securely store and retrieve sensitive data like API keys, JWT secrets, and database credentials without hardcoding.

### Configuration

#### Local Secrets Store (Development)
```yaml
# components/local-secrets.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: local-secrets
spec:
  type: secretstores.local.file
  version: v1
  metadata:
  - name: secretsFile
    value: "./secrets.json"
```

```json
// secrets.json
{
  "COHERE_API_KEY": "your-cohere-api-key",
  "JWT_SECRET": "your-jwt-secret",
  "DATABASE_URL": "postgresql://user:pass@localhost:5432/db",
  "REDIS_PASSWORD": "your-redis-password",
  "KAFKA_USERNAME": "kafka-user",
  "KAFKA_PASSWORD": "kafka-password"
}
```

#### Azure Key Vault (Production)
```yaml
# components/azure-keyvault.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: azure-keyvault
spec:
  type: secretstores.azure.keyvault
  version: v1
  metadata:
  - name: vaultName
    value: "your-keyvault-name"
  - name: azureTenantId
    value: "your-tenant-id"
  - name: azureClientId
    value: "your-client-id"
  - name: azureClientSecret
    value: "your-client-secret"
```

#### AWS Secrets Manager (Production)
```yaml
# components/aws-secrets.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: aws-secrets
spec:
  type: secretstores.aws.secretmanager
  version: v1
  metadata:
  - name: region
    value: "us-east-1"
  - name: accessKey
    value: "your-access-key"
  - name: secretKey
    value: "your-secret-key"
```

### API Usage

#### Retrieving Secrets (HTTP API)
```typescript
// Get Cohere API key
async function getCohereApiKey(): Promise<string> {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const secretStore = 'local-secrets';  // or 'azure-keyvault' in production
  const secretName = 'COHERE_API_KEY';

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/secrets/${secretStore}/${secretName}`
  );

  if (!response.ok) {
    throw new Error(`Failed to get secret: ${response.statusText}`);
  }

  const data = await response.json();
  return data[secretName];
}

// Get JWT secret
async function getJwtSecret(): Promise<string> {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const secretStore = 'local-secrets';
  const secretName = 'JWT_SECRET';

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/secrets/${secretStore}/${secretName}`
  );

  const data = await response.json();
  return data[secretName];
}
```

#### Using SDK
```typescript
// Using Dapr SDK
import { DaprClient } from '@dapr/dapr';

const daprClient = new DaprClient();

// Get secret
const secrets = await daprClient.secret.get('local-secrets', 'COHERE_API_KEY');
const apiKey = secrets['COHERE_API_KEY'];
```

#### Bulk Secret Retrieval
```typescript
// Get all secrets from store
async function getAllSecrets() {
  const daprPort = process.env.DAPR_HTTP_PORT || 3500;
  const secretStore = 'local-secrets';

  const response = await fetch(
    `http://localhost:${daprPort}/v1.0/secrets/${secretStore}/bulk`
  );

  return response.json();
}
```

#### Using Secrets in Components
```yaml
# Reference secrets in other Dapr components
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  - name: saslUsername
    secretKeyRef:
      name: KAFKA_USERNAME
      key: KAFKA_USERNAME
  - name: saslPassword
    secretKeyRef:
      name: KAFKA_PASSWORD
      key: KAFKA_PASSWORD
auth:
  secretStore: local-secrets
```

---

## Complete Integration Example

### Task Service with All Building Blocks

```typescript
import { DaprClient } from '@dapr/dapr';

const daprClient = new DaprClient();

class TaskService {
  // 1. Create task with all building blocks
  async createTask(taskData: CreateTaskDto, userId: string) {
    // Get database credentials from secrets
    const dbUrl = await this.getSecret('DATABASE_URL');

    // Save to database
    const task = await db.tasks.create(taskData);

    // Cache task in state store
    await daprClient.state.save('statestore', [
      {
        key: `task:${task.id}`,
        value: task,
        metadata: { ttlInSeconds: '300' }
      }
    ]);

    // Publish event via Pub/Sub
    await daprClient.pubsub.publish('kafka-pubsub', 'task-events', {
      event_type: 'task.created',
      event_id: uuidv4(),
      task_id: task.id,
      user_id: userId,
      task_data: task,
      timestamp: new Date().toISOString()
    });

    // Schedule reminder if due_date provided
    if (task.due_date && task.remind_at) {
      await this.scheduleReminder(task.id, task.remind_at);
    }

    return task;
  }

  // 2. Get task with caching
  async getTask(taskId: number) {
    // Try cache first
    const cached = await daprClient.state.get('statestore', `task:${taskId}`);
    if (cached) {
      return cached;
    }

    // Cache miss - get from database
    const task = await db.tasks.findById(taskId);

    // Update cache
    if (task) {
      await daprClient.state.save('statestore', [
        {
          key: `task:${taskId}`,
          value: task,
          metadata: { ttlInSeconds: '300' }
        }
      ]);
    }

    return task;
  }

  // 3. Schedule reminder using Jobs API
  async scheduleReminder(taskId: number, remindAt: Date) {
    const daprPort = process.env.DAPR_HTTP_PORT || 3500;
    const jobName = `reminder-task-${taskId}`;

    await fetch(
      `http://localhost:${daprPort}/v1.0-alpha1/jobs/${jobName}`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          schedule: '@once',
          dueTime: remindAt.toISOString(),
          data: { task_id: taskId }
        })
      }
    );
  }

  // 4. Get secret
  async getSecret(secretName: string): Promise<string> {
    const secrets = await daprClient.secret.get('local-secrets', secretName);
    return secrets[secretName];
  }
}
```

### Frontend Service Calling Backend

```typescript
import { DaprClient } from '@dapr/dapr';

const daprClient = new DaprClient();

class FrontendTaskService {
  // Call backend via service invocation
  async createTask(taskData: CreateTaskDto) {
    const task = await daprClient.invoker.invoke(
      'task-service',
      'api/tasks',
      HttpMethod.POST,
      taskData
    );

    return task;
  }

  async getTasks(filters: FilterCriteria) {
    const tasks = await daprClient.invoker.invoke(
      'task-service',
      'api/tasks/filter',
      HttpMethod.POST,
      filters
    );

    return tasks;
  }
}
```

---

## Best Practices

### 1. Pub/Sub
- Use structured event schemas with versioning
- Implement idempotency in event handlers
- Use correlation IDs for distributed tracing
- Configure dead letter queues for failed events

### 2. State Store
- Use TTL for cache entries to prevent stale data
- Use bulk operations for better performance
- Implement cache invalidation on updates
- Use consistent key naming conventions

### 3. Scheduler/Jobs
- Use unique job names to prevent conflicts
- Set appropriate TTL for jobs
- Implement idempotency in job callbacks
- Handle job failures gracefully

### 4. Service Invocation
- Configure retries and circuit breakers
- Use timeouts to prevent hanging requests
- Enable mTLS for production environments
- Use app-id consistently across services

### 5. Secrets
- Never commit secrets to version control
- Use different secret stores for dev/prod
- Rotate secrets regularly
- Limit secret access with RBAC

---

## Monitoring & Observability

### Dapr Metrics
```yaml
# Enable metrics collection
apiVersion: dapr.io/v1alpha1
kind: Configuration
metadata:
  name: dapr-config
spec:
  metric:
    enabled: true
  tracing:
    samplingRate: "1"
    zipkin:
      endpointAddress: "http://zipkin:9411/api/v2/spans"
```

### Key Metrics to Monitor
- **Pub/Sub**: Message publish rate, consumer lag, failed deliveries
- **State Store**: Cache hit rate, read/write latency, storage size
- **Jobs**: Scheduled jobs count, execution success rate, callback latency
- **Service Invocation**: Request rate, latency, error rate, retry count
- **Secrets**: Secret retrieval rate, cache hit rate, access errors

---

## Testing Considerations

### Unit Tests
- Mock Dapr client for unit tests
- Test error handling for Dapr API failures
- Verify retry logic and timeouts

### Integration Tests
- Use Dapr test containers
- Test end-to-end flows with real Dapr sidecars
- Verify mTLS encryption in service invocation

### Load Tests
- Test Pub/Sub throughput under load
- Verify state store performance with high concurrency
- Test job scheduler with many concurrent jobs

---

## Security Considerations

- **mTLS**: Enable for all service-to-service communication
- **RBAC**: Configure access control for components
- **Secrets**: Use production-grade secret stores (Azure Key Vault, AWS Secrets Manager)
- **Network Policies**: Restrict Dapr sidecar communication
- **API Tokens**: Use Dapr API token authentication

---

## Deployment

### Docker Compose (Development)
```yaml
version: '3'
services:
  task-service:
    build: ./task-service
    ports:
      - "3000:3000"
    environment:
      - DAPR_HTTP_PORT=3500

  task-service-dapr:
    image: "daprio/daprd:latest"
    command: [
      "./daprd",
      "-app-id", "task-service",
      "-app-port", "3000",
      "-dapr-http-port", "3500",
      "-components-path", "/components"
    ]
    volumes:
      - "./components:/components"
    network_mode: "service:task-service"
```

### Kubernetes (Production)
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: task-service
spec:
  replicas: 3
  template:
    metadata:
      labels:
        app: task-service
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "task-service"
        dapr.io/app-port: "3000"
        dapr.io/config: "dapr-config"
    spec:
      containers:
      - name: task-service
        image: task-service:latest
        ports:
        - containerPort: 3000
```
