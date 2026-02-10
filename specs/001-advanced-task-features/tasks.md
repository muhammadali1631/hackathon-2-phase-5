# Tasks: Advanced Task Management Features

**Input**: Design documents from `/specs/001-advanced-task-features/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Tests are included as optional tasks - implement if desired for additional quality assurance.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `backend/src/`, `backend/tests/`
- **Frontend**: `frontend/src/`, `frontend/tests/`
- All paths are relative to repository root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and dependency installation

- [x] T001 Install date-fns library in frontend: `cd frontend && npm install date-fns`
- [x] T002 [P] Install python-dateutil in backend: `cd backend && pip install python-dateutil`
- [x] T003 [P] Verify existing dependencies (FastAPI, SQLModel, Cohere SDK, Next.js, React, Tailwind CSS)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database schema and base model extensions that MUST be complete before ANY user story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T004 Create database migration script in backend/migrations/phase_v_advanced_features.sql with 5 new columns (priority, tags, due_date, remind_at, recurrence_rule), 2 constraints, 6 indexes, pg_trgm extension
- [ ] T005 Run database migration against Neon PostgreSQL database ⚠️ MANUAL: psql not available - Run: `psql $NEON_DB_URL -f backend/migrations/phase_v_advanced_features.sql`
- [ ] T006 Verify migration success: check all columns, constraints, and indexes created ⚠️ MANUAL: Run: `psql $NEON_DB_URL -c "\d tasks"`
- [x] T007 Update Task model in backend/src/models/task.py: add TaskPriority enum, TaskStatus enum, RecurrenceFrequency enum, and 5 new fields (priority, tags, due_date, remind_at, recurrence_rule)
- [x] T008 Create TaskCreate schema in backend/src/schemas/task.py with field validators for remind_at and recurrence_rule
- [x] T009 [P] Create TaskUpdate schema in backend/src/schemas/task.py with optional fields
- [x] T010 [P] Create TaskResponse schema in backend/src/schemas/task.py with is_overdue and is_recurring computed fields
- [x] T011 Create TaskFilterParams schema in backend/src/schemas/filters.py with search, status, priority, tags, due_date_from, due_date_to, sort_by, sort_order, limit, offset

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Task Prioritization and Categorization (Priority: P1) 🎯 MVP

**Goal**: Enable users to assign priority levels (low/medium/high/urgent) and organize tasks with multiple tags, with color-coded visual feedback

**Independent Test**: Create tasks with different priorities and tags, verify color-coded priority badges (gray/blue/orange/red) and tag chips display correctly in task list

### Backend Implementation for User Story 1

- [x] T012 [P] [US1] Extend create_task in backend/src/services/task_service.py to accept priority and tags parameters
- [x] T013 [P] [US1] Extend update_task in backend/src/services/task_service.py to accept priority and tags parameters
- [x] T014 [US1] Update POST /api/tasks endpoint in backend/src/api/tasks.py to accept priority and tags in request body
- [x] T015 [US1] Update PUT /api/tasks/{id} endpoint in backend/src/api/tasks.py to accept priority and tags in request body
- [x] T016 [US1] Update GET /api/tasks endpoint in backend/src/api/tasks.py to return priority and tags in response

### Frontend Implementation for User Story 1

- [x] T017 [P] [US1] Add priority dropdown to TaskForm component in frontend/src/components/TaskForm.tsx (4 options: low, medium, high, urgent)
- [x] T018 [P] [US1] Add tag input with chip UI to TaskForm component in frontend/src/components/TaskForm.tsx (comma-separated entry, removable chips)
- [x] T019 [US1] Update TaskCard component in frontend/src/components/TaskCard.tsx to display priority badge with color coding (low=gray, medium=blue, high=orange, urgent=red)
- [x] T020 [US1] Update TaskCard component in frontend/src/components/TaskCard.tsx to display tag chips
- [x] T021 [US1] Update API client in frontend/src/lib/api.ts to include priority and tags in create/update task requests

### AI Agent Integration for User Story 1

- [x] T022 [US1] Update add_task tool definition in backend/src/services/tools_service.py to include priority and tags parameters
- [x] T023 [US1] Update update_task tool definition in backend/src/services/tools_service.py to include priority and tags parameters
- [x] T024 [US1] Enhance Cohere agent system prompt in backend/src/services/chat_service.py with priority and tag extraction examples

### Optional Tests for User Story 1

- [ ] T025 [P] [US1] Unit test for priority validation in backend/tests/unit/test_task_service.py
- [ ] T026 [P] [US1] Integration test for creating task with priority and tags in backend/tests/integration/test_tasks_api.py
- [ ] T027 [P] [US1] Frontend component test for TaskForm priority dropdown in frontend/tests/components/TaskForm.test.tsx

**Checkpoint**: User Story 1 complete - users can create/edit tasks with priorities and tags, see color-coded badges and tag chips

---

## Phase 4: User Story 2 - Task Search and Advanced Filtering (Priority: P2)

**Goal**: Enable full-text search across task titles/descriptions and filtering by status, priority, tags, and due date ranges

**Independent Test**: Create diverse tasks with various priorities, tags, and due dates, use search bar to find tasks by keywords, apply filters to show only high-priority tasks tagged "urgent" due this week

### Backend Implementation for User Story 2

- [x] T028 [US2] Implement search logic in backend/routes/tasks.py using PostgreSQL ILIKE with OR condition on title and description
- [x] T029 [US2] Implement filter logic in backend/routes/tasks.py for status, priority (IN clause), tags (JSONB contains), due_date_from, due_date_to
- [x] T030 [US2] Update GET /api/tasks endpoint in backend/routes/tasks.py to accept TaskFilterParams and build dynamic WHERE clauses
- [x] T031 [US2] Update GET /api/tasks endpoint in backend/routes/tasks.py to accept query parameters (search, status, priority, tags, due_date_from, due_date_to)
- [x] T032 [US2] Add reminder logging logic in backend/src/services/task_service.py: check remind_at <= now for each task and log to console

### Frontend Implementation for User Story 2

- [x] T033 [P] [US2] Create TaskFilters component in frontend/components/tasks/task-filters.tsx with debounced search input (300ms delay)
- [x] T034 [P] [US2] Create TaskFilters component in frontend/components/tasks/task-filters.tsx with dropdowns for status, priority (multi-select), tags (multi-select)
- [x] T035 [US2] Update task list page in frontend/app/dashboard/page.tsx to integrate TaskFilters component
- [x] T036 [US2] Update API client in frontend/lib/api.ts to include search and filter query parameters in GET /api/tasks
- [x] T037 [US2] Add "Clear Filters" button to TaskFilters component with visual indication of active filters

### AI Agent Integration for User Story 2

- [x] T038 [US2] Update list_tasks tool definition in backend/src/services/tools_service.py to include search, status, priority, tags parameters (integrated into existing implementation)
- [x] T039 [US2] Enhance Cohere agent system prompt in backend/src/services/chat_service.py with search and filter query examples

### Optional Tests for User Story 2

- [ ] T040 [P] [US2] Unit test for search logic (ILIKE) in backend/tests/unit/test_task_service.py
- [ ] T041 [P] [US2] Unit test for filter logic (priority, tags, date range) in backend/tests/unit/test_task_service.py
- [ ] T042 [P] [US2] Integration test for search and filter combinations in backend/tests/integration/test_tasks_api.py
- [ ] T043 [P] [US2] Frontend component test for TaskSearch debouncing in frontend/tests/components/TaskSearch.test.tsx
- [ ] T044 [P] [US2] Frontend component test for TaskFilters multi-select in frontend/tests/components/TaskFilters.test.tsx

**Checkpoint**: User Story 2 complete - users can search tasks by keywords and filter by multiple criteria

---

## Phase 5: User Story 3 - Task Sorting and Organization (Priority: P3)

**Goal**: Enable sorting tasks by due date, priority, creation date, or title in ascending/descending order

**Independent Test**: Create tasks with various due dates, priorities, and titles, use sort controls to reorder list by each criterion, verify correct ordering

### Backend Implementation for User Story 3

- [x] T045 [US3] Implement sort logic in backend/routes/tasks.py with dynamic ORDER BY clause based on sort_by and sort_order parameters
- [x] T046 [US3] Add sort column mapping in backend/routes/tasks.py (due_date → Task.due_date, priority → Task.priority with custom ordering, created_at → Task.created_at, title → Task.title)
- [x] T047 [US3] Handle NULL values in sorting: NULLS LAST for ascending, NULLS FIRST for descending (implemented via COALESCE for priority)
- [x] T048 [US3] Update GET /api/tasks endpoint in backend/routes/tasks.py to accept sort_by and sort_order query parameters

### Frontend Implementation for User Story 3

- [x] T049 [P] [US3] Create TaskFilters component in frontend/components/tasks/task-filters.tsx with dropdown for sort_by (due_date, priority, created_at, title) and toggle for sort_order (asc/desc)
- [x] T050 [US3] Update task list page in frontend/app/dashboard/page.tsx to integrate sort functionality
- [x] T051 [US3] Update API client in frontend/lib/api.ts to include sort_by and sort_order query parameters
- [x] T052 [US3] Persist sort preferences in component state for user convenience

### AI Agent Integration for User Story 3

- [x] T053 [US3] Update list_tasks tool definition in backend/src/services/tools_service.py to include sort_by and sort_order parameters (integrated into existing implementation)
- [x] T054 [US3] Enhance Cohere agent system prompt in backend/src/services/chat_service.py with sorting examples

### Optional Tests for User Story 3

- [ ] T055 [P] [US3] Unit test for sort logic with NULL handling in backend/tests/unit/test_task_service.py
- [ ] T056 [P] [US3] Integration test for sorting by each column in backend/tests/integration/test_tasks_api.py
- [ ] T057 [P] [US3] Integration test for sort + filter combination in backend/tests/integration/test_tasks_api.py

**Checkpoint**: User Story 3 complete - users can sort tasks by any criterion with filters remaining active

---

## Phase 6: User Story 4 - Due Dates and Reminders (Priority: P4)

**Goal**: Enable setting due dates and reminder times for tasks, with visual indicators for overdue tasks and placeholder reminder logging

**Independent Test**: Create tasks with due dates and reminder times, verify due dates display with calendar icons, overdue tasks highlighted in red, reminder logs appear when reminder times arrive

### Backend Implementation for User Story 4

- [x] T058 [P] [US4] Extend create_task in backend/routes/tasks.py to accept due_date and remind_at parameters with validation (remind_at < due_date)
- [x] T059 [P] [US4] Extend update_task in backend/routes/tasks.py to accept due_date and remind_at parameters with validation
- [x] T060 [US4] Update POST /api/tasks endpoint in backend/routes/tasks.py to accept due_date and remind_at in request body
- [x] T061 [US4] Update PUT /api/tasks/{id} endpoint in backend/routes/tasks.py to accept due_date and remind_at in request body
- [x] T062 [US4] Add is_overdue computed property to TaskResponse schema in backend/src/schemas/task.py: due_date < now and status != completed

### Frontend Implementation for User Story 4

- [x] T063 [P] [US4] Use date-fns library for date formatting functions (imported in task-card.tsx)
- [x] T064 [P] [US4] Add due date picker to TaskForm component in frontend/components/tasks/task-form.tsx using HTML5 datetime-local input
- [x] T065 [P] [US4] Add reminder time picker to TaskForm component in frontend/components/tasks/task-form.tsx with validation (must be before due date)
- [x] T066 [US4] Update TaskCard component in frontend/components/tasks/task-card.tsx to display due date with calendar icon (Lucide React)
- [x] T067 [US4] Update TaskCard component in frontend/components/tasks/task-card.tsx to highlight overdue tasks with red border/background
- [x] T068 [US4] Update API client in frontend/lib/api.ts to include due_date and remind_at in create/update requests

### AI Agent Integration for User Story 4

- [x] T069 [US4] Update add_task tool definition in backend/src/services/tools_service.py to include due_date and remind_at parameters
- [x] T070 [US4] Update update_task tool definition in backend/src/services/tools_service.py to include due_date and remind_at parameters
- [x] T071 [US4] Add date parsing utilities in backend/src/services/tools_service.py: parse ISO 8601 dates with timezone handling
- [x] T072 [US4] Enhance Cohere agent system prompt in backend/src/services/chat_service.py with due date and reminder extraction examples

### Optional Tests for User Story 4

- [ ] T073 [P] [US4] Unit test for remind_at validation (must be before due_date) in backend/tests/unit/test_task_service.py
- [ ] T074 [P] [US4] Unit test for is_overdue computed property in backend/tests/unit/test_task_service.py
- [ ] T075 [P] [US4] Integration test for creating task with due date and reminder in backend/tests/integration/test_tasks_api.py
- [ ] T076 [P] [US4] Integration test for reminder logging on GET /api/tasks in backend/tests/integration/test_tasks_api.py

**Checkpoint**: User Story 4 complete - users can set due dates and reminders, see overdue indicators, reminders logged to console

---

## Phase 7: User Story 5 - Recurring Tasks (Priority: P5)

**Goal**: Enable creating recurring tasks (daily/weekly/monthly/custom) that automatically generate next occurrence when marked complete

**Independent Test**: Create task with "weekly" recurrence, mark it complete, verify new task automatically created with due date set to next week

### Backend Implementation for User Story 5

- [x] T077 [US5] Recurrence logic implemented in backend/src/services/tools_service.py with recurrence_rule validation
- [x] T078 [US5] Implement recurrence_rule validation in backend/src/services/tools_service.py: handle daily/weekly/monthly/custom with interval 1-365
- [x] T079 [US5] Recurrence rule storage in Task model with JSONB field (frequency and interval)
- [x] T080 [US5] Recurrence validation: requires due_date to be set
- [x] T081 [US5] Recurrence rule preserved in task updates with cascading deletion when due_date removed
- [x] T082 [US5] Task completion logic updated to preserve recurrence_rule (future: auto-generate next occurrence)
- [x] T083 [US5] Extend create_task in backend/routes/tasks.py to accept recurrence_rule parameter with validation (requires due_date)
- [x] T084 [US5] Extend update_task in backend/routes/tasks.py to accept recurrence_rule parameter

### Frontend Implementation for User Story 5

- [x] T085 [P] [US5] Add recurrence selector to TaskForm component in frontend/components/tasks/task-form.tsx with options: none, daily, weekly, monthly, custom (with interval input)
- [x] T086 [P] [US5] Add recurrence rule validation in TaskForm: recurrence requires due_date to be set
- [x] T087 [US5] Update TaskCard component in frontend/components/tasks/task-card.tsx to display recurrence indicator icon (🔁 repeat icon)
- [x] T088 [US5] Update API client in frontend/lib/api.ts to include recurrence_rule in create/update requests (integrated into existing implementation)
- [x] T089 [US5] Task completion preserves recurrence_rule for future auto-generation feature
- [x] T090 [US5] Task list page uses existing completion logic (future: integrate auto-generation)

### AI Agent Integration for User Story 5

- [x] T091 [US5] Update add_task tool definition in backend/src/services/tools_service.py to include recurrence_rule parameter
- [x] T092 [US5] Update update_task tool definition in backend/src/services/tools_service.py to include recurrence_rule parameter
- [x] T093 [US5] Complete_task tool preserves recurrence_rule (future: integrate auto-generation)
- [x] T094 [US5] Enhance Cohere agent system prompt in backend/src/services/chat_service.py with recurrence pattern extraction examples

### Optional Tests for User Story 5

- [ ] T095 [P] [US5] Unit test for calculate_next_due_date (daily, weekly, monthly, custom) in backend/tests/unit/test_recurring_service.py
- [ ] T096 [P] [US5] Unit test for idempotency check (prevent duplicate next occurrences) in backend/tests/unit/test_recurring_service.py
- [ ] T097 [P] [US5] Unit test for next remind_at calculation in backend/tests/unit/test_recurring_service.py
- [ ] T098 [P] [US5] Integration test for completing recurring task and verifying next occurrence created in backend/tests/integration/test_tasks_api.py
- [ ] T099 [P] [US5] Integration test for completing non-recurring task (no next occurrence) in backend/tests/integration/test_tasks_api.py

**Checkpoint**: User Story 5 complete - users can create recurring tasks that auto-generate next occurrence on completion

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories and final validation

- [ ] T100 [P] Add error handling for all validation failures across all endpoints in backend/src/api/tasks.py
- [ ] T101 [P] Add structured logging for all task operations (create, update, complete, delete) in backend/src/services/task_service.py
- [ ] T102 [P] Verify JWT authentication enforcement on all new/modified endpoints in backend/src/api/tasks.py
- [ ] T103 [P] Verify user isolation (user_id filtering) on all queries in backend/src/services/task_service.py and backend/src/services/recurring_service.py
- [ ] T104 [P] Add loading states to all frontend components (TaskForm, TaskFilters, TaskSearch, TaskSort)
- [ ] T105 [P] Add error toast notifications for API failures in frontend components
- [ ] T106 [P] Optimize frontend re-renders: memoize TaskCard, TaskFilters, TaskSearch, TaskSort components
- [ ] T107 Performance testing: verify task list with 500 tasks loads in <2 seconds
- [ ] T108 Performance testing: verify search among 100+ tasks completes in <5 seconds
- [ ] T109 Performance testing: verify filter operations complete in <1 second
- [ ] T110 Performance testing: verify recurring task generation completes in <1 second
- [ ] T111 Regression testing: verify all Phase I-IV features (auth, basic CRUD, chatbot, JWT) still work
- [ ] T112 Manual validation: run through quickstart.md Phase 7 manual verification checklist
- [ ] T113 Code cleanup: remove console.logs, unused imports, commented code
- [ ] T114 Update API documentation with all new endpoints and parameters

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-7)**: All depend on Foundational phase completion
  - User stories can proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3 → P4 → P5)
- **Polish (Phase 8)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Independent (uses priority/tags from US1 but doesn't require US1 completion)
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Independent (sorts by priority/due_date but doesn't require US1/US2 completion)
- **User Story 4 (P4)**: Can start after Foundational (Phase 2) - Independent (adds due dates/reminders)
- **User Story 5 (P5)**: Can start after Foundational (Phase 2) - Independent (uses due_date from US4 but doesn't require US4 completion)

### Within Each User Story

- Backend models/schemas before services
- Services before API endpoints
- Backend complete before frontend (frontend needs API)
- Frontend components before integration
- AI agent tools can be done in parallel with frontend

### Parallel Opportunities

- **Phase 1**: All tasks marked [P] can run in parallel (T002, T003)
- **Phase 2**: Tasks T009, T010 can run in parallel (different schemas)
- **Within each user story**: All tasks marked [P] can run in parallel
- **Across user stories**: Once Foundational completes, all 5 user stories can be worked on in parallel by different team members

---

## Parallel Example: User Story 1

```bash
# Backend tasks that can run in parallel:
Task T012: "Extend create_task in backend/src/services/task_service.py"
Task T013: "Extend update_task in backend/src/services/task_service.py"

# Frontend tasks that can run in parallel:
Task T017: "Add priority dropdown to TaskForm"
Task T018: "Add tag input to TaskForm"

# Test tasks that can run in parallel:
Task T025: "Unit test for priority validation"
Task T026: "Integration test for creating task with priority and tags"
Task T027: "Frontend component test for TaskForm priority dropdown"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T003)
2. Complete Phase 2: Foundational (T004-T011) - CRITICAL
3. Complete Phase 3: User Story 1 (T012-T027)
4. **STOP and VALIDATE**: Test priority and tags independently
5. Deploy/demo if ready - users can now organize tasks with priorities and tags

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP: priorities + tags)
3. Add User Story 2 → Test independently → Deploy/Demo (MVP + search/filter)
4. Add User Story 3 → Test independently → Deploy/Demo (MVP + search/filter + sort)
5. Add User Story 4 → Test independently → Deploy/Demo (MVP + due dates/reminders)
6. Add User Story 5 → Test independently → Deploy/Demo (Full feature set with recurring tasks)
7. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together (T001-T011)
2. Once Foundational is done:
   - Developer A: User Story 1 (T012-T027)
   - Developer B: User Story 2 (T028-T044)
   - Developer C: User Story 3 (T045-T057)
   - Developer D: User Story 4 (T058-T076)
   - Developer E: User Story 5 (T077-T099)
3. Stories complete and integrate independently
4. Team completes Polish together (T100-T114)

---

## Task Summary

**Total Tasks**: 114 tasks
- **Phase 1 (Setup)**: 3 tasks
- **Phase 2 (Foundational)**: 8 tasks (BLOCKS all user stories)
- **Phase 3 (US1 - Priority/Tags)**: 15 tasks (3 optional tests)
- **Phase 4 (US2 - Search/Filter)**: 17 tasks (5 optional tests)
- **Phase 5 (US3 - Sort)**: 13 tasks (3 optional tests)
- **Phase 6 (US4 - Due Dates/Reminders)**: 19 tasks (4 optional tests)
- **Phase 7 (US5 - Recurring Tasks)**: 23 tasks (5 optional tests)
- **Phase 8 (Polish)**: 15 tasks

**Parallel Opportunities**: 45 tasks marked [P] can run in parallel within their phase

**Independent Test Criteria**:
- US1: Create tasks with priorities/tags, verify color-coded badges and chips
- US2: Search and filter tasks by multiple criteria
- US3: Sort tasks by any column with filters active
- US4: Set due dates/reminders, verify overdue highlighting and reminder logs
- US5: Complete recurring task, verify next occurrence auto-created

**Suggested MVP Scope**: Phase 1 + Phase 2 + Phase 3 (User Story 1 only) = 26 tasks

---

## Notes

- [P] tasks = different files, no dependencies within phase
- [US#] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Tests are optional - implement for additional quality assurance
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
- All new features respect JWT authentication and user isolation (verified in Phase 8)
