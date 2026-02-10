# Priorities, Tags, Search, Filter & Sort Skill

A comprehensive task organization and discovery system with priority levels, tagging, full-text search, multi-criteria filtering, and flexible sorting capabilities.

## Purpose

Enable users to organize, categorize, search, filter, and sort tasks efficiently using priorities, tags, and advanced query capabilities with optimized database indexing.

## Features Overview

- **Priority Levels**: Categorize tasks by urgency (low, medium, high, urgent)
- **Tags**: Flexible categorization with multiple tags per task
- **Full-Text Search**: Search across task titles and descriptions
- **Multi-Criteria Filtering**: Filter by priority, tags, due date range, status, and more
- **Flexible Sorting**: Sort by due date, priority, creation date, title, or custom fields

## API Endpoints

### Priority Management

#### `set_task_priority(id: int, priority: str)` → `PATCH /api/tasks/{id}/priority`
Sets or updates the priority level of a task.

**Parameters:**
- `id` (int): The unique identifier of the task
- `priority` (str): Priority level - "low" | "medium" | "high" | "urgent"

**Response:**
- Returns the updated task object with new priority

**Validation:**
- Priority must be one of the allowed enum values
- Returns 400 if invalid priority value provided

#### `bulk_set_priority(task_ids: int[], priority: str)` → `PATCH /api/tasks/bulk/priority`
Sets priority for multiple tasks at once.

**Parameters:**
- `task_ids` (int[]): Array of task IDs to update
- `priority` (str): Priority level to apply to all tasks

**Response:**
- Returns count of updated tasks and array of updated task objects

### Tag Management

#### `add_task_tags(id: int, tags: str[])` → `POST /api/tasks/{id}/tags`
Adds one or more tags to a task (appends to existing tags).

**Parameters:**
- `id` (int): The unique identifier of the task
- `tags` (str[]): Array of tag names to add

**Response:**
- Returns the updated task object with merged tags (duplicates removed)

**Behavior:**
- Tags are case-insensitive and normalized to lowercase
- Duplicate tags are automatically removed
- Empty or whitespace-only tags are rejected

#### `remove_task_tags(id: int, tags: str[])` → `DELETE /api/tasks/{id}/tags`
Removes specified tags from a task.

**Parameters:**
- `id` (int): The unique identifier of the task
- `tags` (str[]): Array of tag names to remove

**Response:**
- Returns the updated task object with remaining tags

#### `replace_task_tags(id: int, tags: str[])` → `PUT /api/tasks/{id}/tags`
Replaces all existing tags with a new set.

**Parameters:**
- `id` (int): The unique identifier of the task
- `tags` (str[]): Array of tag names (replaces all existing tags)

**Response:**
- Returns the updated task object with new tags

#### `get_all_tags()` → `GET /api/tasks/tags`
Retrieves all unique tags used across all tasks with usage counts.

**Response:**
- Returns array of tag objects with name and count

**Example Response:**
```json
[
  { "name": "urgent", "count": 15 },
  { "name": "backend", "count": 23 },
  { "name": "bug", "count": 8 }
]
```

### Search

#### `search_tasks(query: str, fields?: str[], limit?: int, offset?: int)` → `GET /api/tasks/search`
Performs full-text search across task titles and descriptions.

**Parameters:**
- `query` (str, required): Search query string
- `fields` (str[], optional): Fields to search in - ["title", "description"] (default: both)
- `limit` (int, optional): Maximum results to return (default: 50, max: 200)
- `offset` (int, optional): Pagination offset (default: 0)

**Response:**
- Returns array of matching tasks with relevance scores
- Includes total count for pagination

**Search Features:**
- Case-insensitive matching
- Partial word matching
- Phrase search with quotes: `"exact phrase"`
- Boolean operators: `AND`, `OR`, `NOT`
- Wildcard support: `task*` matches "task", "tasks", "tasking"

**Example Query:**
```
GET /api/tasks/search?query=urgent+AND+backend&fields=title,description&limit=20
```

### Filter

#### `filter_tasks(filters: FilterCriteria)` → `POST /api/tasks/filter`
Filters tasks based on multiple criteria with AND/OR logic.

**Parameters (FilterCriteria object):**
- `priority` (str[], optional): Filter by priority levels
- `tags` (str[], optional): Filter by tags (OR logic - matches any tag)
- `tags_match_all` (bool, optional): If true, requires all tags to match (AND logic)
- `status` (str[], optional): Filter by status values
- `due_date_from` (datetime, optional): Tasks due on or after this date
- `due_date_to` (datetime, optional): Tasks due on or before this date
- `created_from` (datetime, optional): Tasks created on or after this date
- `created_to` (datetime, optional): Tasks created on or before this date
- `has_due_date` (bool, optional): Filter tasks with/without due dates
- `has_tags` (bool, optional): Filter tasks with/without tags
- `search_query` (str, optional): Combine with full-text search
- `limit` (int, optional): Maximum results (default: 50)
- `offset` (int, optional): Pagination offset (default: 0)

**Response:**
- Returns array of filtered tasks
- Includes total count and applied filters summary

**Example Request:**
```json
POST /api/tasks/filter
{
  "priority": ["high", "urgent"],
  "tags": ["backend", "api"],
  "tags_match_all": false,
  "due_date_from": "2026-02-10T00:00:00Z",
  "due_date_to": "2026-02-28T23:59:59Z",
  "status": ["todo", "in-progress"],
  "limit": 25,
  "offset": 0
}
```

### Sort

#### `sort_tasks(sort_by: str, order?: str, filters?: FilterCriteria)` → `GET /api/tasks/sort`
Retrieves tasks sorted by specified field with optional filtering.

**Parameters:**
- `sort_by` (str, required): Field to sort by - "due_date" | "priority" | "created_at" | "updated_at" | "title"
- `order` (str, optional): Sort order - "asc" | "desc" (default: "asc")
- `filters` (FilterCriteria, optional): Apply filters before sorting

**Response:**
- Returns sorted array of tasks

**Priority Sorting Order:**
- `urgent` (4) > `high` (3) > `medium` (2) > `low` (1) > `null` (0)

**Example Request:**
```
GET /api/tasks/sort?sort_by=priority&order=desc&status=todo,in-progress
```

### Combined Query Endpoint

#### `query_tasks(params: QueryParams)` → `POST /api/tasks/query`
Unified endpoint combining search, filter, and sort in a single request.

**Parameters (QueryParams object):**
- `search` (str, optional): Full-text search query
- `filters` (FilterCriteria, optional): Filter criteria
- `sort_by` (str, optional): Sort field
- `sort_order` (str, optional): Sort order
- `limit` (int, optional): Results per page (default: 50)
- `offset` (int, optional): Pagination offset (default: 0)

**Response:**
- Returns paginated results with metadata

**Example Request:**
```json
POST /api/tasks/query
{
  "search": "API integration",
  "filters": {
    "priority": ["high", "urgent"],
    "tags": ["backend"],
    "due_date_from": "2026-02-10T00:00:00Z"
  },
  "sort_by": "due_date",
  "sort_order": "asc",
  "limit": 20,
  "offset": 0
}
```

**Example Response:**
```json
{
  "tasks": [...],
  "total": 45,
  "limit": 20,
  "offset": 0,
  "has_more": true,
  "filters_applied": {
    "priority": ["high", "urgent"],
    "tags": ["backend"],
    "due_date_from": "2026-02-10T00:00:00Z"
  },
  "sort": {
    "field": "due_date",
    "order": "asc"
  }
}
```

## Data Model

### Task Object (Extended)
```typescript
{
  id: number,                    // Unique identifier
  title: string,                 // Task title
  description?: string,          // Optional description
  status: 'todo' | 'in-progress' | 'completed',
  priority?: 'low' | 'medium' | 'high' | 'urgent', // Priority level
  tags: string[],                // Array of tag names
  due_date?: Date,               // When task is due
  created_at: Date,              // Creation timestamp
  updated_at: Date,              // Last update timestamp
  search_vector?: string         // PostgreSQL tsvector for full-text search
}
```

### Priority Enum
```typescript
enum Priority {
  LOW = 'low',
  MEDIUM = 'medium',
  HIGH = 'high',
  URGENT = 'urgent'
}

// Numeric values for sorting
const PriorityWeight = {
  urgent: 4,
  high: 3,
  medium: 2,
  low: 1,
  null: 0
}
```

## Database Schema Changes

### Tasks Table - New Columns
```sql
-- Add priority column with enum type
CREATE TYPE priority_level AS ENUM ('low', 'medium', 'high', 'urgent');

ALTER TABLE tasks
ADD COLUMN priority priority_level,
ADD COLUMN tags TEXT[] DEFAULT '{}',
ADD COLUMN due_date TIMESTAMP,
ADD COLUMN search_vector tsvector;

-- Create indexes for performance
CREATE INDEX idx_tasks_priority ON tasks(priority) WHERE priority IS NOT NULL;
CREATE INDEX idx_tasks_tags ON tasks USING GIN(tags);
CREATE INDEX idx_tasks_due_date ON tasks(due_date) WHERE due_date IS NOT NULL;
CREATE INDEX idx_tasks_created_at ON tasks(created_at);
CREATE INDEX idx_tasks_search_vector ON tasks USING GIN(search_vector);

-- Composite indexes for common query patterns
CREATE INDEX idx_tasks_priority_due_date ON tasks(priority, due_date)
  WHERE priority IS NOT NULL AND due_date IS NOT NULL;

CREATE INDEX idx_tasks_status_priority ON tasks(status, priority);

-- Full-text search trigger
CREATE OR REPLACE FUNCTION tasks_search_vector_update() RETURNS trigger AS $$
BEGIN
  NEW.search_vector :=
    setweight(to_tsvector('english', COALESCE(NEW.title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(NEW.description, '')), 'B');
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tasks_search_vector_trigger
BEFORE INSERT OR UPDATE ON tasks
FOR EACH ROW EXECUTE FUNCTION tasks_search_vector_update();
```

### Tag Statistics View (Optional)
```sql
CREATE MATERIALIZED VIEW tag_statistics AS
SELECT
  unnest(tags) AS tag_name,
  COUNT(*) AS usage_count,
  COUNT(CASE WHEN status = 'completed' THEN 1 END) AS completed_count,
  COUNT(CASE WHEN priority = 'urgent' THEN 1 END) AS urgent_count
FROM tasks
WHERE tags IS NOT NULL AND array_length(tags, 1) > 0
GROUP BY tag_name
ORDER BY usage_count DESC;

CREATE UNIQUE INDEX idx_tag_statistics_name ON tag_statistics(tag_name);

-- Refresh periodically or on-demand
REFRESH MATERIALIZED VIEW CONCURRENTLY tag_statistics;
```

## Implementation Details

### Full-Text Search Implementation (PostgreSQL)

**Using tsvector and tsquery:**
```sql
-- Simple search
SELECT * FROM tasks
WHERE search_vector @@ to_tsquery('english', 'urgent & backend');

-- Ranked search with relevance scores
SELECT
  id, title, description,
  ts_rank(search_vector, query) AS rank
FROM tasks, to_tsquery('english', 'urgent & backend') query
WHERE search_vector @@ query
ORDER BY rank DESC
LIMIT 20;

-- Phrase search
SELECT * FROM tasks
WHERE search_vector @@ phraseto_tsquery('english', 'API integration');
```

### Tag Filtering with Array Operations

**PostgreSQL array operators:**
```sql
-- Tasks with ANY of the specified tags (OR logic)
SELECT * FROM tasks
WHERE tags && ARRAY['backend', 'api'];

-- Tasks with ALL specified tags (AND logic)
SELECT * FROM tasks
WHERE tags @> ARRAY['backend', 'api'];

-- Tasks with specific tag
SELECT * FROM tasks
WHERE 'urgent' = ANY(tags);
```

### Priority Sorting with CASE

```sql
SELECT * FROM tasks
ORDER BY
  CASE priority
    WHEN 'urgent' THEN 4
    WHEN 'high' THEN 3
    WHEN 'medium' THEN 2
    WHEN 'low' THEN 1
    ELSE 0
  END DESC,
  due_date ASC NULLS LAST;
```

### Complex Filter Query Example

```sql
SELECT * FROM tasks
WHERE
  -- Priority filter
  (priority = ANY(ARRAY['high', 'urgent']::priority_level[]))
  -- Tag filter (OR logic)
  AND (tags && ARRAY['backend', 'api'])
  -- Status filter
  AND (status = ANY(ARRAY['todo', 'in-progress']))
  -- Due date range
  AND (due_date >= '2026-02-10' AND due_date <= '2026-02-28')
  -- Full-text search
  AND (search_vector @@ to_tsquery('english', 'integration'))
ORDER BY
  CASE priority
    WHEN 'urgent' THEN 4
    WHEN 'high' THEN 3
    WHEN 'medium' THEN 2
    WHEN 'low' THEN 1
    ELSE 0
  END DESC,
  due_date ASC
LIMIT 25 OFFSET 0;
```

## Usage Examples

### Setting Task Priority
```javascript
// PATCH /api/tasks/42/priority
{
  "priority": "urgent"
}

// Response
{
  "id": 42,
  "title": "Fix production bug",
  "priority": "urgent",
  "updated_at": "2026-02-10T10:30:00Z"
}
```

### Adding Tags to Task
```javascript
// POST /api/tasks/42/tags
{
  "tags": ["backend", "api", "urgent"]
}

// Response
{
  "id": 42,
  "title": "Fix production bug",
  "tags": ["backend", "api", "urgent"],
  "updated_at": "2026-02-10T10:31:00Z"
}
```

### Full-Text Search
```javascript
// GET /api/tasks/search?query=API+integration&limit=10

// Response
{
  "tasks": [
    {
      "id": 15,
      "title": "Complete API integration",
      "description": "Integrate third-party payment API",
      "relevance_score": 0.95
    },
    {
      "id": 23,
      "title": "Test API endpoints",
      "description": "Integration testing for new API",
      "relevance_score": 0.87
    }
  ],
  "total": 2,
  "query": "API integration"
}
```

### Complex Filtering
```javascript
// POST /api/tasks/filter
{
  "priority": ["high", "urgent"],
  "tags": ["backend"],
  "status": ["todo", "in-progress"],
  "due_date_from": "2026-02-10T00:00:00Z",
  "due_date_to": "2026-02-28T23:59:59Z",
  "has_tags": true,
  "limit": 20
}

// Response
{
  "tasks": [...],
  "total": 12,
  "filters_applied": {
    "priority": ["high", "urgent"],
    "tags": ["backend"],
    "status": ["todo", "in-progress"],
    "due_date_range": {
      "from": "2026-02-10T00:00:00Z",
      "to": "2026-02-28T23:59:59Z"
    }
  }
}
```

### Sorting by Priority
```javascript
// GET /api/tasks/sort?sort_by=priority&order=desc&status=todo

// Response - tasks ordered: urgent → high → medium → low → null
[
  { "id": 5, "title": "Critical bug", "priority": "urgent" },
  { "id": 12, "title": "Deploy hotfix", "priority": "urgent" },
  { "id": 8, "title": "Review PR", "priority": "high" },
  { "id": 15, "title": "Update docs", "priority": "medium" },
  { "id": 20, "title": "Refactor code", "priority": "low" },
  { "id": 25, "title": "Research task", "priority": null }
]
```

### Combined Query
```javascript
// POST /api/tasks/query
{
  "search": "API",
  "filters": {
    "priority": ["high", "urgent"],
    "tags": ["backend"],
    "due_date_from": "2026-02-10T00:00:00Z"
  },
  "sort_by": "due_date",
  "sort_order": "asc",
  "limit": 10
}

// Response
{
  "tasks": [
    {
      "id": 42,
      "title": "Fix API authentication",
      "priority": "urgent",
      "tags": ["backend", "api", "security"],
      "due_date": "2026-02-12T17:00:00Z",
      "relevance_score": 0.92
    }
  ],
  "total": 5,
  "limit": 10,
  "offset": 0,
  "has_more": false
}
```

### Getting All Tags with Counts
```javascript
// GET /api/tasks/tags

// Response
[
  { "name": "backend", "count": 45 },
  { "name": "frontend", "count": 38 },
  { "name": "urgent", "count": 12 },
  { "name": "bug", "count": 8 },
  { "name": "feature", "count": 23 }
]
```

## Performance Optimization

### Index Usage Guidelines
- **Priority queries**: Use `idx_tasks_priority` index
- **Tag queries**: Use GIN index `idx_tasks_tags` for array operations
- **Due date queries**: Use `idx_tasks_due_date` index
- **Full-text search**: Use GIN index `idx_tasks_search_vector`
- **Combined queries**: Use composite indexes when filtering by multiple fields

### Query Optimization Tips
- Use `EXPLAIN ANALYZE` to verify index usage
- Avoid `SELECT *` - only fetch needed columns
- Use pagination (LIMIT/OFFSET) for large result sets
- Consider materialized views for expensive aggregations
- Cache frequently accessed tag statistics

### Caching Strategy
- Cache tag list with counts (TTL: 5 minutes)
- Cache popular search queries (TTL: 1 minute)
- Invalidate cache on task creation/update/deletion

## Error Handling

- **400 Bad Request**: Invalid priority value, empty tags, invalid date range
- **404 Not Found**: Task ID does not exist
- **422 Unprocessable Entity**: Invalid search query syntax
- **500 Internal Server Error**: Database query failure, search index unavailable

## Testing Considerations

- **Unit Tests**: Priority validation, tag normalization, search query parsing
- **Integration Tests**: Database queries with indexes, full-text search accuracy
- **Performance Tests**: Query performance with large datasets (10k+ tasks)
- **Edge Cases**: Empty tags, null priorities, special characters in search, date boundary conditions
- **Index Tests**: Verify indexes are used with EXPLAIN ANALYZE

## Security Considerations

- **SQL Injection**: Use parameterized queries for all user inputs
- **Search Query Injection**: Sanitize search queries to prevent tsquery injection
- **Tag Validation**: Limit tag length (max 50 chars), restrict special characters
- **Rate Limiting**: Limit search/filter requests to prevent abuse
- **Authorization**: Ensure users can only search/filter their own tasks
