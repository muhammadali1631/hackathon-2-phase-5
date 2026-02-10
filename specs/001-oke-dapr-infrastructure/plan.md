# Implementation Plan: Oracle OKE Cloud-Native Infrastructure & Event-Driven Architecture

**Branch**: `001-oke-dapr-infrastructure` | **Date**: 2026-02-09 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-oke-dapr-infrastructure/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Deploy the Todo AI Chatbot application to Oracle Cloud Infrastructure (OKE) with event-driven architecture using Dapr building blocks and Kafka/Redpanda for asynchronous communication. Implement automated CI/CD pipeline via GitHub Actions, secure secrets management via Dapr Secrets, and basic monitoring/logging for production-grade demonstration. The system must operate within Oracle's Always-Free tier (4 OCPU, 24GB RAM) and demonstrate cloud-native design principles including service decoupling, automated deployment, and operational observability.

## Technical Context

**Language/Version**: Python 3.11+ (backend/microservices), TypeScript/Next.js 16+ (frontend), YAML (infrastructure configs), Bash (deployment scripts)
**Primary Dependencies**: Dapr 1.12+ (Pub/Sub, State Store, Scheduler/Jobs, Secrets, Service Invocation), Kafka/Redpanda (event backbone), Kubernetes 1.28+ (OKE), Helm 3.x (deployment), GitHub Actions (CI/CD), kubectl-ai/kagent (AI DevOps tools)
**Storage**: Neon PostgreSQL (existing application database), Dapr State Store with PostgreSQL backend (conversation caching), Kafka topics (event streaming: task-events, reminders, task-updates), Kubernetes Secrets (sensitive configuration)
**Testing**: kubectl health checks (pod readiness/liveness), Dapr component validation, event flow end-to-end testing (publish → Kafka → consume), CI/CD pipeline smoke tests, deployment rollback verification
**Target Platform**: Oracle Cloud Infrastructure (OKE) - Always-Free tier Kubernetes cluster (4 OCPU, 24GB RAM, single region)
**Project Type**: Web application with event-driven microservices architecture (frontend + backend API + event consumers)
**Performance Goals**: <2s event processing latency (publish to consume), 1000 events/min throughput, 100 concurrent users without degradation, <10min full deployment time, <2min rollback time, <30s service recovery time
**Constraints**: 4 OCPU / 24GB RAM total (OKE free tier), no modifications to existing application features (Phases I-IV), event-driven communication only (no direct service-to-service calls except via Dapr), basic monitoring only (no Prometheus/Grafana full stack), single-region deployment, Oracle OKE only (no multi-cloud)
**Scale/Scope**: 5+ microservices (frontend, backend/chat-api, notification-service, recurring-task-service, audit-service, websocket-service), 3 Kafka topics, 4+ Dapr components (pubsub, statestore, scheduler, secrets), single GitHub Actions workflow, basic monitoring (logs + health checks + Dapr dashboard)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Applicable Principles

✅ **Principle I - Spec-Driven Development with Event-Driven Architecture**
- All Kafka topics, event schemas, Dapr components, and event flows must be specified in specs/001-oke-dapr-infrastructure/ before implementation
- Every event producer and consumer must be traceable to architectural specifications
- Status: COMPLIANT - This plan follows spec-driven approach; research.md will document all event schemas and Dapr components before implementation

✅ **Principle II - Zero Manual Operations with AI-First DevOps**
- Must use Gordon for Docker builds, kubectl-ai for Kubernetes operations, kagent for cluster analysis
- Manual kubectl/helm/docker commands prohibited when AI alternatives exist
- Status: COMPLIANT - Plan includes kubectl-ai and kagent for all operational tasks; Gordon for containerization

✅ **Principle III - Modular Microservices with Loose Coupling**
- Services communicate exclusively through Kafka events via Dapr Pub/Sub
- No direct service-to-service calls except through Dapr Service Invocation
- Status: COMPLIANT - Architecture uses Dapr Pub/Sub for all async communication; Dapr abstractions ensure zero vendor lock-in

✅ **Principle V - Strict Technology Stack Adherence**
- Must use: Dapr (service mesh), Kafka/Redpanda (events), OKE (orchestration), GitHub Actions (CI/CD)
- No external libraries beyond specified stack without approval
- Status: COMPLIANT - Plan uses only specified technologies; Redpanda Cloud chosen for zero-management Kafka compatibility

✅ **Principle VI - Stateless Authentication with JWT**
- All microservices must verify JWT and extract user_id on every protected operation
- JWT secrets managed via Kubernetes Secrets and Dapr Secrets building block
- Status: COMPLIANT - Existing JWT implementation extended to all microservices via Dapr Secrets

✅ **Principle XVII - Event-Driven Architecture and Kafka Integration**
- Kafka topics: task-events, reminders, task-updates
- Event schema: event_type, event_id, task_id, user_id, task_data, timestamp, metadata
- Producers via Dapr Pub/Sub HTTP API (no direct Kafka clients)
- Status: COMPLIANT - Plan implements all required topics and event flows via Dapr abstractions

✅ **Principle XVIII - Dapr Building Blocks Integration**
- Pub/Sub, State Store, Scheduler/Jobs, Secrets, Service Invocation all required
- All Dapr components defined in /infra/dapr-components/
- Status: COMPLIANT - Plan includes all required Dapr building blocks with component YAMLs

✅ **Principle XX - Microservices Architecture Standards**
- Each service independently deployable with health endpoints
- Resource limits defined in Helm charts
- Status: COMPLIANT - Plan includes health endpoints, resource limits, and independent service deployments

⚠️ **Principle XXI - Multi-Environment Deployment Strategy**
- Constitution requires both Minikube (local) and cloud (OKE/AKS/GKE) support
- This plan implements Oracle OKE only (no Minikube local development)
- Status: PARTIAL COMPLIANCE - See Complexity Tracking for justification

✅ **Principle XXII - CI/CD Pipeline Requirements**
- GitHub Actions only (no ArgoCD, Tekton, Jenkins)
- Pipeline: Test → Build & Push → Deploy → Health Checks
- Status: COMPLIANT - Plan uses GitHub Actions with all required pipeline stages

✅ **Principle XXIII - Production-Grade Monitoring and Observability**
- kubectl-ai, kagent, Dapr Dashboard, structured logging required
- Optional: Prometheus + Grafana (marked as out of scope in this plan)
- Status: COMPLIANT - Plan includes required monitoring tools; advanced observability deferred as optional

### Gate Decision

**PASS WITH JUSTIFICATION** - One partial compliance (Principle XXI) requires justification in Complexity Tracking. All other principles fully compliant. Proceed to Phase 0 research.

### Post-Design Re-Evaluation

**Status**: ✅ PASS - All design artifacts completed and validated

**Phase 0 Completion** (research.md):
- ✅ All 8 research tasks completed with documented decisions
- ✅ Redpanda Cloud selected for Kafka backend (zero management, free tier)
- ✅ Dapr Jobs API selected for reminder scheduling (exact timing, push-based)
- ✅ Dapr Secretstores selected for secrets management (portable abstraction)
- ✅ Helm chart upgrade strategy defined (patch existing Phase IV chart)
- ✅ GitHub Actions with ubuntu-latest and ghcr.io selected for CI/CD
- ✅ Oracle OKE setup method documented (Console + OCI CLI hybrid)
- ✅ Event schema design completed (CloudEvents-inspired structure)
- ✅ Resource allocation strategy validated (fits within 4 OCPU / 24GB with buffer)

**Phase 1 Completion** (data-model.md, contracts/, quickstart.md):
- ✅ Event schemas defined for all 5 event types (task.created, task.updated, task.completed, task.deleted, reminder.due)
- ✅ Dapr component specifications completed (kafka-pubsub, statestore-postgresql, kubernetes-secrets, scheduler-jobs)
- ✅ Microservices API contracts defined for all 6 services (backend, notification, recurring, audit, websocket, frontend)
- ✅ Deployment instructions documented with step-by-step guide
- ✅ Demo script created for hackathon judges (10-minute presentation flow)
- ✅ Agent context updated with new technologies (Dapr, Kafka/Redpanda, OKE, Helm, GitHub Actions)

**Constitution Compliance Verification**:
- ✅ Principle I: All event schemas, Dapr components, and infrastructure documented in specs before implementation
- ✅ Principle II: kubectl-ai and kagent integrated for AI-first DevOps operations
- ✅ Principle III: Event-driven architecture with Dapr Pub/Sub ensures loose coupling
- ✅ Principle V: Technology stack strictly adhered to (Dapr, Kafka/Redpanda, OKE, GitHub Actions)
- ✅ Principle XVII: Event-driven architecture fully specified with topics, schemas, producers, consumers
- ✅ Principle XVIII: All required Dapr building blocks specified (Pub/Sub, State Store, Scheduler, Secrets)
- ✅ Principle XX: Microservices architecture with health endpoints and resource limits defined
- ✅ Principle XXII: GitHub Actions CI/CD pipeline specified with all required stages
- ✅ Principle XXIII: Monitoring strategy documented (kubectl-ai, kagent, Dapr Dashboard, structured logging)

**Architectural Decisions Requiring ADR Documentation**:

The following significant architectural decisions were made during planning and should be documented as ADRs:

1. **Event Backbone Selection: Redpanda Cloud vs Strimzi Kafka**
   - Impact: Long-term operational overhead and resource consumption
   - Alternatives: Redpanda Cloud (chosen), Strimzi self-hosted, Confluent Cloud, Redis Pub/Sub
   - Scope: Cross-cutting - affects all event-driven communication

2. **Dapr Building Blocks Adoption for Portability**
   - Impact: Zero vendor lock-in, portable abstractions across clouds
   - Alternatives: Direct Kafka/PostgreSQL clients (rejected), cloud-native services (rejected)
   - Scope: Cross-cutting - affects all infrastructure components

3. **Oracle OKE Only Deployment Strategy**
   - Impact: Single cloud provider focus, no multi-cloud or local development
   - Alternatives: Multi-cloud (rejected), Minikube local (deferred)
   - Scope: Deployment strategy and development workflow

📋 **Architectural decisions detected**: Three significant decisions documented in research.md. Document reasoning and tradeoffs? Run `/sp.adr event-backbone-selection`, `/sp.adr dapr-portability-adoption`, `/sp.adr oke-only-deployment`

**Final Gate Status**: ✅ PASS - Ready for Phase 2 (tasks.md generation via `/sp.tasks` command)

## Project Structure

### Documentation (this feature)

```text
specs/001-oke-dapr-infrastructure/
├── spec.md              # Feature specification (complete)
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output - Dapr components, Kafka setup, OKE configuration
├── data-model.md        # Phase 1 output - Event schemas, Dapr component specs
├── quickstart.md        # Phase 1 output - Deployment instructions, demo script
├── contracts/           # Phase 1 output - Event contracts, API endpoints for microservices
│   ├── events.yaml      # Event schema definitions (task.created, task.updated, etc.)
│   ├── dapr-components.yaml  # Dapr component specifications
│   └── microservices-api.yaml  # Health endpoints, callback endpoints
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
# Web application structure (frontend + backend + microservices + infrastructure)

backend/
├── src/
│   ├── models/          # Existing: Task, User, Conversation models
│   ├── services/        # Existing: AI agent, task service, auth service
│   ├── api/             # Existing: FastAPI routes
│   └── dapr/            # NEW: Dapr integration layer
│       ├── pubsub.py    # Event publishing via Dapr HTTP API
│       ├── state.py     # State management via Dapr State Store
│       ├── secrets.py   # Secrets retrieval via Dapr Secrets API
│       └── jobs.py      # Scheduler/Jobs API integration
└── tests/

frontend/
├── app/                 # Existing: Next.js 16+ App Router pages
├── components/          # Existing: React components
└── tests/

microservices/           # NEW: Event consumer microservices
├── notification-service/
│   ├── main.py          # FastAPI app consuming reminder.due events
│   ├── handlers.py      # Event handlers
│   └── Dockerfile
├── recurring-task-service/
│   ├── main.py          # FastAPI app consuming task.completed events
│   ├── handlers.py      # Recurrence logic
│   └── Dockerfile
├── audit-service/
│   ├── main.py          # FastAPI app consuming all task-events
│   ├── handlers.py      # Audit logging
│   └── Dockerfile
└── websocket-service/
    ├── main.py          # FastAPI app consuming task-updates events
    ├── handlers.py      # WebSocket broadcasting
    └── Dockerfile

infra/                   # NEW: Infrastructure as Code
├── dapr-components/     # Dapr component YAMLs
│   ├── kafka-pubsub.yaml
│   ├── state-postgresql.yaml
│   ├── scheduler-jobs.yaml
│   └── secretstore-kubernetes.yaml
├── helm/
│   └── todo-app/        # Existing Helm chart (Phase IV) - will be upgraded
│       ├── Chart.yaml
│       ├── values.yaml
│       ├── values-oke.yaml  # NEW: OKE-specific values
│       └── templates/
│           ├── frontend-deployment.yaml  # Add Dapr sidecar annotations
│           ├── backend-deployment.yaml   # Add Dapr sidecar annotations
│           ├── notification-deployment.yaml  # NEW
│           ├── recurring-deployment.yaml     # NEW
│           ├── audit-deployment.yaml         # NEW
│           ├── websocket-deployment.yaml     # NEW
│           └── dapr-components.yaml          # NEW
└── oke/                 # NEW: Oracle OKE setup
    ├── cluster-setup.sh
    ├── dapr-init.sh
    └── README.md

.github/
└── workflows/
    └── deploy-oke.yml   # NEW: CI/CD pipeline for OKE deployment
```

**Structure Decision**: Web application structure selected due to existing frontend + backend architecture from Phases I-IV. Added microservices/ directory for new event consumer services, infra/ directory for Dapr components and OKE configuration, and .github/workflows/ for CI/CD pipeline. Existing Helm chart will be upgraded with Dapr sidecar annotations and new microservice deployments rather than creating a new chart.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Principle XXI: Minikube local development omitted | Hackathon timeline constraint and Oracle OKE focus requirement. User explicitly specified "Oracle OKE Only" in requirements. Team needs to demonstrate production cloud deployment to judges, not local development setup. | Implementing both Minikube and OKE would double infrastructure work (separate Dapr component configs, separate Helm values, separate testing) and dilute focus from production-grade cloud demonstration. Minikube support can be added post-hackathon if needed. |

## Phase 0: Research & Decision Documentation

### Research Tasks

The following unknowns from Technical Context require research before design:

1. **Redpanda Cloud vs Strimzi Kafka Setup**
   - Decision needed: Which Kafka backend to use for event streaming
   - Research: Redpanda Cloud serverless free tier capabilities, setup complexity, Kafka compatibility
   - Research: Strimzi operator installation in OKE, resource requirements, management overhead

2. **Dapr Jobs API vs Cron Bindings for Reminders**
   - Decision needed: How to implement exact-time reminder scheduling
   - Research: Dapr Jobs API capabilities, callback mechanisms, reliability
   - Research: Dapr Cron Bindings as alternative, polling vs push patterns

3. **Kubernetes Secrets vs Dapr Secretstores**
   - Decision needed: How to manage sensitive configuration (COHERE_API_KEY, JWT_SECRET, DATABASE_URL)
   - Research: Dapr secretstores.kubernetes component capabilities
   - Research: Direct Kubernetes Secrets mounting vs Dapr abstraction layer

4. **Helm Chart Upgrade Strategy**
   - Decision needed: Patch existing Phase IV chart vs create new chart
   - Research: Best practices for adding Dapr sidecars to existing deployments
   - Research: Helm upgrade compatibility and rollback procedures

5. **GitHub Actions Runner and Registry**
   - Decision needed: ubuntu-latest vs self-hosted runner, ghcr.io vs Docker Hub
   - Research: GitHub Actions free tier limits, OCI CLI actions availability
   - Research: GitHub Container Registry (ghcr.io) authentication and private image support

6. **Oracle OKE Always-Free Tier Setup**
   - Decision needed: Cluster creation method (OCI CLI vs Console), node configuration
   - Research: OKE free tier exact specifications (4 OCPU, 24GB RAM distribution)
   - Research: kubectl access setup (kubeconfig generation), networking requirements

7. **Event Schema Design Patterns**
   - Decision needed: Event payload structure, versioning strategy, idempotency handling
   - Research: CloudEvents specification compatibility
   - Research: Event sourcing best practices for task operations

8. **Microservices Resource Allocation**
   - Decision needed: CPU/memory limits for each service within 4 OCPU / 24GB constraint
   - Research: Dapr sidecar resource overhead
   - Research: Minimal FastAPI service resource requirements
