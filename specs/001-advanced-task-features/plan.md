# Implementation Plan: Advanced Task Management Features

**Branch**: `001-advanced-task-features` | **Date**: 2026-02-09 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-advanced-task-features/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Implement intermediate and advanced task management features for the Todo AI Chatbot, including priority levels (low/medium/high/urgent), tags (multiple per task), full-text search, advanced filtering (status/priority/tags/due date range), sorting (due date/priority/created/title), due dates with reminders (placeholder logging), and recurring tasks (auto-create next occurrence on completion). All features work through both UI and AI chatbot interfaces. Database schema extended with priority (string enum), tags (jsonb array), due_date (datetime), remind_at (datetime), recurrence_rule (jsonb). Implementation strictly limited to frontend (Next.js 16+) and backend (FastAPI + SQLModel + Neon DB + Cohere) - NO infrastructure, microservices, Dapr, Kafka, or cloud deployment changes.

## Technical Context

**Language/Version**: Python 3.11+ (backend), TypeScript/JavaScript with Next.js 16+ App Router (frontend)
**Primary Dependencies**: FastAPI, SQLModel, Cohere Python SDK, Neon PostgreSQL driver (backend); Next.js, React 18+, Tailwind CSS, Better Auth, Lucide React icons, date-fns or luxon (frontend)
**Storage**: Neon PostgreSQL database with SQLModel ORM; schema extensions: priority (string enum), tags (jsonb array with GIN index), due_date (timestamptz), remind_at (timestamptz), recurrence_rule (jsonb)
**Testing**: pytest (backend unit/integration), React Testing Library + Jest (frontend), manual verification checklist for each feature
**Target Platform**: Web application (browser-based UI + REST API backend)
**Project Type**: Web application (backend/ and frontend/ directories)
**Performance Goals**: Task list with 500 tasks loads in <2 seconds, search among 100+ tasks in <5 seconds, filter/sort operations <1 second, recurring task auto-generation <1 second
**Constraints**: Monolith architecture only (NO microservices, Dapr, Kafka, Kubernetes, CI/CD, monitoring infrastructure), no new external libraries beyond date-fns/luxon, search uses PostgreSQL ILIKE + trigram index (not full-text search), reminders are placeholder (log/console only), all features respect JWT authentication and user isolation
**Scale/Scope**: Single-user task management with 500+ tasks per user, 5 user stories (P1-P5), 57 functional requirements, 10 success criteria, zero regressions in existing Phase I-IV features

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Constitution Version**: 4.0.0 (Phase V – Event-Driven Microservices)

**Alignment Status**: ✅ PASS with scope clarification

**Analysis**:
This feature implements Phase V application-level features (priorities, tags, search, filter, sort, due dates, reminders, recurring tasks) within the existing monolith architecture. The constitution version 4.0.0 defines the ultimate vision with event-driven microservices, Dapr, and Kafka, but this feature represents **Phase V Part 1: Application Features** while infrastructure transformation is **Phase V Part 2: Future Work**.

**Constitution Compliance**:
- ✅ **Principle I (Spec-Driven Development)**: Full compliance - feature has complete spec.md with 5 user stories, 57 functional requirements, 10 success criteria
- ✅ **Principle IV (User Isolation)**: Full compliance - all new features respect user_id filtering and JWT authentication
- ✅ **Principle V (Technology Stack)**: Full compliance - uses Next.js 16+, React, Tailwind CSS (frontend); Python 3.11+, FastAPI, SQLModel, Neon PostgreSQL (backend); Cohere API (AI)
- ✅ **Principle VI (JWT Authentication)**: Full compliance - all new endpoints enforce JWT verification and user ownership
- ✅ **Principle VII (AI Agent Architecture)**: Full compliance - Cohere chatbot understands all new features via natural language
- ✅ **Principle XIX (Advanced Task Features)**: Full compliance - implements all required features (recurring tasks, due dates/reminders, priorities, tags, search, filter, sort)
- ⚠️ **Principles XVII-XVIII, XX-XXIII (Event-Driven Architecture)**: Deferred to Phase V Part 2 - current implementation uses monolith synchronous architecture as explicitly scoped

**Scope Boundary**: This feature intentionally excludes event-driven infrastructure (Dapr, Kafka, microservices, Kubernetes, CI/CD, monitoring) to deliver application features first. Infrastructure transformation will follow in a separate feature branch with its own spec/plan/tasks cycle.

**No Constitution Violations**: The scope limitation is intentional and documented in the feature spec. Constitution principles for application-level concerns (auth, user isolation, tech stack, AI integration, advanced features) are fully satisfied.

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── models/
│   │   └── task.py              # Extended Task model with priority, tags, due_date, remind_at, recurrence_rule
│   ├── schemas/
│   │   ├── task.py              # Pydantic schemas for request/response with new fields
│   │   └── filters.py           # Filter/sort query parameter schemas
│   ├── services/
│   │   ├── task_service.py      # Extended CRUD with search, filter, sort logic
│   │   └── recurring_service.py # Recurring task auto-generation logic
│   ├── api/
│   │   └── tasks.py             # Extended endpoints with query params for filter/search/sort
│   └── agent/
│       ├── tools.py             # Updated MCP tools with new parameters
│       └── cohere_agent.py      # Enhanced Cohere agent understanding new features
└── tests/
    ├── unit/
    │   ├── test_task_service.py
    │   └── test_recurring_service.py
    └── integration/
        └── test_tasks_api.py

frontend/
├── src/
│   ├── components/
│   │   ├── TaskForm.tsx         # Enhanced with priority dropdown, tag input, date pickers, recurrence selector
│   │   ├── TaskCard.tsx         # Enhanced with priority badges, tag chips, due date display
│   │   ├── TaskFilters.tsx      # New component for filter controls
│   │   ├── TaskSearch.tsx       # New component for search bar
│   │   └── TaskSort.tsx         # New component for sort dropdown
│   ├── app/
│   │   └── tasks/
│   │       └── page.tsx         # Updated task list page with filters/search/sort
│   └── lib/
│       ├── api.ts               # Extended API client with new query params
│       └── dateUtils.ts         # Date formatting utilities (date-fns or luxon)
└── tests/
    └── components/
        ├── TaskForm.test.tsx
        └── TaskFilters.test.tsx
```

**Structure Decision**: Web application structure (Option 2) selected based on existing backend/ and frontend/ directories. Backend uses FastAPI with SQLModel for database operations and Cohere for AI agent. Frontend uses Next.js 16+ App Router with React and Tailwind CSS. All new features extend existing models, services, and components without creating new top-level directories.

## Complexity Tracking

**Status**: No constitution violations detected - this section is not applicable.

**Rationale**: All constitution principles for application-level features are fully satisfied. The deferred scope (event-driven infrastructure) is intentional and documented in the feature specification, not a violation requiring justification. The monolith architecture approach is the simplest alternative for delivering advanced task management features without infrastructure complexity.
