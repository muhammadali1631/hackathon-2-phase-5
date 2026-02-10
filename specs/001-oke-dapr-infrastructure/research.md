# Research & Decisions: Oracle OKE Cloud-Native Infrastructure

**Feature**: 001-oke-dapr-infrastructure
**Date**: 2026-02-09
**Status**: Complete

## Overview

This document captures research findings and architectural decisions for deploying the Todo AI Chatbot to Oracle Cloud Infrastructure with event-driven architecture using Dapr and Kafka.

---

## Decision 1: Kafka Backend - Redpanda Cloud vs Strimzi

### Options Considered

**Option A: Redpanda Cloud Serverless (Free Tier)**
- Managed Kafka-compatible service with serverless free tier
- Zero operational overhead (no Zookeeper, no cluster management)
- Kafka API compatible (works with Dapr kafka-pubsub component)
- Free tier: 10GB storage, 10MB/s throughput
- Setup: Sign up → create cluster → get bootstrap URL + credentials

**Option B: Strimzi Kafka Operator (Self-Hosted in OKE)**
- Open-source Kafka operator for Kubernetes
- Full control over Kafka cluster configuration
- Requires Zookeeper deployment (additional resource overhead)
- Resource requirements: ~1-2 OCPU, 2-4GB RAM minimum
- Setup: Install operator → create Kafka CR → wait for cluster ready

### Decision: Redpanda Cloud Serverless

**Rationale**:
- Zero management overhead - no need to manage Kafka brokers, Zookeeper, or storage
- Free tier sufficient for hackathon demo (10GB storage, 10MB/s throughput exceeds requirements)
- Faster setup - operational in minutes vs hours for Strimzi
- Preserves OKE resources for application services (4 OCPU / 24GB constraint)
- Kafka-compatible - works seamlessly with Dapr kafka-pubsub component
- Production-grade reliability without operational burden

**Alternatives Rejected**:
- Strimzi self-hosted rejected due to resource overhead (would consume 25-50% of free tier capacity), operational complexity, and longer setup time
- Confluent Cloud rejected due to no free tier and higher complexity
- Redis Pub/Sub rejected to demonstrate Kafka-specific event streaming capabilities

**Implementation Notes**:
- Dapr component: `pubsub.kafka` with Redpanda bootstrap servers
- Authentication: SASL/PLAIN with username/password from Redpanda dashboard
- Topics: `task-events`, `reminders`, `task-updates` (auto-created or pre-created)

---

## Decision 2: Reminder Scheduling - Dapr Jobs API vs Cron Bindings

### Options Considered

**Option A: Dapr Jobs API (Scheduler Building Block)**
- Exact-time job scheduling with callback mechanism
- POST to `/v1.0-alpha1/jobs/{jobName}` with schedule time and callback URL
- Dapr runtime handles scheduling and invokes callback at exact time
- No polling required - push-based notification
- Supports one-time and recurring schedules

**Option B: Dapr Cron Bindings**
- Periodic polling using cron expressions
- Requires application to query database for due reminders on each trigger
- Pull-based pattern - application checks for work
- Less precise timing (depends on cron interval)

### Decision: Dapr Jobs API

**Rationale**:
- Exact timing - reminders fire at precise due_date timestamp (no polling interval delay)
- Push-based - Dapr invokes callback endpoint when job is due (more efficient)
- Better demo experience - judges can see immediate reminder delivery
- Cleaner architecture - no polling logic in application code
- Scalable - Dapr handles job persistence and distribution across replicas

**Alternatives Rejected**:
- Cron Bindings rejected due to polling overhead, less precise timing, and additional application logic required
- External scheduler (e.g., Kubernetes CronJobs) rejected due to lack of dynamic scheduling capability

**Implementation Notes**:
- When task with due_date created: POST to Dapr Jobs API with remind_at timestamp
- Callback endpoint: `/api/reminders/callback` in backend service
- Callback publishes `reminder.due` event to Kafka via Dapr Pub/Sub
- Notification service consumes event and sends notification

---

## Decision 3: Secrets Management - Kubernetes Secrets vs Dapr Secretstores

### Options Considered

**Option A: Dapr Secretstores (secretstores.kubernetes)**
- Unified secrets API across all services via Dapr HTTP/gRPC
- Portable abstraction - can swap Kubernetes Secrets for Azure Key Vault, AWS Secrets Manager via YAML change
- Access via: `GET /v1.0/secrets/{secretstore-name}/{secret-key}`
- Consistent with Dapr building blocks philosophy

**Option B: Kubernetes Secrets Only (Direct Mounting)**
- Native Kubernetes approach - mount secrets as environment variables or files
- No Dapr dependency for secrets access
- Standard Kubernetes pattern

### Decision: Dapr Secretstores (secretstores.kubernetes)

**Rationale**:
- Portable abstraction - demonstrates Dapr's zero vendor lock-in principle
- Unified API - all services access secrets via same Dapr HTTP endpoint
- Future-proof - can migrate to cloud-native secret stores (Azure Key Vault, OCI Vault) without code changes
- Consistent with constitution requirement (Principle XVIII)
- Better demo narrative - showcases Dapr abstraction benefits

**Alternatives Rejected**:
- Direct Kubernetes Secrets mounting rejected to maintain Dapr abstraction layer and portability
- Hardcoded secrets rejected due to security violations

**Implementation Notes**:
- Dapr component: `secretstores.kubernetes` pointing to Kubernetes Secrets
- Secrets: `COHERE_API_KEY`, `JWT_SECRET`, `DATABASE_URL`, `KAFKA_USERNAME`, `KAFKA_PASSWORD`
- Access pattern: `GET http://localhost:3500/v1.0/secrets/kubernetes-secrets/COHERE_API_KEY`
- Kubernetes Secrets created via kubectl or Helm chart

---

## Decision 4: Helm Chart Strategy - Patch Existing vs Create New

### Options Considered

**Option A: Patch Existing Phase IV Helm Chart**
- Add Dapr sidecar annotations to existing deployments
- Add new microservice deployments (notification, recurring, audit, websocket)
- Add Dapr component ConfigMaps
- Update values.yaml with Dapr configuration

**Option B: Create New Helm Chart for Phase V**
- Fresh chart with Dapr-first design
- Separate from Phase IV chart
- Cleaner separation of concerns

### Decision: Patch Existing Phase IV Helm Chart

**Rationale**:
- Maintains deployment continuity - single Helm release for entire application
- Simpler upgrade path - `helm upgrade` applies changes incrementally
- Avoids duplication - reuses existing frontend/backend deployment templates
- Easier rollback - can revert to Phase IV state if needed
- Aligns with constitution requirement (Principle XXI - same Helm chart for all environments)

**Alternatives Rejected**:
- New chart rejected due to duplication, complexity of managing multiple releases, and loss of deployment history

**Implementation Notes**:
- Add to existing deployments: `dapr.io/enabled: "true"`, `dapr.io/app-id`, `dapr.io/app-port`
- New templates: `notification-deployment.yaml`, `recurring-deployment.yaml`, `audit-deployment.yaml`, `websocket-deployment.yaml`
- New ConfigMap: `dapr-components` containing all Dapr component YAMLs
- New values: `dapr.enabled`, `dapr.components`, `microservices.notification.image`, etc.

---

## Decision 5: CI/CD - GitHub Actions Runner and Container Registry

### Options Considered

**Runner Options**:
- **ubuntu-latest**: GitHub-hosted runner, free for public repos, 2-core CPU, 7GB RAM
- **self-hosted**: Custom runner in OKE cluster, full control, consumes cluster resources

**Registry Options**:
- **ghcr.io (GitHub Container Registry)**: Integrated with GitHub Actions, free private images, automatic authentication
- **Docker Hub**: Popular registry, free tier with rate limits, requires separate authentication

### Decision: ubuntu-latest + ghcr.io

**Rationale**:
- **ubuntu-latest**: Free, sufficient resources for building images, no cluster resource consumption, maintained by GitHub
- **ghcr.io**: Seamless GitHub Actions integration, automatic authentication via GITHUB_TOKEN, free private images, no rate limits for authenticated pulls

**Alternatives Rejected**:
- Self-hosted runner rejected due to OKE resource constraints and operational overhead
- Docker Hub rejected due to rate limits (100 pulls/6hrs unauthenticated) and separate authentication setup

**Implementation Notes**:
- Workflow runs on: `runs-on: ubuntu-latest`
- Login to ghcr.io: `docker login ghcr.io -u ${{ github.actor }} -p ${{ secrets.GITHUB_TOKEN }}`
- Image naming: `ghcr.io/${{ github.repository }}/frontend:${{ github.sha }}`
- Pull images in OKE: Create imagePullSecret from GITHUB_TOKEN

---

## Decision 6: Oracle OKE Cluster Setup

### Cluster Configuration

**Cluster Type**: Oracle Kubernetes Engine (OKE) - Always-Free Tier
**Resources**: 4 OCPU, 24GB RAM (distributed across 2 nodes: 2 OCPU / 12GB each)
**Region**: Any region with free tier availability (e.g., us-ashburn-1, us-phoenix-1)
**Kubernetes Version**: 1.28+ (latest supported by OKE)
**Node Shape**: VM.Standard.E2.1.Micro (free tier eligible)

### Setup Method

**Chosen Approach**: OCI CLI + Console Hybrid
- Console: Create cluster (easier for first-time setup, visual confirmation)
- OCI CLI: Configure kubectl access, manage resources programmatically

**Setup Steps**:
1. **Console**: Create OKE cluster with "Quick Create" workflow
   - Cluster name: `todo-app-oke-cluster`
   - Kubernetes version: Latest
   - Node pool: 2 nodes, VM.Standard.E2.1.Micro shape
   - Networking: Use default VCN and subnets (auto-created)
2. **OCI CLI**: Generate kubeconfig
   ```bash
   oci ce cluster create-kubeconfig \
     --cluster-id <cluster-ocid> \
     --file ~/.kube/config \
     --region us-ashburn-1 \
     --token-version 2.0.0
   ```
3. **Verify**: `kubectl get nodes` → 2 nodes ready
4. **Install Dapr**: `dapr init -k` → Dapr control plane deployed

### Resource Allocation Strategy

Total: 4 OCPU, 24GB RAM across 2 nodes

**Per-Service Allocation**:
- Frontend: 200m CPU, 256Mi RAM (1 replica)
- Backend/Chat API: 500m CPU, 512Mi RAM (1 replica)
- Notification Service: 100m CPU, 128Mi RAM (1 replica)
- Recurring Task Service: 100m CPU, 128Mi RAM (1 replica)
- Audit Service: 100m CPU, 128Mi RAM (1 replica)
- WebSocket Service: 100m CPU, 128Mi RAM (1 replica)
- Dapr Control Plane: ~300m CPU, 512Mi RAM (operator, sidecar-injector, sentry)
- Dapr Sidecars: ~100m CPU, 64Mi RAM per sidecar (6 sidecars = 600m CPU, 384Mi RAM)
- System Overhead: ~1000m CPU, 2GB RAM (kubelet, kube-proxy, CNI, etc.)

**Total Estimated**: ~3100m CPU (~3.1 OCPU), ~4.5GB RAM
**Buffer**: ~900m CPU, ~19.5GB RAM for bursting and additional services

---

## Decision 7: Event Schema Design

### Event Structure

**Standard Event Envelope** (CloudEvents-inspired):
```json
{
  "event_id": "uuid-v4",
  "event_type": "task.created | task.updated | task.completed | task.deleted | reminder.due",
  "event_version": "1.0",
  "timestamp": "2026-02-09T12:34:56.789Z",
  "source": "chat-api",
  "user_id": "user-uuid",
  "task_id": "task-uuid",
  "data": {
    // Event-specific payload
  },
  "metadata": {
    "correlation_id": "request-trace-id",
    "causation_id": "parent-event-id"
  }
}
```

### Event Types

**task.created**:
```json
{
  "event_type": "task.created",
  "data": {
    "task_id": "uuid",
    "title": "string",
    "description": "string",
    "status": "pending",
    "priority": "medium",
    "tags": ["tag1", "tag2"],
    "due_date": "2026-02-10T15:00:00Z",
    "remind_at": "2026-02-10T14:00:00Z",
    "recurrence_json": null,
    "created_at": "2026-02-09T12:34:56Z"
  }
}
```

**task.updated**:
```json
{
  "event_type": "task.updated",
  "data": {
    "task_id": "uuid",
    "changes": {
      "title": "new title",
      "status": "in_progress"
    },
    "previous_values": {
      "title": "old title",
      "status": "pending"
    }
  }
}
```

**task.completed**:
```json
{
  "event_type": "task.completed",
  "data": {
    "task_id": "uuid",
    "completed_at": "2026-02-09T12:34:56Z",
    "recurrence_json": {
      "frequency": "daily",
      "interval": 1
    }
  }
}
```

**reminder.due**:
```json
{
  "event_type": "reminder.due",
  "data": {
    "task_id": "uuid",
    "task_title": "string",
    "due_date": "2026-02-10T15:00:00Z",
    "user_id": "uuid"
  }
}
```

### Idempotency Strategy

- **event_id**: UUID v4 generated by producer, used for deduplication
- **Consumer Pattern**: Store processed event_ids in database/cache with TTL
- **Retry Logic**: Dapr Pub/Sub handles retries with exponential backoff
- **Dead Letter Queue**: Failed events after max retries → DLQ topic for manual review

---

## Decision 8: Microservices Resource Allocation

### Service Specifications

**Notification Service**:
- **Purpose**: Consume `reminder.due` events, send notifications
- **Resources**: 100m CPU, 128Mi RAM
- **Replicas**: 1 (sufficient for demo, can scale horizontally)
- **Dependencies**: Dapr Pub/Sub (consumer), Dapr Bindings (notification delivery)

**Recurring Task Service**:
- **Purpose**: Consume `task.completed` events, create next occurrence for recurring tasks
- **Resources**: 100m CPU, 128Mi RAM
- **Replicas**: 1
- **Dependencies**: Dapr Pub/Sub (consumer), Database (task creation)

**Audit Service**:
- **Purpose**: Consume all `task.*` events, log to audit database/storage
- **Resources**: 100m CPU, 128Mi RAM
- **Replicas**: 1
- **Dependencies**: Dapr Pub/Sub (consumer), Dapr State Store (audit log persistence)

**WebSocket Service**:
- **Purpose**: Consume `task.updates` events, broadcast to connected WebSocket clients
- **Resources**: 100m CPU, 128Mi RAM
- **Replicas**: 1
- **Dependencies**: Dapr Pub/Sub (consumer), WebSocket connections

### Dapr Sidecar Overhead

- **Per Sidecar**: ~100m CPU, 64Mi RAM
- **Total for 6 Services**: 600m CPU, 384Mi RAM
- **Dapr Control Plane**: ~300m CPU, 512Mi RAM (operator, sidecar-injector, sentry, placement)

### Total Resource Budget

| Component | CPU Request | Memory Request | Replicas | Total CPU | Total Memory |
|-----------|-------------|----------------|----------|-----------|--------------|
| Frontend | 200m | 256Mi | 1 | 200m | 256Mi |
| Backend | 500m | 512Mi | 1 | 500m | 512Mi |
| Notification | 100m | 128Mi | 1 | 100m | 128Mi |
| Recurring | 100m | 128Mi | 1 | 100m | 128Mi |
| Audit | 100m | 128Mi | 1 | 100m | 128Mi |
| WebSocket | 100m | 128Mi | 1 | 100m | 128Mi |
| Dapr Sidecars | 100m | 64Mi | 6 | 600m | 384Mi |
| Dapr Control Plane | 300m | 512Mi | 1 | 300m | 512Mi |
| **Application Total** | | | | **2000m** | **2176Mi** |
| System Overhead | | | | ~1000m | ~2048Mi |
| **Grand Total** | | | | **~3000m** | **~4224Mi** |
| **Available** | | | | 4000m | 24576Mi |
| **Buffer** | | | | 1000m | 20352Mi |

**Conclusion**: Resource allocation fits comfortably within OKE free tier limits with significant buffer for bursting and additional services.

---

## Summary of Decisions

| Decision Point | Chosen Option | Key Rationale |
|----------------|---------------|---------------|
| Kafka Backend | Redpanda Cloud Serverless | Zero management, free tier, preserves OKE resources |
| Reminder Scheduling | Dapr Jobs API | Exact timing, push-based, better demo experience |
| Secrets Management | Dapr Secretstores | Portable abstraction, unified API, future-proof |
| Helm Chart Strategy | Patch Existing Chart | Deployment continuity, simpler upgrade path |
| CI/CD Runner | ubuntu-latest | Free, sufficient resources, no cluster overhead |
| Container Registry | ghcr.io | GitHub integration, free private images, no rate limits |
| OKE Setup Method | Console + OCI CLI Hybrid | Easier first-time setup, programmatic access |
| Event Schema | CloudEvents-inspired | Standard structure, versioning, idempotency support |
| Resource Allocation | Conservative with Buffer | Fits free tier with 25% buffer for bursting |

---

## Next Steps

With all research decisions documented, proceed to:
1. **Phase 1**: Generate data-model.md (event schemas, Dapr component specifications)
2. **Phase 1**: Generate contracts/ (event contracts, microservices API contracts)
3. **Phase 1**: Generate quickstart.md (deployment instructions, demo script)
4. **Phase 1**: Update agent context with new technologies
5. **Re-evaluate Constitution Check** post-design
6. **Phase 2**: Generate tasks.md via `/sp.tasks` command (separate from `/sp.plan`)
