# Phase 0: Research - Advanced Task Management Features

**Feature**: 001-advanced-task-features
**Date**: 2026-02-09
**Status**: Complete

## Research Objectives

Investigate technical approaches for implementing priorities, tags, full-text search, filtering, sorting, due dates, reminders, and recurring tasks within the existing FastAPI + SQLModel + Neon PostgreSQL + Next.js 16+ stack without introducing new external libraries or infrastructure changes.

## Database Schema Research

### Priority Field
**Decision**: String enum column with CHECK constraint
- **Options Considered**:
  - Integer (1-4) with mapping in code
  - String enum ('low', 'medium', 'high', 'urgent')
  - Separate priority table with foreign key
- **Selected**: String enum with CHECK constraint
- **Rationale**: Self-documenting, no joins required, SQLModel supports Enum types natively, PostgreSQL CHECK constraint ensures data integrity
- **Implementation**: `priority: Optional[str] = Field(default=None, sa_column_kwargs={"check": "priority IN ('low', 'medium', 'high', 'urgent')"})`

### Tags Field
**Decision**: JSONB array with GIN index
- **Options Considered**:
  - Separate tags table with many-to-many relationship
  - PostgreSQL array type (text[])
  - JSONB array
- **Selected**: JSONB array with GIN index
- **Rationale**: No joins, supports containment queries (@> operator), GIN index for fast lookups, SQLModel supports JSON columns
- **Implementation**: `tags: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))`
- **Index**: `CREATE INDEX idx_tasks_tags ON tasks USING GIN (tags jsonb_path_ops);`

### Due Date and Reminder Fields
**Decision**: TIMESTAMPTZ columns with timezone awareness
- **Options Considered**:
  - DATE only (no time component)
  - TIMESTAMP without timezone
  - TIMESTAMPTZ with timezone
- **Selected**: TIMESTAMPTZ
- **Rationale**: Supports exact-time reminders, timezone-aware for international users, SQLModel datetime fields map to TIMESTAMPTZ automatically
- **Implementation**:
  - `due_date: Optional[datetime] = Field(default=None)`
  - `remind_at: Optional[datetime] = Field(default=None)`
- **Validation**: Backend validates remind_at < due_date

### Recurrence Rule Field
**Decision**: JSONB column with simple structure
- **Options Considered**:
  - iCalendar RRULE string (RFC 5545)
  - Simple JSONB with frequency and interval
  - Separate recurrence_rules table
- **Selected**: Simple JSONB structure
- **Rationale**: No external library needed, sufficient for daily/weekly/monthly/custom patterns, easy to parse and validate
- **Schema**: `{"frequency": "daily|weekly|monthly|custom", "interval": 1}`
- **Implementation**: `recurrence_rule: Optional[dict] = Field(default=None, sa_column=Column(JSON))`

## Search Implementation Research

### Full-Text Search Approach
**Decision**: PostgreSQL ILIKE with optional trigram index
- **Options Considered**:
  - PostgreSQL tsvector + tsquery (full-text search)
  - ILIKE pattern matching
  - External search service (Elasticsearch)
- **Selected**: ILIKE with trigram index (pg_trgm extension)
- **Rationale**: Simple implementation, no schema changes, good performance for <10k tasks, constitution prohibits new external libraries
- **Implementation**:
  - Query: `WHERE title ILIKE '%search%' OR description ILIKE '%search%'`
  - Index: `CREATE EXTENSION IF NOT EXISTS pg_trgm; CREATE INDEX idx_tasks_search ON tasks USING GIN (title gin_trgm_ops, description gin_trgm_ops);`
- **Performance**: Sufficient for success criteria (search 100+ tasks in <5 seconds)

## Filtering and Sorting Research

### Filter Implementation
**Decision**: SQLModel query builder with dynamic WHERE clauses
- **Approach**: Accept query parameters (priority, tags, status, due_date_from, due_date_to) and build WHERE conditions dynamically
- **Implementation**:
  ```python
  query = select(Task).where(Task.user_id == user_id)
  if priority: query = query.where(Task.priority.in_(priority))
  if tags: query = query.where(Task.tags.contains(tags))  # JSONB @> operator
  if status: query = query.where(Task.status == status)
  if due_date_from: query = query.where(Task.due_date >= due_date_from)
  if due_date_to: query = query.where(Task.due_date <= due_date_to)
  ```
- **Performance**: Indexes on priority, tags (GIN), due_date ensure <1 second filter operations

### Sort Implementation
**Decision**: SQLModel order_by with dynamic columns
- **Approach**: Accept sort_by and sort_order query parameters, map to SQLModel columns
- **Implementation**:
  ```python
  sort_column = {"due_date": Task.due_date, "priority": Task.priority, "created_at": Task.created_at, "title": Task.title}[sort_by]
  query = query.order_by(sort_column.desc() if sort_order == "desc" else sort_column.asc())
  ```
- **Null Handling**: NULLS LAST for ascending, NULLS FIRST for descending
- **Performance**: Indexes on sortable columns ensure <500ms sort operations

## Recurring Task Logic Research

### Auto-Generation Approach
**Decision**: Synchronous next occurrence creation on task completion
- **Options Considered**:
  - Async background job (Celery, RQ)
  - Database trigger
  - Synchronous creation in complete_task endpoint
  - Event-driven with Dapr/Kafka (deferred to Phase V Part 2)
- **Selected**: Synchronous creation
- **Rationale**: Simple, no new infrastructure, acceptable performance (<1 second), constitution prohibits async queues in this phase
- **Implementation**:
  ```python
  def complete_task(task_id, user_id):
      task = get_task(task_id, user_id)
      task.status = "completed"
      db.commit()
      if task.recurrence_rule:
          next_due_date = calculate_next_due_date(task.due_date, task.recurrence_rule)
          create_task(title=task.title, description=task.description, priority=task.priority,
                      tags=task.tags, due_date=next_due_date, recurrence_rule=task.recurrence_rule, user_id=user_id)
  ```
- **Idempotency**: Check for existing next occurrence by title + due_date to prevent duplicates

### Next Due Date Calculation
**Decision**: Python datetime arithmetic
- **Implementation**:
  ```python
  def calculate_next_due_date(current_due_date, recurrence_rule):
      frequency = recurrence_rule["frequency"]
      interval = recurrence_rule.get("interval", 1)
      if frequency == "daily": return current_due_date + timedelta(days=interval)
      elif frequency == "weekly": return current_due_date + timedelta(weeks=interval)
      elif frequency == "monthly": return current_due_date + relativedelta(months=interval)
      elif frequency == "custom": return current_due_date + timedelta(days=interval)
  ```
- **Edge Cases**: Handle month-end dates (e.g., Jan 31 → Feb 28), skip past dates if completion delayed

## Reminder Logic Research

### Reminder Trigger Approach
**Decision**: Placeholder logging on GET /tasks (no active notifications)
- **Options Considered**:
  - Polling background job checking remind_at timestamps
  - Dapr Jobs API (deferred to Phase V Part 2)
  - Database trigger with pg_notify
  - Simple check on task list retrieval
- **Selected**: Check on GET /tasks and log if remind_at passed
- **Rationale**: Placeholder functionality as specified in constitution, no infrastructure changes, demonstrates feature readiness for future notification system
- **Implementation**:
  ```python
  def list_tasks(user_id):
      tasks = db.query(Task).filter(Task.user_id == user_id).all()
      for task in tasks:
          if task.remind_at and task.remind_at <= datetime.now(timezone.utc) and task.status != "completed":
              logger.info(f"REMINDER: Task {task.id} '{task.title}' is due soon for user {user_id}")
      return tasks
  ```

## Frontend UI Research

### Date/Time Input
**Decision**: HTML5 datetime-local input with date-fns for formatting
- **Options Considered**:
  - Third-party date picker (react-datepicker, react-day-picker)
  - HTML5 datetime-local
  - Custom date picker component
- **Selected**: datetime-local with date-fns
- **Rationale**: No new libraries, native browser support, date-fns already lightweight and sufficient for formatting
- **Implementation**: `<input type="datetime-local" value={formatISO(dueDate)} onChange={...} />`

### Priority Display
**Decision**: Color-coded badges with Tailwind CSS
- **Colors**:
  - Low: gray (bg-gray-100 text-gray-800)
  - Medium: blue (bg-blue-100 text-blue-800)
  - High: orange (bg-orange-100 text-orange-800)
  - Urgent: red (bg-red-100 text-red-800)
- **Implementation**: `<span className={priorityColors[priority]}>{priority}</span>`

### Tag Input
**Decision**: Chip-based input with comma-separated entry
- **Approach**: Input field accepts comma-separated tags, displays as removable chips
- **Implementation**:
  - Input: `<input onKeyDown={(e) => e.key === ',' && addTag()} />`
  - Display: `{tags.map(tag => <span className="chip">{tag} <button onClick={() => removeTag(tag)}>×</button></span>)}`

### Filter/Sort UI
**Decision**: Dropdown selects and search bar in toolbar
- **Layout**: Horizontal toolbar above task list with search bar, filter dropdowns (priority, tags, status, date range), sort dropdown
- **Implementation**: Controlled components updating URL query params, triggering API refetch on change

## Cohere Agent Enhancement Research

### Tool Definition Updates
**Decision**: Extend existing add_task, update_task, list_tasks tools with new parameters
- **add_task**: Add priority, tags, due_date, remind_at, recurrence_rule parameters
- **update_task**: Add same parameters for updates
- **list_tasks**: Add search, filter_priority, filter_tags, filter_status, filter_due_date_from, filter_due_date_to, sort_by, sort_order parameters
- **Implementation**: Update tool schemas in Cohere tool definitions, enhance prompt to explain new parameters

### Natural Language Understanding
**Decision**: Enhance system prompt with examples for new features
- **Examples**:
  - "Add urgent task meeting with tags work and client due tomorrow at 3pm remind 30 minutes before"
  - "Show high priority tasks tagged urgent"
  - "Make task 5 repeat every Monday"
- **Implementation**: Update Cohere agent system prompt with feature descriptions and examples

## Performance Validation

### Database Indexes Required
1. `CREATE INDEX idx_tasks_priority ON tasks(priority);`
2. `CREATE INDEX idx_tasks_tags ON tasks USING GIN (tags jsonb_path_ops);`
3. `CREATE INDEX idx_tasks_due_date ON tasks(due_date);`
4. `CREATE EXTENSION IF NOT EXISTS pg_trgm; CREATE INDEX idx_tasks_search ON tasks USING GIN (title gin_trgm_ops, description gin_trgm_ops);`

### Expected Performance
- Task list load (500 tasks): <2 seconds (indexed queries)
- Search (100+ tasks): <5 seconds (trigram index)
- Filter operations: <1 second (indexed columns)
- Sort operations: <500ms (indexed columns)
- Recurring task generation: <1 second (single INSERT)

## Migration Strategy

### Database Migration
**Approach**: SQLModel auto-migration or manual ALTER statements
- **Steps**:
  1. Add new columns to tasks table (priority, tags, due_date, remind_at, recurrence_rule)
  2. Create indexes
  3. Enable pg_trgm extension
- **Rollback**: Columns are nullable, can be dropped without data loss
- **Testing**: Test migration on local database before production

### Backward Compatibility
- All new fields are optional (nullable)
- Existing tasks continue working without new fields
- API endpoints accept new fields but don't require them
- Frontend gracefully handles tasks without new fields

## Risk Analysis

### Identified Risks
1. **Search Performance**: ILIKE may be slow on very large datasets (>10k tasks)
   - **Mitigation**: Trigram index, success criteria scoped to 100+ tasks
2. **Recurring Task Duplicates**: Rapid completion clicks could create duplicate next occurrences
   - **Mitigation**: Idempotency check by title + due_date
3. **Timezone Handling**: User timezone vs server timezone mismatches
   - **Mitigation**: Store all timestamps in UTC, convert to user timezone in frontend
4. **Tag Query Performance**: JSONB containment queries may be slower than normalized tables
   - **Mitigation**: GIN index, success criteria scoped to <1 second filter operations

## Research Conclusions

All technical approaches validated against constitution constraints and success criteria. No new external libraries required. All features implementable within existing tech stack. Performance goals achievable with proper indexing. Ready to proceed to Phase 1 (Design).
