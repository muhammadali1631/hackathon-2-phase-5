---
id: 0002
title: Oracle OKE Dapr Infrastructure Planning
stage: plan
date: 2026-02-09
surface: agent
model: claude-sonnet-4-5
feature: 001-oke-dapr-infrastructure
branch: 001-oke-dapr-infrastructure
user: system
command: /sp.plan
labels: ["infrastructure", "dapr", "oke", "event-driven", "kubernetes", "kafka", "microservices"]
links:
  spec: specs/001-oke-dapr-infrastructure/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-oke-dapr-infrastructure/plan.md
  - specs/001-oke-dapr-infrastructure/research.md
  - specs/001-oke-dapr-infrastructure/data-model.md
  - specs/001-oke-dapr-infrastructure/quickstart.md
  - specs/001-oke-dapr-infrastructure/contracts/events.yaml
  - specs/001-oke-dapr-infrastructure/contracts/dapr-components.yaml
  - specs/001-oke-dapr-infrastructure/contracts/microservices-api.yaml
  - CLAUDE.md (updated with new technologies)
tests:
  - N/A (planning phase - no code tests)
---

## Prompt

Implementation Plan for Phase V – Remaining Infrastructure & Cloud-Native Integration (Oracle OKE Only)
Create:

Detailed final architecture diagram (showing existing monolith pods + Dapr sidecars + Kafka/Redpanda → event flow to future consumers)
Dapr component YAMLs for all required building blocks (kafka-pubsub, state.postgresql, scheduler.jobs, secretstores.kubernetes)
Upgraded Helm chart (add dapr.io/sidecar annotations, env vars for Dapr ports, component references)
Oracle OKE cluster creation & access setup commands (OCI CLI or console steps)
GitHub Actions workflow file (.github/workflows/deploy-oke.yml) for build → push → deploy
Monitoring & logging visibility plan (kubectl logs, Dapr dashboard, kagent analysis commands)
Secrets management strategy (Kubernetes Secrets + Dapr secretstores)
Demo script for judges (create task → see Dapr Pub/Sub event → Kafka topic message → logs)

Decisions needing documentation:

Kafka backend: Redpanda Cloud serverless (free tier, fast setup) vs Strimzi self-hosted in OKE → Choose Redpanda Cloud (zero management, free, Kafka-compatible, no Zookeeper)
Dapr Jobs vs Cron Bindings for reminders → Dapr Jobs API (exact timing, no polling, better for hackathon demo)
Secret storage: Kubernetes Secrets only vs Dapr secretstores → Dapr secretstores (portable, unified API, future-proof)
Helm upgrade strategy: Patch existing Phase IV chart vs create new → Patch existing (add sidecars, components, annotations)
GitHub Actions runner: ubuntu-latest vs self-hosted → ubuntu-latest (free, sufficient)
Registry: GitHub Container Registry (ghcr.io) vs Docker Hub → ghcr.io (integrated with GitHub Actions, private option)

Testing strategy (validation against success criteria):

Dapr sidecar health: kubectl get pods → sidecars running, no CrashLoop
Pub/Sub test: Create task via UI/chat → verify Dapr publishes to Kafka topic → see message in Redpanda dashboard/logs
State test: Save/fetch conversation state via Dapr HTTP → confirm persistence
Secrets test: Fetch COHERE_API_KEY via Dapr secrets API → agent uses it
Jobs test: Schedule dummy job → verify callback endpoint hit
Oracle OKE access: kubectl get nodes → cluster healthy
CI/CD pipeline: Push to main → GitHub Actions runs → images pushed → helm upgrade succeeds on OKE
End-to-end: Login → chat → task operation → event published → visible in Kafka + logs
kagent/kubectl-ai demo: "analyze cluster health", "scale frontend to 3 replicas", "why pod pending?"
No regressions: All intermediate/advanced Todo features still work perfectly

Technical details:

Use spec-concurrent approach: Create Dapr components first → update Helm → configure CI/CD → deploy to OKE
Dapr init on OKE: dapr init -k after cluster access
Redpanda setup: Sign up → create serverless cluster → get bootstrap URL + credentials → put in Dapr kafka-pubsub YAML
Helm values: image tags from CI/CD, Dapr app-id, sidecar resources
GitHub Actions secrets: OCI credentials, cluster kubeconfig (or use oci cli action)
Secrets injection: Dapr secretstores.kubernetes → reference in app code via HTTP

Organize by phases:

Dapr Components & Configuration
→ Create YAMLs for pubsub.kafka, state.postgresql, scheduler.jobs, secretstores.kubernetes
→ Apply to OKE cluster
Helm Chart Upgrade
→ Add dapr.io/sidecar annotations to frontend & backend deployments
→ Configure Dapr app-id, ports, components
→ Update values.yaml for secrets/env
Oracle OKE Cluster Setup
→ Create always-free OKE cluster (4 OCPU, 24GB)
→ Configure kubectl access (oci ce cluster create-kubeconfig)
→ Install Dapr CLI → dapr init -k
GitHub Actions CI/CD Pipeline
→ Workflow: test → build/push images to ghcr.io → helm upgrade on OKE
→ Use OCI actions for authentication
Event Publishing Integration
→ Add Dapr Pub/Sub calls in backend (HTTP post to localhost:3500/v1.0/publish/...)
→ Test event flow to Redpanda
Monitoring & Logging Setup
→ Enable Dapr dashboard
→ Document kubectl-ai/kagent commands for health check
→ Basic pod logs via kubectl logs
Final Deployment & Verification
→ helm install/upgrade on OKE
→ Access via Ingress (configure domain or LoadBalancer)
→ Full demo: task → event → visible in Kafka + Dapr logs
→ Verify intermediate/advanced features still perfect

This plan ensures a clean, focused, Oracle OKE-only final integration – Dapr-powered, event-driven, CI/CD-ready, and judge-impressing without touching already-completed features.

## Response snapshot

Completed comprehensive implementation planning for Oracle OKE deployment with event-driven architecture using Dapr and Kafka/Redpanda.

**Planning Artifacts Created**:

1. **plan.md** - Implementation plan with technical context, constitution check, project structure, and complexity tracking
2. **research.md** - Detailed research and decisions for 8 key architectural choices:
   - Redpanda Cloud selected for Kafka backend (zero management, free tier)
   - Dapr Jobs API selected for reminder scheduling (exact timing, push-based)
   - Dapr Secretstores selected for secrets management (portable abstraction)
   - Helm chart upgrade strategy (patch existing Phase IV chart)
   - GitHub Actions with ubuntu-latest and ghcr.io for CI/CD
   - Oracle OKE setup method (Console + OCI CLI hybrid)
   - CloudEvents-inspired event schema design
   - Resource allocation strategy (fits within 4 OCPU / 24GB with buffer)

3. **data-model.md** - Complete data models including:
   - 5 event types with full schemas (task.created, task.updated, task.completed, task.deleted, reminder.due)
   - 4 Dapr component specifications (kafka-pubsub, statestore-postgresql, kubernetes-secrets, scheduler-jobs)
   - Infrastructure entities (OKE cluster, deployments, services, ingress, CI/CD pipeline)
   - State transitions and validation rules

4. **contracts/** directory with 3 contract files:
   - events.yaml - Event contracts with schemas, producers, consumers, topics, idempotency strategy
   - dapr-components.yaml - Dapr component specifications with Kubernetes manifests and troubleshooting
   - microservices-api.yaml - API contracts for all 6 services with health endpoints, event subscriptions, resource limits

5. **quickstart.md** - Comprehensive deployment guide including:
   - Prerequisites and required tools
   - Step-by-step OKE cluster creation
   - Dapr installation and configuration
   - Redpanda Cloud setup
   - Kubernetes secrets creation
   - Dapr components deployment
   - Helm chart deployment
   - Verification procedures
   - 10-minute demo script for hackathon judges
   - Troubleshooting guide

6. **CLAUDE.md** - Updated agent context with new technologies (Dapr, Kafka/Redpanda, OKE, Helm, GitHub Actions)

**Constitution Compliance**: All principles validated. One partial compliance (Principle XXI - Minikube local development omitted) justified due to hackathon timeline and Oracle OKE focus requirement.

**Architectural Decisions Identified**: Three significant decisions requiring ADR documentation:
1. Event Backbone Selection (Redpanda Cloud vs Strimzi)
2. Dapr Building Blocks Adoption for Portability
3. Oracle OKE Only Deployment Strategy

**Next Steps**: Run `/sp.tasks` to generate tasks.md with implementation tasks based on this plan.

## Outcome

- ✅ Impact: Complete implementation plan for Oracle OKE deployment with event-driven architecture. All design artifacts created (research, data models, contracts, deployment guide). Ready for task generation and implementation.
- 🧪 Tests: N/A (planning phase - validation tests will be defined in tasks.md)
- 📁 Files: 7 files created/modified (plan.md, research.md, data-model.md, quickstart.md, 3 contract files, CLAUDE.md updated)
- 🔁 Next prompts: `/sp.tasks` to generate implementation tasks, `/sp.adr event-backbone-selection` to document Kafka backend decision, `/sp.adr dapr-portability-adoption` to document Dapr abstraction decision, `/sp.adr oke-only-deployment` to document single-cloud strategy
- 🧠 Reflection: Planning workflow executed successfully following spec-driven methodology. All unknowns from technical context resolved through research. Event schemas and Dapr components fully specified before implementation. Resource allocation validated to fit within OKE free tier constraints. Demo script designed to impress hackathon judges with event-driven architecture and Dapr portability.

## Evaluation notes (flywheel)

- Failure modes observed: None - planning workflow completed successfully
- Graders run and results (PASS/FAIL): Constitution Check PASS (with justified partial compliance), Post-Design Re-Evaluation PASS
- Prompt variant (if applicable): Standard /sp.plan workflow
- Next experiment (smallest change to try): N/A - proceed to task generation with `/sp.tasks`
