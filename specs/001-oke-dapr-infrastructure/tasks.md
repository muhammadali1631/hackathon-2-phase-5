# Tasks: Oracle OKE Cloud-Native Infrastructure & Event-Driven Architecture

**Input**: Design documents from `/specs/001-oke-dapr-infrastructure/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/src/`, `frontend/src/`, `microservices/`, `infra/`
- Paths follow project structure defined in plan.md

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure for cloud-native deployment

- [x] T001 Create microservices directory structure: microservices/{notification-service,recurring-task-service,audit-service,websocket-service}/
- [x] T002 Create infrastructure directory structure: infra/{dapr-components,helm,oke}/
- [x] T003 [P] Create GitHub Actions workflow directory: .github/workflows/
- [x] T004 [P] Initialize Python project for each microservice with FastAPI dependencies in microservices/*/requirements.txt

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core Dapr integration and event infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Create Dapr Pub/Sub integration module in backend/src/dapr/pubsub.py
- [x] T006 [P] Create Dapr State Store integration module in backend/src/dapr/state.py
- [x] T007 [P] Create Dapr Secrets integration module in backend/src/dapr/secrets.py
- [x] T008 [P] Create Dapr Jobs API integration module in backend/src/dapr/jobs.py
- [x] T009 Create base event schema classes in backend/src/models/events.py
- [x] T010 [P] Create Kafka Pub/Sub Dapr component YAML in infra/dapr-components/kafka-pubsub.yaml
- [x] T011 [P] Create PostgreSQL State Store Dapr component YAML in infra/dapr-components/statestore-postgresql.yaml
- [x] T012 [P] Create Kubernetes Secrets Dapr component YAML in infra/dapr-components/kubernetes-secrets.yaml
- [x] T013 Update backend task service to publish events on CRUD operations in backend/src/services/task_service.py
- [x] T014 Add health check endpoints to backend in backend/src/api/health.py

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Cloud Deployment and Event-Driven Architecture (Priority: P1) 🎯 MVP

**Goal**: Deploy application to Oracle OKE with event-driven architecture using Dapr and Kafka/Redpanda

**Independent Test**: Deploy to OKE, create a task via UI, verify event is published to Kafka and consumed by audit/websocket services

### Backend Event Publishing (US1)

- [x] T015 [P] [US1] Implement task.created event publishing in backend/src/services/task_service.py
- [x] T016 [P] [US1] Implement task.updated event publishing in backend/src/services/task_service.py
- [x] T017 [P] [US1] Implement task.completed event publishing in backend/src/services/task_service.py
- [x] T018 [P] [US1] Implement task.deleted event publishing in backend/src/services/task_service.py
- [x] T019 [US1] Add Dapr Jobs API integration for reminder scheduling in backend/src/api/tasks.py
- [x] T020 [US1] Implement reminder callback endpoint in backend/src/api/reminders.py

### Microservices Implementation (US1)

- [x] T021 [P] [US1] Create notification service main application in microservices/notification-service/main.py
- [x] T022 [P] [US1] Implement reminder.due event handler in microservices/notification-service/handlers.py
- [x] T023 [P] [US1] Create Dockerfile for notification service in microservices/notification-service/Dockerfile
- [x] T024 [P] [US1] Create recurring task service main application in microservices/recurring-task-service/main.py
- [x] T025 [P] [US1] Implement task.completed event handler in microservices/recurring-task-service/handlers.py
- [x] T026 [P] [US1] Create Dockerfile for recurring task service in microservices/recurring-task-service/Dockerfile
- [x] T027 [P] [US1] Create audit service main application in microservices/audit-service/main.py
- [x] T028 [P] [US1] Implement task event handler in microservices/audit-service/handlers.py
- [x] T029 [P] [US1] Create Dockerfile for audit service in microservices/audit-service/Dockerfile
- [x] T030 [P] [US1] Create websocket service main application in microservices/websocket-service/main.py
- [x] T031 [P] [US1] Implement task-updates event handler in microservices/websocket-service/handlers.py
- [x] T032 [P] [US1] Create Dockerfile for websocket service in microservices/websocket-service/Dockerfile

### Helm Chart Updates (US1)

- [x] T033 [US1] Add Dapr sidecar annotations to backend deployment in infra/helm/todo-app/templates/backend-deployment.yaml
- [x] T034 [US1] Add Dapr sidecar annotations to frontend deployment in infra/helm/todo-app/templates/frontend-deployment.yaml
- [x] T035 [P] [US1] Create notification service deployment template in infra/helm/todo-app/templates/notification-deployment.yaml
- [x] T036 [P] [US1] Create recurring task service deployment template in infra/helm/todo-app/templates/recurring-deployment.yaml
- [x] T037 [P] [US1] Create audit service deployment template in infra/helm/todo-app/templates/audit-deployment.yaml
- [x] T038 [P] [US1] Create websocket service deployment template in infra/helm/todo-app/templates/websocket-deployment.yaml
- [x] T039 [P] [US1] Create Dapr components ConfigMap template in infra/helm/todo-app/templates/dapr-components.yaml
- [x] T040 [US1] Update Helm values.yaml with Dapr configuration and microservices settings in infra/helm/todo-app/values.yaml
- [x] T041 [US1] Create OKE-specific values file in infra/helm/todo-app/values-oke.yaml

### Oracle OKE Setup (US1)

- [x] T042 [P] [US1] Create OKE cluster setup script in infra/oke/cluster-setup.sh
- [x] T043 [P] [US1] Create Dapr initialization script in infra/oke/dapr-init.sh
- [x] T044 [P] [US1] Create Kubernetes secrets creation script in infra/oke/create-secrets.sh
- [x] T045 [US1] Create OKE deployment README in infra/oke/README.md

### Redpanda Cloud Setup (US1)

- [x] T046 [US1] Document Redpanda Cloud setup steps in infra/oke/REDPANDA_SETUP.md
- [x] T047 [US1] Update kafka-pubsub.yaml with Redpanda bootstrap URL placeholder in infra/dapr-components/kafka-pubsub.yaml

**Checkpoint**: At this point, User Story 1 should be fully functional - application deployed to OKE with event-driven architecture working end-to-end

---

## Phase 4: User Story 2 - Automated Deployment Pipeline (Priority: P2)

**Goal**: Implement CI/CD pipeline that automatically builds, tests, and deploys to Oracle OKE on code push

**Independent Test**: Push code change to repository, verify pipeline builds images, pushes to ghcr.io, and deploys to OKE

### GitHub Actions Workflow (US2)

- [x] T048 [US2] Create main CI/CD workflow file in .github/workflows/deploy-oke.yml
- [x] T049 [P] [US2] Implement test stage in workflow (linting, unit tests)
- [x] T050 [P] [US2] Implement build stage for backend image in workflow
- [x] T051 [P] [US2] Implement build stage for frontend image in workflow
- [x] T052 [P] [US2] Implement build stage for notification service image in workflow
- [x] T053 [P] [US2] Implement build stage for recurring task service image in workflow
- [x] T054 [P] [US2] Implement build stage for audit service image in workflow
- [x] T055 [P] [US2] Implement build stage for websocket service image in workflow
- [x] T056 [US2] Implement push stage to ghcr.io in workflow
- [x] T057 [US2] Implement deploy stage using Helm upgrade in workflow
- [x] T058 [US2] Implement health check verification stage in workflow
- [x] T059 [US2] Add rollback on failure logic in workflow

### CI/CD Configuration (US2)

- [x] T060 [P] [US2] Create OCI CLI configuration action in .github/actions/setup-oci/action.yml
- [x] T061 [P] [US2] Create kubectl configuration action in .github/actions/setup-kubectl/action.yml
- [x] T062 [US2] Document required GitHub secrets in .github/workflows/README.md

**Checkpoint**: At this point, User Stories 1 AND 2 should both work - manual deployment (US1) and automated deployment (US2)

---

## Phase 5: User Story 3 - Operational Monitoring and Troubleshooting (Priority: P3)

**Goal**: Provide visibility into application health, event flow, and system metrics for troubleshooting

**Independent Test**: Access monitoring dashboards, view logs, verify event flow tracing works end-to-end

### Logging and Monitoring (US3)

- [x] T063 [P] [US3] Add structured logging to backend event publishing in backend/src/dapr/pubsub.py
- [x] T064 [P] [US3] Add structured logging to notification service in microservices/notification-service/handlers.py
- [x] T065 [P] [US3] Add structured logging to recurring task service in microservices/recurring-task-service/handlers.py
- [x] T066 [P] [US3] Add structured logging to audit service in microservices/audit-service/handlers.py
- [x] T067 [P] [US3] Add structured logging to websocket service in microservices/websocket-service/handlers.py
- [x] T068 [US3] Implement event flow tracing with correlation IDs in backend/src/models/events.py

### Health Checks and Readiness (US3)

- [x] T069 [P] [US3] Add readiness probe endpoint to notification service in microservices/notification-service/main.py
- [x] T070 [P] [US3] Add readiness probe endpoint to recurring task service in microservices/recurring-task-service/main.py
- [x] T071 [P] [US3] Add readiness probe endpoint to audit service in microservices/audit-service/main.py
- [x] T072 [P] [US3] Add readiness probe endpoint to websocket service in microservices/websocket-service/main.py
- [x] T073 [US3] Update Helm templates with liveness and readiness probes in infra/helm/todo-app/templates/*-deployment.yaml

### Monitoring Tools Setup (US3)

- [x] T074 [P] [US3] Create kubectl-ai integration script in infra/oke/kubectl-ai-setup.sh
- [x] T075 [P] [US3] Create kagent integration script in infra/oke/kagent-setup.sh
- [x] T076 [US3] Document Dapr Dashboard access in infra/oke/MONITORING.md
- [x] T077 [US3] Create troubleshooting runbook in infra/oke/TROUBLESHOOTING.md

**Checkpoint**: All monitoring and observability tools should be operational, providing full visibility into system behavior

---

## Phase 6: User Story 4 - Secure Configuration Management (Priority: P4)

**Goal**: Ensure all secrets are managed securely via Kubernetes Secrets and Dapr Secrets building block

**Independent Test**: Verify no secrets in code/logs, application retrieves secrets at runtime successfully

### Secrets Management (US4)

- [x] T078 [US4] Update backend to retrieve COHERE_API_KEY via Dapr Secrets in backend/src/services/ai_service.py
- [x] T079 [US4] Update backend to retrieve JWT_SECRET via Dapr Secrets in backend/src/services/auth_service.py
- [x] T080 [US4] Update backend to retrieve DATABASE_URL via Dapr Secrets in backend/src/database.py
- [x] T081 [P] [US4] Update notification service to retrieve secrets via Dapr in microservices/notification-service/main.py
- [x] T082 [P] [US4] Update recurring task service to retrieve secrets via Dapr in microservices/recurring-task-service/main.py
- [x] T083 [P] [US4] Update audit service to retrieve secrets via Dapr in microservices/audit-service/main.py
- [x] T084 [P] [US4] Update websocket service to retrieve secrets via Dapr in microservices/websocket-service/main.py

### Security Validation (US4)

- [x] T085 [US4] Add secret masking to all log statements in backend/src/utils/logging.py
- [x] T086 [US4] Create secrets validation script in infra/oke/validate-secrets.sh
- [x] T087 [US4] Document secrets management process in infra/oke/SECRETS.md
- [x] T088 [US4] Add .env.example files with placeholder values (no real secrets) in backend/.env.example and microservices/*/.env.example

**Checkpoint**: All secrets should be managed securely with no exposure in code, logs, or configuration files

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final improvements and validation across all user stories

- [x] T089 [P] Update main README.md with OKE deployment instructions
- [x] T090 [P] Add architecture diagram to docs/architecture.md
- [x] T091 [P] Create demo script for hackathon judges in docs/DEMO.md
- [x] T092 Validate quickstart.md deployment instructions end-to-end
- [x] T093 [P] Add resource limit tuning based on actual usage in infra/helm/todo-app/values-oke.yaml
- [x] T094 [P] Optimize Docker images for smaller size in microservices/*/Dockerfile
- [x] T095 Add error handling for Dapr component failures in backend/src/dapr/*.py
- [x] T096 [P] Create rollback procedure documentation in infra/oke/ROLLBACK.md
- [x] T097 Validate all Dapr components load correctly with kubectl get components
- [x] T098 Run end-to-end smoke test: create task → verify event flow → check all consumers processed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3 → P4)
- **Polish (Phase 7)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Requires US1 infrastructure but can be developed in parallel
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Adds monitoring to existing services from US1
- **User Story 4 (P4)**: Can start after Foundational (Phase 2) - Enhances security of existing services from US1

### Within Each User Story

- **US1**: Event publishing → Microservices → Helm charts → OKE setup
- **US2**: Workflow structure → Build stages → Deploy stage → Verification
- **US3**: Logging → Health checks → Monitoring tools
- **US4**: Secrets retrieval → Security validation

### Parallel Opportunities

- All Setup tasks (T001-T004) can run in parallel
- All Foundational Dapr integration modules (T006-T008, T010-T012) can run in parallel
- All event publishing tasks (T015-T018) can run in parallel
- All microservice implementations (T021-T032) can run in parallel
- All Helm deployment templates (T035-T038) can run in parallel
- All CI/CD build stages (T050-T055) can run in parallel
- All logging additions (T063-T067) can run in parallel
- All readiness probe additions (T069-T072) can run in parallel
- All secrets updates (T081-T084) can run in parallel
- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)

---

## Parallel Example: User Story 1 Microservices

```bash
# Launch all microservice implementations together:
Task: "Create notification service main application in microservices/notification-service/main.py"
Task: "Create recurring task service main application in microservices/recurring-task-service/main.py"
Task: "Create audit service main application in microservices/audit-service/main.py"
Task: "Create websocket service main application in microservices/websocket-service/main.py"

# Launch all Dockerfile creations together:
Task: "Create Dockerfile for notification service in microservices/notification-service/Dockerfile"
Task: "Create Dockerfile for recurring task service in microservices/recurring-task-service/Dockerfile"
Task: "Create Dockerfile for audit service in microservices/audit-service/Dockerfile"
Task: "Create Dockerfile for websocket service in microservices/websocket-service/Dockerfile"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Deploy to OKE, test event flow end-to-end
5. Demo to judges if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP - event-driven architecture working!)
3. Add User Story 2 → Test independently → Deploy/Demo (automated CI/CD working!)
4. Add User Story 3 → Test independently → Deploy/Demo (monitoring and observability working!)
5. Add User Story 4 → Test independently → Deploy/Demo (secure secrets management working!)
6. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (Cloud deployment & events)
   - Developer B: User Story 2 (CI/CD pipeline)
   - Developer C: User Story 3 (Monitoring)
   - Developer D: User Story 4 (Secrets management)
3. Stories complete and integrate independently

---

## Summary

**Total Tasks**: 98 tasks across 7 phases
**Task Breakdown by User Story**:
- Setup: 4 tasks
- Foundational: 10 tasks (BLOCKS all user stories)
- User Story 1 (P1): 33 tasks (Cloud deployment & event-driven architecture)
- User Story 2 (P2): 15 tasks (Automated CI/CD pipeline)
- User Story 3 (P3): 15 tasks (Operational monitoring)
- User Story 4 (P4): 11 tasks (Secure configuration)
- Polish: 10 tasks (Cross-cutting improvements)

**Parallel Opportunities**: 45+ tasks marked [P] can run in parallel within their phase

**Independent Test Criteria**:
- US1: Deploy to OKE → Create task → Verify event published and consumed
- US2: Push code → Verify pipeline builds and deploys automatically
- US3: Access monitoring → View logs → Trace event flow
- US4: Verify no secrets in code/logs → Application retrieves secrets successfully

**Suggested MVP Scope**: Setup + Foundational + User Story 1 (47 tasks total)

---

## Notes

- [P] tasks = different files, no dependencies within phase
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Tests are NOT included as they were not explicitly requested in spec.md
- All tasks follow strict checklist format with task IDs, parallel markers, story labels, and file paths
