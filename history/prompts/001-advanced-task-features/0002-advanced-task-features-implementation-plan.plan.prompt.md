---
id: 0002
title: Advanced Task Features Implementation Plan
stage: plan
date: 2026-02-09
surface: agent
model: claude-sonnet-4-5
feature: 001-advanced-task-features
branch: 001-advanced-task-features
user: Neha Shahzad
command: /sp.plan
labels: ["plan", "advanced-features", "priorities", "tags", "search", "filter", "sort", "due-dates", "reminders", "recurring-tasks", "phase-v"]
links:
  spec: specs/001-advanced-task-features/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-advanced-task-features/plan.md
  - specs/001-advanced-task-features/research.md
  - specs/001-advanced-task-features/data-model.md
  - specs/001-advanced-task-features/contracts/api-tasks.md
  - specs/001-advanced-task-features/contracts/cohere-agent-tools.md
  - specs/001-advanced-task-features/quickstart.md
tests:
  - none
---

## Prompt

/sp.plan Implementation Plan for Phase V – Intermediate + Advanced Level Features (Frontend + Backend Only)

Create:
- Updated database schema diagram/extension (tasks table with new columns: priority, tags, due_date, remind_at, recurrence_rule)
- Extended backend API documentation (new fields in request/response, query params for filter/search/sort)
- New/updated Pydantic models and SQLModel Task class
- Enhanced Cohere agent tool definitions (updated add_task, update_task, list_tasks to handle new params)
- Frontend component breakdown: TaskForm enhancements, TaskCard visuals, Filters/Sort/Search UI
- Basic recurring/reminder helper functions (backend logic stubs)
- Test cases / manual verification checklist for each new feature

Technical decisions provided:
- Priority enum: string enum (low/medium/high/urgent)
- Tags storage: jsonb array with GIN index
- Recurrence rule: simple JSON {frequency, interval}
- Reminder trigger: simple timestamp check on GET /tasks
- Search: PostgreSQL ILIKE + trigram index
- UI: datetime-local input + date-fns
- Filter/sort UI: dropdowns + search bar

Phases:
1. Database/Backend Schema
2. API Extensions
3. Cohere Agent Update
4. Frontend UI
5. Recurring/Reminder Logic
6. Polish/Testing
7. Final Review

## Response snapshot

Successfully created comprehensive implementation plan with complete Phase 0 research and Phase 1 design artifacts for advanced task management features.

**Plan Structure:**
- **Summary**: Implements 5 user stories (P1-P5) with priorities, tags, search, filter, sort, due dates, reminders, recurring tasks - strictly monolith architecture (no infrastructure changes)
- **Technical Context**: Python 3.11+/FastAPI/SQLModel/Neon PostgreSQL (backend), Next.js 16+/React/Tailwind CSS (frontend), performance goals defined
- **Constitution Check**: ✅ PASS - Full compliance with application-level principles, infrastructure transformation deferred to Phase V Part 2
- **Project Structure**: Web application (backend/ and frontend/) with detailed file tree showing all modified/new files

**Phase 0 - Research (research.md):**
- Database schema decisions: string enum priority, JSONB tags with GIN index, TIMESTAMPTZ for dates, simple JSON recurrence
- Search implementation: PostgreSQL ILIKE with trigram index (pg_trgm extension)
- Filter/sort: SQLModel query builder with dynamic WHERE/ORDER BY clauses
- Recurring logic: Synchronous next occurrence creation with idempotency check
- Reminder logic: Placeholder logging on GET /tasks
- Frontend UI: HTML5 datetime-local, color-coded priority badges, chip-based tag input
- Performance validation: All indexes defined, expected performance meets success criteria
- Risk analysis: 4 risks identified with mitigations

**Phase 1 - Design:**

1. **Data Model (data-model.md):**
   - Complete SQL migration script with 5 new columns, 2 constraints, 6 indexes, pg_trgm extension
   - SQLModel Task class with enums (TaskStatus, TaskPriority, RecurrenceFrequency)
   - Pydantic schemas: TaskCreate, TaskUpdate, TaskResponse, TaskFilterParams with validators
   - Recurrence rule structure: {"frequency": "daily|weekly|monthly|custom", "interval": 1}
   - Validation rules for all fields
   - Rollback script included

2. **API Contracts (contracts/api-tasks.md):**
   - Extended POST /api/tasks with all new fields
   - Extended GET /api/tasks with 10 query parameters (search, status, priority, tags, due_date_from/to, sort_by, sort_order, limit, offset)
   - New PATCH /api/tasks/{id}/complete endpoint triggering recurring logic
   - Complete request/response examples with error responses
   - Performance guarantees documented
   - Backward compatibility confirmed

3. **Cohere Agent Tools (contracts/cohere-agent-tools.md):**
   - Extended add_task tool with priority, tags, due_date, remind_at, recurrence_rule parameters
   - Extended list_tasks tool with search, filters, sort parameters
   - Extended update_task tool with all new fields
   - Extended complete_task tool with automatic next occurrence creation
   - Natural language understanding examples for all features
   - System prompt extensions with priority/tag/date/reminder/recurrence parsing
   - Date/time parsing utilities (parse_natural_date, parse_relative_time, calculate_next_due_date)
   - 4 test cases with expected tool calls

4. **Quickstart Guide (quickstart.md):**
   - 7 implementation phases with effort estimates
   - Phase 1: Database migration (1-2 hours) with SQL script and verification steps
   - Phase 2: Backend models/schemas (2-3 hours) with complete code examples
   - Phase 3: Backend services (3-4 hours) with TaskService and RecurringService implementations
   - Phase 4: Backend API endpoints (2-3 hours) with FastAPI route updates
   - Phase 5: Cohere agent enhancement (2-3 hours) with tool definitions and system prompt
   - Phase 6: Frontend UI components (4-5 hours) with TaskForm, TaskCard, Filters, Search, Sort
   - Phase 7: Testing and validation (2-3 hours) with unit/integration tests and manual checklist
   - Troubleshooting section with 5 common issues and solutions
   - Performance optimization tips
   - Rollback procedure
   - Total estimated effort: 17-24 hours

**Validation:**
- All artifacts reference spec.md requirements
- All 57 functional requirements addressable with this design
- All 10 success criteria achievable with this architecture
- Constitution compliance verified (no violations)
- Backward compatibility maintained (all new fields nullable)

## Outcome

- ✅ Impact: Created complete implementation plan with Phase 0 research and Phase 1 design artifacts for advanced task management features. Plan includes comprehensive technical context, constitution check (PASS), detailed project structure, research decisions for all technical approaches, complete data model with migration scripts, API contracts with 6 endpoints, Cohere agent tool specifications with natural language understanding, and 7-phase quickstart guide with 17-24 hour effort estimate.
- 🧪 Tests: No tests required for planning phase - test specifications included in quickstart.md Phase 7
- 📁 Files: Created/updated 6 files: plan.md (complete implementation plan), research.md (Phase 0 technical research), data-model.md (Phase 1 database schema and models), contracts/api-tasks.md (REST API specifications), contracts/cohere-agent-tools.md (AI agent tool definitions), quickstart.md (7-phase implementation guide)
- 🔁 Next prompts: 1) Run /sp.tasks to generate actionable task list from plan, 2) Run /sp.implement to execute implementation, 3) Create database migration and run Phase 1, 4) Implement backend services (Phase 2-3), 5) Implement frontend UI (Phase 6)
- 🧠 Reflection: This planning phase successfully translated the feature specification into a concrete, actionable implementation plan. The research phase validated all technical approaches against constitution constraints and performance requirements. The design phase produced complete contracts for database schema, REST API, and AI agent tools. The quickstart guide provides clear step-by-step instructions with code examples, making implementation straightforward. The plan maintains strict focus on monolith architecture (no infrastructure changes) as specified, with all event-driven features deferred to Phase V Part 2. Ready to proceed to task generation and implementation.

## Evaluation notes (flywheel)

- Failure modes observed: None - planning completed successfully with all required artifacts
- Graders run and results (PASS/FAIL): PASS - Constitution check passed, all design artifacts complete, no [NEEDS CLARIFICATION] markers, all technical decisions documented with rationale
- Prompt variant (if applicable): Standard /sp.plan command with detailed technical decisions and phased approach provided by user
- Next experiment (smallest change to try): Proceed to /sp.tasks to generate dependency-ordered task list, then begin implementation with Phase 1 (database migration)
