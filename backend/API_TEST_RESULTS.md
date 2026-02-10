# Backend API Test Results

## Server Status: ✓ Running on http://127.0.0.1:8000

## Test Summary

### 1. Health & Root Endpoints ✓
- `GET /` - Returns API welcome message
- `GET /health` - Returns {"status":"healthy"}

### 2. Authentication Endpoints ✓
- `POST /api/signup` - Create new user account
- `POST /api/signin` - Sign in and get JWT token
- `GET /api/me` - Get current user profile

### 3. Task CRUD Operations ✓
- `POST /api/` - Create new task (with priority, tags, due_date, etc.)
- `GET /api/` - Get all tasks with filtering, sorting, pagination
- `GET /api/{task_id}` - Get specific task by ID
- `PUT /api/{task_id}` - Update task
- `PATCH /api/{task_id}/complete` - Toggle task completion
- `DELETE /api/{task_id}` - Delete task

### 4. Advanced Features (Phase V) ✓
- **Priority Levels**: low, medium, high, urgent
- **Tags**: Array of strings for categorization
- **Search**: Full-text search in title and description
- **Filtering**: By status, priority, tags, due_date range
- **Sorting**: By created_at, title, due_date, priority
- **Pagination**: limit and offset parameters

## Curl Test Commands

### Authentication
```bash
# Signup
curl -X POST http://127.0.0.1:8000/api/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password123","name":"User Name"}'

# Signin
curl -X POST http://127.0.0.1:8000/api/signin \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"testpass123"}'

# Get current user
curl -X GET http://127.0.0.1:8000/api/me \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Task Operations
```bash
# Create task with priority and tags
curl -X POST http://127.0.0.1:8000/api/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"title":"Buy groceries","description":"Milk, eggs, bread","priority":"high","tags":["shopping","urgent"]}'

# Get all tasks
curl -X GET http://127.0.0.1:8000/api/ \
  -H "Authorization: Bearer YOUR_TOKEN"

# Get specific task
curl -X GET http://127.0.0.1:8000/api/46 \
  -H "Authorization: Bearer YOUR_TOKEN"

# Update task
curl -X PUT http://127.0.0.1:8000/api/46 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"title":"Updated title","priority":"urgent"}'

# Toggle completion
curl -X PATCH http://127.0.0.1:8000/api/46/complete \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"completed":true}'

# Delete task
curl -X DELETE http://127.0.0.1:8000/api/46 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Advanced Filtering & Search
```bash
# Search tasks
curl -X GET "http://127.0.0.1:8000/api/?search=groceries" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Filter by priority (multiple)
curl -X GET "http://127.0.0.1:8000/api/?priority=high&priority=urgent" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Filter by status
curl -X GET "http://127.0.0.1:8000/api/?status=todo" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Filter by tags
curl -X GET "http://127.0.0.1:8000/api/?tags=shopping" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Sort by created_at (default)
curl -X GET "http://127.0.0.1:8000/api/?sort_by=created_at&sort_order=desc" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Pagination
curl -X GET "http://127.0.0.1:8000/api/?limit=10&offset=0" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Database Schema

### Tasks Table Columns
- `id` - Primary key
- `title` - Task title (required)
- `description` - Task description
- `completed` - Boolean flag
- `status` - Enum: todo, in-progress, completed
- `user_id` - Foreign key to users table
- `priority` - Enum: low, medium, high, urgent
- `tags` - JSONB array of strings
- `due_date` - Timestamp with timezone
- `remind_at` - Timestamp with timezone
- `recurrence_rule` - JSONB object
- `created_at` - Timestamp
- `updated_at` - Timestamp

## Known Issues
- Priority sorting may have issues with NULL values (needs investigation)

## Test Results
- ✓ All authentication endpoints working
- ✓ All CRUD operations working
- ✓ Search functionality working
- ✓ Tag filtering working
- ✓ Status filtering working
- ✓ Priority filtering working
- ⚠ Priority sorting needs investigation

## Server Start Command
```bash
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
