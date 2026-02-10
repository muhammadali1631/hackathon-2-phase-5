# Data Model: Oracle OKE Cloud-Native Infrastructure

**Feature**: 001-oke-dapr-infrastructure
**Date**: 2026-02-09
**Status**: Complete

## Overview

This document defines the data models for event-driven architecture, Dapr components, and infrastructure entities required for Oracle OKE deployment.

---

## Event Schemas

### Base Event Envelope

All events follow a standardized envelope structure inspired by CloudEvents specification:

```typescript
interface BaseEvent {
  event_id: string;          // UUID v4 - unique event identifier for idempotency
  event_type: EventType;     // Discriminator for event payload type
  event_version: string;     // Schema version (e.g., "1.0")
  timestamp: string;         // ISO 8601 timestamp when event was created
  source: string;            // Service that produced the event (e.g., "chat-api")
  user_id: string;           // UUID of user who triggered the event
  task_id?: string;          // UUID of task (if applicable)
  data: EventData;           // Event-specific payload
  metadata: EventMetadata;   // Additional context
}

type EventType =
  | "task.created"
  | "task.updated"
  | "task.completed"
  | "task.deleted"
  | "reminder.due";

interface EventMetadata {
  correlation_id: string;    // Request trace ID for distributed tracing
  causation_id?: string;     // Parent event ID (for event chains)
}
```

### Event Type: task.created

Published when a new task is created via UI or AI chat.

```typescript
interface TaskCreatedEvent extends BaseEvent {
  event_type: "task.created";
  data: {
    task_id: string;
    title: string;
    description: string;
    status: "pending";
    priority: "low" | "medium" | "high" | "urgent";
    tags: string[];
    due_date: string | null;        // ISO 8601 timestamp
    remind_at: string | null;       // ISO 8601 timestamp
    recurrence_json: RecurrenceRule | null;
    created_at: string;             // ISO 8601 timestamp
  };
}

interface RecurrenceRule {
  frequency: "daily" | "weekly" | "monthly" | "custom";
  interval: number;                 // e.g., 1 for daily, 2 for every 2 days
  end_date?: string;                // Optional end date for recurrence
}
```

**Consumers**: Audit Service, WebSocket Service

**Validation Rules**:
- `task_id` must be valid UUID v4
- `title` must be non-empty string (max 200 chars)
- `status` must be "pending" for created events
- `priority` must be one of enum values
- `tags` must be array of strings (max 10 tags, each max 50 chars)
- `due_date` and `remind_at` must be valid ISO 8601 timestamps if present
- `remind_at` must be before `due_date` if both present

### Event Type: task.updated

Published when a task is modified (title, description, status, priority, tags, due_date, etc.).

```typescript
interface TaskUpdatedEvent extends BaseEvent {
  event_type: "task.updated";
  data: {
    task_id: string;
    changes: Partial<TaskFields>;      // Only changed fields
    previous_values: Partial<TaskFields>; // Previous values for audit
    updated_at: string;                // ISO 8601 timestamp
  };
}

interface TaskFields {
  title: string;
  description: string;
  status: "pending" | "in_progress" | "completed";
  priority: "low" | "medium" | "high" | "urgent";
  tags: string[];
  due_date: string | null;
  remind_at: string | null;
  recurrence_json: RecurrenceRule | null;
}
```

**Consumers**: Audit Service, WebSocket Service

**Validation Rules**:
- `changes` must contain at least one field
- `previous_values` must contain same keys as `changes`
- Field values must follow same validation as task.created

### Event Type: task.completed

Published when a task status changes to "completed".

```typescript
interface TaskCompletedEvent extends BaseEvent {
  event_type: "task.completed";
  data: {
    task_id: string;
    completed_at: string;              // ISO 8601 timestamp
    recurrence_json: RecurrenceRule | null; // If task is recurring
    task_title: string;                // For notification purposes
  };
}
```

**Consumers**: Recurring Task Service (creates next occurrence), Audit Service, WebSocket Service

**Validation Rules**:
- `completed_at` must be valid ISO 8601 timestamp
- If `recurrence_json` present, Recurring Task Service must create next occurrence

### Event Type: task.deleted

Published when a task is permanently deleted.

```typescript
interface TaskDeletedEvent extends BaseEvent {
  event_type: "task.deleted";
  data: {
    task_id: string;
    deleted_at: string;                // ISO 8601 timestamp
    task_snapshot: {                   // Full task data for audit
      title: string;
      description: string;
      status: string;
      priority: string;
      tags: string[];
      due_date: string | null;
      created_at: string;
    };
  };
}
```

**Consumers**: Audit Service, WebSocket Service

**Validation Rules**:
- `task_snapshot` must contain complete task data for audit trail

### Event Type: reminder.due

Published by Dapr Jobs API callback when a scheduled reminder is due.

```typescript
interface ReminderDueEvent extends BaseEvent {
  event_type: "reminder.due";
  source: "dapr-scheduler";
  data: {
    task_id: string;
    task_title: string;
    task_description: string;
    due_date: string;                  // ISO 8601 timestamp
    user_id: string;
    reminder_job_id: string;           // Dapr job ID for tracking
  };
}
```

**Consumers**: Notification Service (sends notification to user)

**Validation Rules**:
- `due_date` must be valid ISO 8601 timestamp
- `reminder_job_id` must match Dapr job ID

---

## Dapr Component Specifications

### Component 1: Kafka Pub/Sub

**Component Name**: `kafka-pubsub`
**Type**: `pubsub.kafka`
**Purpose**: Event streaming backbone for asynchronous communication

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  - name: brokers
    value: "<redpanda-bootstrap-url>:9092"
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
    value: "1048576"  # 1MB max message size
  - name: consumerGroup
    value: "todo-app-consumers"
```

**Topics**:
- `task-events`: All task CRUD operations (task.created, task.updated, task.completed, task.deleted)
- `reminders`: Reminder due notifications (reminder.due)
- `task-updates`: Real-time task updates for WebSocket broadcasting

**Configuration Notes**:
- Redpanda Cloud bootstrap URL from Redpanda dashboard
- SASL/PLAIN authentication with username/password from Kubernetes Secret
- Consumer group ensures each event processed once per service type
- Max message size 1MB (sufficient for task events with descriptions)

### Component 2: PostgreSQL State Store

**Component Name**: `statestore-postgresql`
**Type**: `state.postgresql`
**Purpose**: Conversation history caching, event deduplication tracking

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore-postgresql
spec:
  type: state.postgresql
  version: v1
  metadata:
  - name: connectionString
    secretKeyRef:
      name: database-secrets
      key: connection-string
  - name: tableName
    value: "dapr_state"
  - name: metadataTableName
    value: "dapr_state_metadata"
  - name: timeoutInSeconds
    value: "30"
```

**Use Cases**:
- Conversation history caching (TTL-based)
- Processed event_id tracking for idempotency (TTL 24 hours)
- Temporary state for multi-step operations

**Configuration Notes**:
- Uses existing Neon PostgreSQL database
- Separate tables for Dapr state (not mixed with application tables)
- 30-second timeout for state operations

### Component 3: Kubernetes Secrets Store

**Component Name**: `kubernetes-secrets`
**Type**: `secretstores.kubernetes`
**Purpose**: Secure access to sensitive configuration

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
spec:
  type: secretstores.kubernetes
  version: v1
  metadata: []
```

**Secrets Managed**:
- `COHERE_API_KEY`: Cohere API key for AI chatbot
- `JWT_SECRET`: Secret for JWT token signing/verification
- `DATABASE_URL`: Neon PostgreSQL connection string
- `KAFKA_USERNAME`: Redpanda SASL username
- `KAFKA_PASSWORD`: Redpanda SASL password

**Access Pattern**:
```bash
GET http://localhost:3500/v1.0/secrets/kubernetes-secrets/COHERE_API_KEY
```

**Configuration Notes**:
- No additional metadata required (uses in-cluster Kubernetes API)
- Requires ServiceAccount with permissions to read Secrets
- Secrets must exist in same namespace as application

### Component 4: Scheduler (Jobs API)

**Component Name**: `scheduler-jobs`
**Type**: `scheduler.jobs` (built-in Dapr capability)
**Purpose**: Exact-time reminder scheduling

**Configuration Notes**:
- No separate component YAML required (built-in Dapr capability)
- Access via Dapr HTTP API: `POST http://localhost:3500/v1.0-alpha1/jobs/{jobName}`
- Jobs persisted in Dapr control plane (survives pod restarts)

**Job Specification**:
```json
{
  "schedule": "@every 1s",  // Or specific time: "2026-02-10T14:00:00Z"
  "repeats": 1,             // One-time job for reminders
  "dueTime": "2026-02-10T14:00:00Z",
  "data": {
    "task_id": "uuid",
    "user_id": "uuid"
  },
  "callback": {
    "method": "POST",
    "url": "http://backend-service:8000/api/reminders/callback"
  }
}
```

---

## Infrastructure Entities

### Entity: OKE Cluster

**Name**: `todo-app-oke-cluster`
**Type**: Oracle Kubernetes Engine (OKE) Cluster
**Tier**: Always-Free

**Attributes**:
- `cluster_id`: OCID of OKE cluster
- `region`: Oracle Cloud region (e.g., us-ashburn-1)
- `kubernetes_version`: 1.28+
- `node_count`: 2
- `node_shape`: VM.Standard.E2.1.Micro
- `total_cpu`: 4 OCPU (2 per node)
- `total_memory`: 24GB RAM (12GB per node)
- `vcn_id`: OCID of Virtual Cloud Network
- `subnet_ids`: OCIDs of subnets for nodes

**Lifecycle**:
- Created via OCI Console or CLI
- Accessed via kubeconfig (generated by OCI CLI)
- Managed via kubectl and Helm

### Entity: Deployment

**Type**: Kubernetes Deployment
**Purpose**: Run application services with Dapr sidecars

**Common Attributes**:
- `name`: Service name (e.g., frontend, backend, notification-service)
- `namespace`: Kubernetes namespace (default: default)
- `replicas`: Number of pod replicas
- `image`: Container image (ghcr.io/owner/repo/service:tag)
- `resources`: CPU/memory requests and limits
- `dapr_annotations`: Dapr sidecar configuration
- `env_vars`: Environment variables (non-sensitive)
- `secrets`: References to Kubernetes Secrets

**Dapr Annotations**:
```yaml
annotations:
  dapr.io/enabled: "true"
  dapr.io/app-id: "backend-service"
  dapr.io/app-port: "8000"
  dapr.io/enable-api-logging: "true"
```

### Entity: Service (Kubernetes)

**Type**: Kubernetes Service
**Purpose**: Network endpoint for deployments

**Attributes**:
- `name`: Service name
- `type`: ClusterIP (internal) or LoadBalancer (external)
- `ports`: Port mappings (e.g., 80:8000)
- `selector`: Labels to match pods

### Entity: Ingress

**Type**: Kubernetes Ingress
**Purpose**: External access to frontend service

**Attributes**:
- `name`: ingress-todo-app
- `host`: Domain name or IP address
- `paths`: URL paths mapped to services
- `tls`: TLS certificate configuration (optional)

### Entity: CI/CD Pipeline

**Type**: GitHub Actions Workflow
**File**: `.github/workflows/deploy-oke.yml`

**Stages**:
1. **Test**: Run unit tests, integration tests, linting
2. **Build**: Build Docker images for all services
3. **Push**: Push images to ghcr.io
4. **Deploy**: Helm upgrade on OKE cluster
5. **Verify**: Health checks, smoke tests

**Triggers**:
- Push to `main` branch
- Pull request to `main` (test only, no deploy)
- Manual workflow dispatch

**Secrets Required**:
- `OCI_CLI_USER`: OCI user OCID
- `OCI_CLI_TENANCY`: OCI tenancy OCID
- `OCI_CLI_FINGERPRINT`: API key fingerprint
- `OCI_CLI_KEY_CONTENT`: Private key content
- `OCI_CLI_REGION`: OCI region
- `KUBE_CONFIG`: Base64-encoded kubeconfig
- `GITHUB_TOKEN`: Automatic (for ghcr.io)

---

## State Transitions

### Task Lifecycle with Events

```
[User Action] → [API Call] → [Database Update] → [Event Published] → [Consumers React]

Create Task:
  User: "Add task buy milk"
  → Backend: POST /api/tasks
  → Database: INSERT INTO tasks
  → Event: task.created published to Kafka
  → Audit Service: Logs event
  → WebSocket Service: Broadcasts to connected clients
  → (If due_date set) Dapr Jobs: Schedule reminder

Complete Task:
  User: "Mark task 5 complete"
  → Backend: PATCH /api/tasks/5
  → Database: UPDATE tasks SET status='completed'
  → Event: task.completed published to Kafka
  → Recurring Task Service: Creates next occurrence (if recurring)
  → Audit Service: Logs event
  → WebSocket Service: Broadcasts update

Reminder Due:
  Dapr Jobs: Callback at remind_at time
  → Backend: POST /api/reminders/callback
  → Event: reminder.due published to Kafka
  → Notification Service: Sends notification to user
```

### Deployment Lifecycle

```
[Code Push] → [CI/CD Pipeline] → [Cluster Deployment] → [Health Checks]

Developer Push:
  git push origin main
  → GitHub Actions: Workflow triggered
  → Test Stage: Run tests
  → Build Stage: Build Docker images
  → Push Stage: Push to ghcr.io
  → Deploy Stage: helm upgrade todo-app
  → Verify Stage: kubectl get pods, health checks
  → Success: Deployment complete
  → Failure: Rollback to previous version
```

---

## Validation Rules

### Event Validation

All events must pass validation before publishing:

1. **event_id**: Must be valid UUID v4
2. **event_type**: Must be one of defined EventType values
3. **timestamp**: Must be valid ISO 8601 timestamp
4. **user_id**: Must be valid UUID v4 and exist in users table
5. **task_id**: Must be valid UUID v4 and exist in tasks table (if applicable)
6. **data**: Must conform to event-specific schema

### Dapr Component Validation

All Dapr components must pass validation before deployment:

1. **Component Name**: Must be unique within namespace
2. **Component Type**: Must be supported by Dapr runtime version
3. **Metadata**: All required fields must be present
4. **Secrets**: Referenced secrets must exist in Kubernetes
5. **Version**: Must match Dapr API version (v1alpha1, v1)

### Resource Validation

All Kubernetes resources must pass validation:

1. **CPU Requests**: Must not exceed node capacity
2. **Memory Requests**: Must not exceed node capacity
3. **Image Pull**: Images must be accessible from cluster
4. **Secrets**: Referenced secrets must exist
5. **Health Checks**: Readiness and liveness probes must be defined

---

## Summary

This data model defines:
- **5 Event Types**: task.created, task.updated, task.completed, task.deleted, reminder.due
- **4 Dapr Components**: kafka-pubsub, statestore-postgresql, kubernetes-secrets, scheduler-jobs
- **6 Infrastructure Entities**: OKE Cluster, Deployment, Service, Ingress, CI/CD Pipeline, Secrets
- **Validation Rules**: Ensuring data integrity and system reliability

All schemas follow CloudEvents-inspired structure for consistency and future extensibility.
